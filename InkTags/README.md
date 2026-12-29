# 墨笺 InkTags

ComfyUI 本地中英文标签编辑器和 Forge Prompt All-in-One 扩展分组。包含成人向文字标签，分类仅供检索。包内不含图片或个人收藏。

## ComfyUI

把 InkTags 文件夹复制到 ComfyUI/custom_nodes，重启并刷新页面，点击右下角的「词库」。选择节点后编辑，点击应用写回。翻译按标签匹配。

可选的本机图库功能需要在启动 ComfyUI 前把环境变量 INKTAGS_FORGE_ROOT 设置为包含 outputs、extensions 和 models 的 Forge 根目录。只在可信的本机环境启用，使用 localhost 或 127.0.0.1 访问。未设置时图库为空。

## Forge

将 Forge 目录下两个文件复制到 extensions/sd-webui-prompt-all-in-one/group_tags 后重启。已有 append.yaml 时先备份并合并列表，避免覆盖。

## 数据来源

标签来自 Prompt All-in-One 中文分组、a1111-sd-webui-tagcomplete 和 https://github.com/amenorira/danbooru-tags-data-zh 。第三方数据保留各自许可，后者的条款见 InkTags/LICENSE-data.txt 和 Forge/LICENSE-InkTags.txt。
