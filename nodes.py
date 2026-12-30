"""
This project is based on the original work from the repository:
https://github.com/badjeff/comfyui_lora_tag_loader

Original Author: badjeff
License: GPL-3.0 (GNU General Public License v3.0)

Modifications made by:wyjzp
Date of modifications:2024-11-27

Summary of changes:
- Updated the tag recognition pattern to support Chinese LoRA tags by adjusting the regex.
- Added a clarification about safe loading of LoRA files.
- 2026-11-13: 新增 CONDITIONING 输出，节点内直接用打完 LoRA 的 CLIP 编码文本，
  原来的 CLIP 输出改为条件输出（同时保留 STRING 纯文本输出）。

This modified version retains the original GPL-3.0 license. For further details, see:
https://www.gnu.org/licenses/gpl-3.0.en.html
"""
from pathlib import Path
import folder_paths
import random
import re


# Import ComfyUI files
import comfy.sd
import comfy.utils


def _expand_dynamic_prompts(text, seed=0):
    """展开 SD WebUI 风格的动态提示词：{选项1|选项2|选项3} 按 seed 随机选一个。

    - 支持嵌套：{a|{b|c}}
    - 同一段文本里的多个 {...} 各自独立抽取，按从左到右的顺序消耗随机数
    - 用 \\{ \\} \\| 转义字面量；其他反斜杠（例如 LoRA 路径 画风\\Moss\\xxx）原样保留
    - 没有 | 的 {xxx} 不当作动态提示词，原样保留
    """
    if not text or "{" not in text:
        return text
    rng = random.Random(int(seed or 0))

    def find_close(s, start):
        depth = 0
        i = start
        while i < len(s):
            c = s[i]
            if c == "\\" and i + 1 < len(s) and s[i + 1] in "{}|":
                i += 2
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return i
            i += 1
        return -1

    def split_top(s):
        parts = []
        cur = []
        depth = 0
        i = 0
        while i < len(s):
            c = s[i]
            if c == "\\" and i + 1 < len(s) and s[i + 1] in "{}|":
                cur.append(c)
                cur.append(s[i + 1])
                i += 2
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            elif c == "|" and depth == 0:
                parts.append("".join(cur))
                cur = []
                i += 1
                continue
            cur.append(c)
            i += 1
        parts.append("".join(cur))
        return parts

    def unescape(s):
        out = []
        i = 0
        while i < len(s):
            if s[i] == "\\" and i + 1 < len(s) and s[i + 1] in "{}|":
                out.append(s[i + 1])
                i += 2
            else:
                out.append(s[i])
                i += 1
        return "".join(out)

    def expand(s, depth=0):
        if depth > 32 or "{" not in s:
            return unescape(s)
        out = []
        i = 0
        while i < len(s):
            c = s[i]
            if c == "\\" and i + 1 < len(s) and s[i + 1] in "{}|":
                out.append(s[i + 1])
                i += 2
                continue
            if c == "{":
                end = find_close(s, i)
                if end < 0:
                    out.append(c)
                    i += 1
                    continue
                inner = s[i + 1:end]
                options = split_top(inner)
                if len(options) > 1:
                    cleaned = [o.strip() for o in options]
                    chosen = cleaned[rng.randrange(len(cleaned))]
                    out.append(expand(chosen, depth + 1))
                else:
                    # 没有 | 的花括号不是动态提示词，保留花括号，但内部如果有嵌套仍然展开
                    out.append("{" + expand(inner, depth + 1) + "}")
                i = end + 1
                continue
            out.append(c)
            i += 1
        return "".join(out)

    return expand(text)

class LoraTagLoader:
    def __init__(self):
        self.loaded_lora = None
        # Modified the tag pattern to include support for Chinese characters and special symbols.
        self.tag_pattern = r"<[0-9a-zA-Z\u4e00-\u9fa5\:\_\-\.\s\/\(\)\\\\]+>"

    @classmethod
    def INPUT_TYPES(s):
        return {"required": { "model": ("MODEL",),
                              "clip": ("CLIP", ),
                              "text": ("STRING", {"multiline": True}),
                              },
                "optional": {
                              "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff,
                                               "control_after_generate": True,
                                               "tooltip": "动态提示词 {选项1|选项2|选项3} 的随机种子；固定种子可复现同一个选项，随机种子每次重新抽。"}),
                              }}
    RETURN_TYPES = ("MODEL", "CONDITIONING", "STRING", "STRING")
    RETURN_NAMES = ("MODEL", "CONDITIONING", "STRING", "展开后提示词")
    FUNCTION = "load_lora"

    CATEGORY = "loaders"

    @staticmethod
    def _encode(clip, text):
        """把文本编码成 CONDITIONING。

        跟核心节点 CLIPTextEncode 走同一套接口，SDXL / SD3 / Flux 等需要
        pooled 输出的模型也能正确编码，不会丢信息。
        """
        tokens = clip.tokenize(text)
        return clip.encode_from_tokens_scheduled(tokens)

    def load_lora(self, model, clip, text, seed=0):
        # print(f"\nLoraTagLoader input text: { text }")

        # 先展开动态提示词 {选项1|选项2|选项3}，再做 LoRA 标签解析和编码。
        # 「展开后提示词」输出返回展开后的文本（仍含 <lora:...> 标签）。
        expanded_text = _expand_dynamic_prompts(text, seed)

        founds = re.findall(self.tag_pattern, expanded_text)
        # print(f"\nfoound lora tags: { founds }")

        # 去掉 <lora:...> 标签后的纯文本，既用于编码，也作为 STRING 输出
        plain_prompt = re.sub(self.tag_pattern, "", expanded_text)

        if len(founds) < 1:
            return (model, self._encode(clip, plain_prompt), plain_prompt, expanded_text)

        model_lora = model
        clip_lora = clip
        
        lora_files = folder_paths.get_filename_list("loras")
        for f in founds:
            tag = f[1:-1]
            pak = tag.split(":")
            type = pak[0]
            if type != 'lora':
                continue
            name = None
            if len(pak) > 1 and len(pak[1]) > 0:
                name = pak[1]
            else:
                continue
            wModel = wClip = 0
            try:
                if len(pak) > 2 and len(pak[2]) > 0:
                    wModel = float(pak[2])
                    wClip = wModel
                if len(pak) > 3 and len(pak[3]) > 0:
                    wClip = float(pak[3])
            except ValueError:
                continue
            if name == None:
                continue
            lora_name = None
            for lora_file in lora_files:
                if Path(lora_file).name.startswith(name) or lora_file.startswith(name):
                    lora_name = lora_file
                    break
            if lora_name == None:
                print(f"bypassed lora tag: { (type, name, wModel, wClip) } >> { lora_name }")
                continue
            print(f"detected lora tag: { (type, name, wModel, wClip) } >> { lora_name }")

            lora_path = folder_paths.get_full_path("loras", lora_name)
            lora = None
            if self.loaded_lora is not None:
                if self.loaded_lora[0] == lora_path:
                    lora = self.loaded_lora[1]
                else:
                    temp = self.loaded_lora
                    self.loaded_lora = None
                    del temp

            if lora is None:
                lora = comfy.utils.load_torch_file(lora_path, safe_load=True)
                self.loaded_lora = (lora_path, lora)

            model_lora, clip_lora = comfy.sd.load_lora_for_models(model_lora, clip_lora, lora, wModel, wClip)

        # 第 4 个输出是展开动态提示词后的文本（仍含 <lora:...> 标签，标签不会被删），
        # 接 Show Text 就能看到本次实际抽到的选项和写过的 LoRA 标签。
        return (model_lora, self._encode(clip_lora, plain_prompt), plain_prompt, expanded_text)

NODE_CLASS_MAPPINGS = {
    "LoraTagLoader": LoraTagLoader,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    # Loaders
    "LoraTagLoader": "Load LoRA Tag",
}
