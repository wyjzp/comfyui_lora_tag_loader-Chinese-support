LoRA Tag Loader for ComfyUI - Chinese support
=======
### 作用：
直接在这个节点里面输入<lora:模型名字:权重>，生成的图片就直接带lora了，而且支持输入多个lora，就不用再去加lora加载器的节点了。

节点输出三个口：
- **模型**：打完 LoRA 的模型
- **条件（CONDITIONING）**：节点内部已经用打完 LoRA 的 CLIP 把文本编码好了，可以直接接采样器，**不用再接 CLIP 文本编码节点**
- **字符串（STRING）**：去掉 `<lora:...>` 标签后的纯文本，可以接 Show Text 之类查看

> 2026-11-13 更新：原来的 CLIP 输出改成条件输出。老工作流里这个节点还是 3 个口（模型 / CLIP / 字符串），打开后需要右键「Fix node (recreate)」重建节点。

### 这是我用ChatGPT改的版本，支持中文，不知道能不能支持中文和英文之外的语言，
原项目地址：<a href="https://github.com/badjeff/comfyui_lora_tag_loader" >https://github.com/badjeff/comfyui_lora_tag_loader</a>
怎么使用可以去原作者那里看。
### This is the version I changed with ChatGPT, which supports Chinese. I wonder if I can support languages other than Chinese and English.

Outputs: **MODEL**, **CONDITIONING** and **STRING**. The text is encoded inside the node using the LoRA-patched CLIP, so you can feed the CONDITIONING directly into a sampler without a separate CLIP Text Encode node. The STRING output is the prompt with the `<lora:...>` tags stripped.
Original project address:<a href="https://github.com/badjeff/comfyui_lora_tag_loader" >https://github.com/badjeff/comfyui_lora_tag_loader</a>
How to use it can be seen by the original author.


## **安装：**
将“_**comfyui_lora_tag_loader-Chinese-support**_”文件夹放入“_**...\ComfyUI\ComfyUI\custom_nodes**_”目录并重新启动UI。
## **Install:**
To install, drop the "_**comfyui_lora_tag_loader-Chinese-support**_" folder into the "_**...\ComfyUI\ComfyUI\custom_nodes**_" directory and restart UI.
