# 墨笺 ForgeDesk · Windows 最终版

[下载 Windows x64 单文件 EXE](https://github.com/2891221528/comfyui-workflows1/raw/refs/heads/forgedesk-dual/ForgeDesk.exe) · [下载双端完整包](https://github.com/2891221528/comfyui-workflows1/archive/refs/heads/forgedesk-dual.zip)

## EXE 快速开始

将 ForgeDesk.exe 放进 Forge 根目录下的 ForgeDesk 文件夹，确保该目录可写。升级时保留原有 settings.json、profiles.json 和 poses.csv。双击启动，其他安装位置可使用「高级自定义 → 选择 Forge 目录」。程序未做数字签名，下载后可用 PowerShell 的 Get-FileHash 核对 SHA256SUMS.txt。

桌面版无需另装 Python。生成仍需开启 Forge 的 --api 服务。AI 放大使用 Forge 自带的 python/python.exe 及本地权重。单个 EXE 不安装网页标签页，网页端请下载完整包，解压后把含 scripts 的目录作为 extensions/ForgeDesk 安装。

本版包含自动恢复、保存和载入 CSV 方案、编辑 LoRA 权重、另存和删除方案、可选保留原图。删除 CSV 方案前会备份。个人提示词、预览记录与设置保存在本机，请勿上传设置和备份文件。

从源码构建可在项目目录运行 python -m PyInstaller --clean --noconfirm ForgeDesk.spec，需要 Python、Pillow、Tk 和 PyInstaller。
## 源码运行说明

在 Windows 上用本机 Forge 和 CSV 方案批量出图。使用当前模型，只连接 127.0.0.1，不修改 Forge 全局设置。无需打开聊天。

## 开始

1. 准备 Python 3.10 或更新版本，带 tkinter 和 Pillow。缺少 Pillow 时运行 `python -m pip install Pillow`。
2. 把整个 ForgeDesk 文件夹放到 Forge 根目录，与 styles.csv 同级。如果放在别处，在「高级自定义」里选择 Forge 目录。
3. 用 --api 启动 Forge，网页可以打开后双击「启动墨笺.cmd」。默认端口 7860，点「检测连接」查看当前模型。
4. 左侧搜画风名称，选中后点「＋ 固定」。把角色特征写进固定正向框。选择「分类随机」和姿势分类，填张数，点「预览整批」，核对后点「开始生成」。默认一次运行两张，启动工具本身不会出图。

## 组合规则

- 读取 styles.csv 和同目录 styles_integrated.csv。随附 poses.csv 提供 400 条动作，重名保留原 CSV 条目。不会修改你的 CSV。选择其他 CSV 时只读所选文件。
- 每张图使用固定正反向词，然后按加入顺序叠加固定方案，再取一条姿势或自选方案。支持方案中的 {prompt} 占位符。双击左边的库条目加入固定，双击已选项移除。选中后点查看可核对内容。
- 分类随机仅抽取名称以「姿势｜」开头的方案，一轮不重复。自选随机或自选顺序仅用自选池。仅固定跳过这一步。手动选择的方案可能含预设角色、权重或互相冲突的词，先预览。
- 高级自定义中的 A、B、C 三组在上述组合之后追加。每行一个词组，也可以写 @ 后紧接 CSV 方案名。组合遍历按 C、B、A 的顺序进位。例如 2 个角色 × 3 个场景 × 2 种光影，张数填 12 可遍历一次。想保持姿势不变就把姿势加入固定并选仅固定。逐行配对时各组独立循环。固定词写 {morning|sunset} 可以随机二选一。
- 抽取编号控制方案抽取和花括号选项，图像种子控制扩散噪声。默认 -1 每张由 Forge 随机决定；整批同种配合 -1 会先抽一次；逐张递增适合对比。预览后未修改设置即沿用该轮计划，种子 -1 仍由 Forge 生成。
- 高级窗口可保存多套有名字的配置。主界面点保存、开始或正常关闭都会保存当前设置。运行中改动下轮生效，停止后续会等当前步骤结束，不打断别人的任务。
- 输出默认在 Forge 的 outputs/ForgeDesk/日期 目录，双击预览打开图片。PNG 附带生成信息，请留意分享时的隐私。

## 放大及细化

默认保存原图，再用独立 Python 进程分块放大。不调用 Forge 的 Extras 或内置高清修复。使用 Forge 根目录的 python/python.exe、torch 和 spandrel，以及以下本地权重之一。

- Anime6B 使用 models/RealESRGAN/RealESRGAN_x4plus_anime_6B.pth
- 4x-UltraSharp 使用 models/ESRGAN/4x-UltraSharp.pth

只用可信的本地 Forge 安装。选择 1 倍跳过放大。模型加载失败或显存不足时自动改用 Lanczos 插值，运行记录和文件名会注明。仅放大已有图支持多选，不需要开启 Forge 服务。AI 放大仍需本地运行环境。

可选二次细化会在生成并放大后调用 img2img，另存一份，尺寸向下对齐到 8 的倍数，可能改变细节。默认关闭。若 Forge 卡在旧任务，先确认没有别的任务再重启 Forge。输出路径、配置文件、日志及图片不要提交到公开仓库。

## 正向与反向词库

点输入框旁的「词库」，按分类、子分组筛选，或输入中英文和别名搜索。反向入口默认显示反向提示词，也可切换至全部标签。选择「CSV 方案」时只读当前方向的非空列，带 {prompt} 的方案会包裹当前草稿。写入后会保存为普通提示词，避免再把相同方案加到固定列表。

点词卡追加，支持撤销选词和直接编辑草稿。Ctrl + Enter 写入当前框，Esc 放弃。首次打开需载入 tags.gz，搜索完全离线。词库含成人向文字标签。数据与本仓库 InkTags 词库一致，含 Prompt All-in-One、TagComplete 和 [中文标签库](https://github.com/amenorira/danbooru-tags-data-zh)，保留[数据许可](LICENSE-data.txt)。
## Forge 网页导入
将 forge-extension 文件夹复制到 Forge 的 extensions 目录并命名为 forgedesk-import，重启 Forge。墨笺中点「复制到 SD WebUI」，文生图页点「从墨笺导入」。只传首张参数，二次细化开启且倍率大于 1 时附带高清参数。浏览器不允许读取剪贴板时可粘贴到正向框并点读取参数。

## 双端版安装与使用

把完整目录放在 Forge 根目录的 extensions/ForgeDesk 下，重启带 --api 的 Forge，进入顶部「墨笺」。桌面版可从同一目录运行启动墨笺.cmd，也可单独放在 Forge 根目录下的 ForgeDesk。桌面端和网页端共用同版引擎、模型目录、CSV 和词库。桌面设置与网页临时选择相互独立。请仅在可信的本机环境使用，无需对外开放端口。默认访问本机 7860，使用自定义端口时请明确传 --port。

网页支持正反向词库、固定和随机方案、组合遍历、预览、批量生成、高清放大与细化。预览后保持设置不变可复用抽取结果。批次完成后显示最近 12 张，全部文件保存在 outputs/ForgeDesk。启动后新增的 CSV 方案需重新载入 Forge 界面。桌面端另有配置库和多文件放大。可选的 forge-extension 目录只用于把桌面参数复制到原生文生图页面，使用独立墨笺标签无需再安装它。

### 数据
tags.gz 来源于 InkTags，含 Prompt All-in-One、a1111-sd-webui-tagcomplete 和 amenorira/danbooru-tags-data-zh 数据。详见 LICENSE-data.txt。私人配置、出图及模型不在包内。

