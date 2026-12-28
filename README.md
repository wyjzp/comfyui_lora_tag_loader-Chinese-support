LoRA Tag Loader for ComfyUI - Chinese support
=======

在文本里直接写 `<lora:模型名字:权重>`，节点会把 LoRA 加载进模型，并且**顺手把文本编码成条件**，
一个节点就能顶「LoRA 加载器 + CLIP 文本编码」两个节点。

基于原作者项目修改：<a href="https://github.com/badjeff/comfyui_lora_tag_loader">badjeff/comfyui_lora_tag_loader</a>
（原作者是英文版；这个分支加了中文支持，并把文本编码合并进节点。GPL-3.0 授权不变。）

---

## 本版和原版的区别

| | 原版 badjeff | 本版（Chinese support） |
|---|---|---|
| LoRA 文件名 | 只认英文、数字和部分符号 | **支持中文**、空格、括号、斜杠等 |
| 输出口 | 模型 / CLIP / 字符串 | 模型 / **条件（CONDITIONING）** / 字符串 |
| CLIP 编码 | 要自己再接一个「CLIP文本编码」 | **节点内已经编码好**，条件直接接采样器 |
| 多 LoRA | 支持 | 支持 |
| 动态提示词 | 不支持 | **支持** `{选项1\|选项2\|选项3}` 随机抽取 |

> 2026-11-13 更新：原来的 `CLIP` 输出已改成 `CONDITIONING` 条件输出。

---

## 功能说明

### 输入

| 名称 | 类型 | 说明 |
|---|---|---|
| 模型 | MODEL | 原始模型 |
| CLIP | CLIP | 原始 CLIP |
| text | STRING（多行） | 提示词，里面可以写 LoRA 标签和动态提示词 |
| seed（可选） | INT | 动态提示词 `{a\|b\|c}` 的随机种子，默认 0；带 `control_after_generate`（固定/递增/随机） |

### 输出

| 名称 | 类型 | 说明 |
|---|---|---|
| 模型 | MODEL | 打完 LoRA 的模型，接采样器 |
| 条件 | CONDITIONING | 用**打完 LoRA 的 CLIP** 编码好的文本，直接接采样器的 positive |
| 字符串 | STRING | 展开动态提示词、去掉 `<lora:...>` 标签后的纯文本，可以接 Show Text 查看 |
| 原始提示词 | STRING | **原封不动的输入文本**（含 `<lora:...>` 标签和未展开的 `{...}`），接 Show Text 就能看到自己写的 LoRA 标签 |

### 动态提示词

无需额外接 wildcard 节点，直接在 `text` 里写 SD WebUI 风格的动态提示词：

```
{红色|白色|蓝色} 连衣裙，<lora:画风\Moss\xxx.safetensors:1.0>
```

- 执行时根据 `seed` 从 `红色`、`白色`、`蓝色` 里随机选一个，动态提示词展开后再解析 `<lora:...>` 标签
- 同一段文本里的多个 `{...}` 各自独立抽取；支持嵌套 `{a|{b|c}}`
- 用 `\{`、`\}`、`\|` 表示字面量；LoRA 路径里的反斜杠（如 `画风\Moss\xxx`）不受影响
- 没有 `|` 的 `{单个词}` 不当作动态提示词，原样保留
- `seed` 固定 → 每次选到同一个选项（可复现）；`seed` 随机 → 每次重新抽
- 酒馆 API 工作流里把 `seed` 填成 `"%seed%"`，就会跟着酒馆每次生成的 seed 一起变化

### 标签语法

```
<lora:名字:模型权重:CLIP权重>
```

| 写法 | 模型权重 | CLIP 权重 | 说明 |
|---|---|---|---|
| `<lora:风格LoRA:0.8>` | 0.8 | 0.8 | 只写一个权重时，**CLIP 跟着用同一个值**，不是不控制 |
| `<lora:风格LoRA:0.8:0.7>` | 0.8 | 0.7 | 分开控制模型和 CLIP |
| `<lora:风格LoRA:0.8:0>` | 0.8 | 0 | 只作用于模型，CLIP 不生效 |
| `<lora:风格LoRA>` | 0 | 0 | ⚠️ 不写权重等于 0（白加载），建议至少写一个 |

其它规则：

- **名字支持中文**，也支持只写开头一部分（前缀匹配），例如 `<lora:人物/迪丽热巴:1>` 或 `<lora:迪丽热巴:1>` 都行
- 一个文本里可以写**多个**标签，会依次叠加
- 找不到的 LoRA 会跳过，并在控制台打印 `bypassed lora tag: ...`
- 标签会被从文本里删掉，剩下的纯文本才拿去编码 / 输出字符串
- 加载失败不会崩，只是这个标签不生效

### 一个典型接法

```
[加载扩散模型] ─┐
[加载CLIP]    ─┼─→ [Load LoRA Tag] ─→ 模型 ──→ [K采样器]
               │                  ─→ 条件 ──→ positive
               └─(text: 一个女孩，<lora:xxx:0.8>，白色裙子)
```

负向提示词如果也要用 CLIP，请另外接一个「CLIP文本编码」（本节点不再输出 CLIP）。
注意那个 CLIP 是**没打 LoRA** 的原始 CLIP。

---

## 安装

把 `comfyui_lora_tag_loader-Chinese-support` 文件夹放进 `...\ComfyUI\ComfyUI\custom_nodes` 目录，重启 UI。

## 升级注意

如果你以前用过这个节点（3 个口是 模型 / CLIP / 字符串），更新后第 2 个口变成「条件」，
老工作流里连到 CLIP 的线会变红：右键节点 →「Fix node (recreate)」，或者删掉重新加一个。

---

## English

Based on [badjeff/comfyui_lora_tag_loader](https://github.com/badjeff/comfyui_lora_tag_loader),
this fork adds Chinese LoRA filename support and encodes the prompt inside the node itself.

**Differences from upstream**

| | Upstream | This fork |
|---|---|---|
| LoRA filename | ASCII only | Chinese / spaces / brackets supported |
| Outputs | MODEL / CLIP / STRING | MODEL / **CONDITIONING** / STRING / RAW TEXT |
| Text encoding | separate CLIP Text Encode node required | done inside the node |

**Outputs**: MODEL (LoRA-patched model), CONDITIONING (encoded with the LoRA-patched CLIP,
feed it straight into a sampler), STRING (prompt with `<lora:...>` tags stripped),
RAW TEXT (original input untouched, `<lora:...>` tags included — feed it to Show Text).

**Tag syntax** `<lora:name:model_weight:clip_weight>`

- `<lora:name:0.8>` → 0.8 for **both** model and CLIP
- `<lora:name:0.8:0.7>` → model 0.8, CLIP 0.7
- `<lora:name:0.8:0>` → model only
- `<lora:name>` → 0 / 0 (no effect)

Name matching is a prefix match and supports subfolders. Multiple tags stack.
Unknown LoRAs are skipped with a `bypassed lora tag` message.
