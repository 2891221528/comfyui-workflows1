# ComfyUI 工作流与提示词工具

[安装指南](INSTALL.md) · [全部工作流](workflows/) · [通配符词典](dictionaries/) · [标签自动补全](autocomplete/) · [墨笺 InkTags](https://github.com/2891221528/comfyui-workflows1/tree/inktags-local/InkTags)

首次使用建议从「文生图 + 图生图」开始。打开下方文件，下载原始 JSON 并拖入 ComfyUI 画布。按提示补齐缺失节点，再选择本机模型。部分工作流和词典包含成人向内容。

## 按用途找工作流

| 用途 | 工作流 |
| --- | --- |
| 图像生成 | [文生图+图生图-NSFW词典版](workflows/%E2%96%B6%E2%96%B7%E6%96%87%E7%94%9F%E5%9B%BE%2B%E5%9B%BE%E7%94%9F%E5%9B%BE-NSFW%E8%AF%8D%E5%85%B8%E7%89%88.json) · [XL-二次元漫画模型工作流](workflows/%E2%96%B6%E2%96%B7XL-%E4%BA%8C%E6%AC%A1%E5%85%83%E6%BC%AB%E7%94%BB%E6%A8%A1%E5%9E%8B%E5%B7%A5%E4%BD%9C%E6%B5%81.json) · [ERNIE-Image-生图流整合](workflows/%E2%96%B6%E2%96%B7ERNIE-Image-%E7%94%9F%E5%9B%BE%E6%B5%81%E6%95%B4%E5%90%88.json) · [Flux2-klein-高清生图流](workflows/%E2%96%B6%E2%96%B7Flux2-klein-%E9%AB%98%E6%B8%85%E7%94%9F%E5%9B%BE%E6%B5%81.json) · [Krea2-高清生图优化流(整合)](workflows/%E2%96%B6%E2%96%B7Krea2-%E9%AB%98%E6%B8%85%E7%94%9F%E5%9B%BE%E4%BC%98%E5%8C%96%E6%B5%81%28%E6%95%B4%E5%90%88%29.json) · [Qwen-2512-千问生图流整合](workflows/%E2%96%B6%E2%96%B7Qwen-2512-%E5%8D%83%E9%97%AE%E7%94%9F%E5%9B%BE%E6%B5%81%E6%95%B4%E5%90%88.json) · [Z-image-高清生图流](workflows/%E2%96%B6%E2%96%B7Z-image-%E9%AB%98%E6%B8%85%E7%94%9F%E5%9B%BE%E6%B5%81.json) |
| 编辑与修复 | [Qwen-Edit2511-GGUF千问编辑流](workflows/%E2%96%B6%E2%96%B7Qwen-Edit2511-GGUF%E5%8D%83%E9%97%AE%E7%BC%96%E8%BE%91%E6%B5%81.json) · [SeedVR2-高清放大流](workflows/%E2%96%B6%E2%96%B7SeedVR2-%E9%AB%98%E6%B8%85%E6%94%BE%E5%A4%A7%E6%B5%81.json) · [ZITB+F2K+NSW+高清修复(整合流)](workflows/%E2%96%B6%E2%96%B7ZITB%2BF2K%2BNSW%2B%E9%AB%98%E6%B8%85%E4%BF%AE%E5%A4%8D%28%E6%95%B4%E5%90%88%E6%B5%81%29.json) |
| 提示词反推 | [Qwen3.5-提示词反推(NSW版)](workflows/%E2%96%B6%E2%96%B7Qwen3.5-%E6%8F%90%E7%A4%BA%E8%AF%8D%E5%8F%8D%E6%8E%A8%28NSW%E7%89%88%29.json) |
| 视频 | [LTX23-文生视频流](workflows/%E2%96%B6%E2%96%B7LTX23-%E6%96%87%E7%94%9F%E8%A7%86%E9%A2%91%E6%B5%81.json) · [Wan22-Remix-视频流(整合)](workflows/%E2%96%B6%E2%96%B7Wan22-Remix-%E8%A7%86%E9%A2%91%E6%B5%81%28%E6%95%B4%E5%90%88%29.json) · [视频合并流](workflows/%E2%96%B6%E2%96%B7%E8%A7%86%E9%A2%91%E5%90%88%E5%B9%B6%E6%B5%81.json) · [480p10s](workflows/480p10s.json) |
| 音乐与语音 | [ACE-Step-音乐&歌曲生成流](workflows/%E2%96%B6%E2%96%B7ACE-Step-%E9%9F%B3%E4%B9%90%26%E6%AD%8C%E6%9B%B2%E7%94%9F%E6%88%90%E6%B5%81.json) · [IndexTTS2 AI语音克隆-情绪控制](workflows/%E2%96%B6%E2%96%B7IndexTTS2%20AI%E8%AF%AD%E9%9F%B3%E5%85%8B%E9%9A%86-%E6%83%85%E7%BB%AA%E6%8E%A7%E5%88%B6.json) · [IndexTTS2 AI语音克隆-情绪控制(带语速调节)](workflows/%E2%96%B6%E2%96%B7IndexTTS2%20AI%E8%AF%AD%E9%9F%B3%E5%85%8B%E9%9A%86-%E6%83%85%E7%BB%AA%E6%8E%A7%E5%88%B6%28%E5%B8%A6%E8%AF%AD%E9%80%9F%E8%B0%83%E8%8A%82%29.json) |

## 提示词工具怎么选

- **编辑和翻译标签**　打开 [墨笺安装说明](https://github.com/2891221528/comfyui-workflows1/blob/inktags-local/InkTags/README.md)。ComfyUI 插件和 Forge 扩展词库都在独立分支 `inktags-local`。
- **随机组合提示词**　把 [词典](dictionaries/) 配合 Easy-Use 的通配符节点使用。
- **输入时显示候选词**　按 [安装指南](INSTALL.md) 配置 [自动补全词库](autocomplete/)。

## 文生图 + 图生图工作流详解

一套工作流里同时带文生图和图生图两路，共用模型与提示词。

| 分组 | 内容 |
|---|---|
| ① 模型 + 多 LoRA | `CheckpointLoaderSimple` + `Power Lora Loader (rgthree)`，点「+ Add Lora」加行，左侧圆点开关，每行 model / clip 两个强度 |
| ② 提示词 | `easy wildcards` 词典节点，支持 `__nsfw__` 随机展开、`{a\|b\|c}` 行内随机、`<lora:名字:0.8>` 插 LoRA |
| ③ 文生图 | EmptyLatentImage 832×1216 → KSampler（28 步 / euler_ancestral / normal / cfg 5）→ VAEDecode → 存 `output/t2i/` |
| ④ 图生图 | LoadImage → VAEEncode → KSampler（denoise 0.55）→ VAEDecode → 存 `output/i2i/` |

改图生图的力度就调 denoise：0.35 微调、0.55 中等、0.7 大改。

默认模型 `waiIllustriousSDXL_v140.safetensors`，换成 NoobAI-XL 或其他 Illustrious 系模型也行，节点里直接选。

## dictionaries/

Easy-Use 的 `easy wildcards` 读的词源，一行一个组合，随机取一行。

| 文件 | 标记 | 内容 |
|---|---|---|
| `nsfw.txt` | `__nsfw__` | 16 组状态/场景组合 |
| `nsfw_pose.txt` | `__nsfw_pose__` | 16 组姿势/视角 |
| `nsfw_cloth.txt` | `__nsfw_cloth__` | 12 组服装状态 |

**注意：文件里不能写注释行**，解析器会把 `#` 开头的行也当成词条抽中。加词就加行，加完重启 ComfyUI 生效（词典只在启动时加载一次）。

## autocomplete/

`autocomplete.txt` 是 pysssss Text Autocomplete 的词库，143,200 条 danbooru 标签，其中 10,554 条带中文别名。

格式：`标签,分类,权重,"别名1,别名2"`

- 下划线已统一换成空格（`long hair` 而不是 `long_hair`）
- 权重 = danbooru 使用次数，决定候选排序
- 已排除 loli / shota / underage 等涉及未成年的词条

改完按 F5 刷新页面即可，不用重启。**别用 ComfyUI 设置里的编辑框打开它**（3.5MB 会卡），直接改文件。

## 数据来源

- 标签主库：[DominikDoom/a1111-sd-webui-tagcomplete](https://github.com/DominikDoom/a1111-sd-webui-tagcomplete) 的 `tags/danbooru.csv`
- 中文翻译：[byzod/a1111-sd-webui-tagcomplete-CN](https://github.com/byzod/a1111-sd-webui-tagcomplete-CN) 的 `Tags-zh-full-pack.csv`

两个都是开源项目的数据集，此处仅做合并与格式转换。

## 安装位置

见 [INSTALL.md](INSTALL.md)。
