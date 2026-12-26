# DSH Persona Mimic

面向 DeepSeek Harness 的 QQ 群聊风格插件。支持按群选择人物、导入 CSV、在本地检索对话样本，并通过当前 Agent 预设生成回复。目标环境为 Windows、腾讯版 @tencent-connect/dsh-qqbot 0.5.6 和预设工作室。

## 安装

准备 Node.js 22+ 和带 SQLite FTS5 的 Python 3.11+，确保 DSH 能运行 python。下载仓库或解压发布包后保留整个目录。在 DSH 的插件页面添加本地包，例如：

    link:C:/Plugins/dsh-persona-mimic

也可以使用仓库安装地址：

    github:adc5555/dsh-persona-mimic

重启 DSH，打开侧栏「人物模仿」。首次加载会在用户主目录的 .dsh-persona-mimic 下创建空配置和数据库。可通过环境变量 DSH_MIMIC_HOME 指定独立的绝对目录。若面板找不到 Python，将此目录下 config.json 的 python 改为解释器绝对路径。

## 导入与使用

1. 点击「导入 CSV」，选择 UTF-8 或 GB18030 文件。每次最多 16 MB、15 万行。
2. 群聊文件需要「时间,发送者,内容」，时间示例为 2025-01-01 10:31:10。整理好的单人对话使用「发送者,上文,回复」。同名合并，确认前检查预览。原始群聊按邻近发言推断回复关系，可能误配。
3. 选择默认人物或特定群，点击应用。群内可以关闭模仿，也可恢复继承。
4. 在 QQ 群发送 /preset mimic-chat 后发送 /new。也可在自己的预设中添加 @local/dsh-persona-mimic。请使用低权限预设。未收到的群消息无法参与判断。
5. 可选管理指令为「模仿 列表」「模仿 当前」「模仿 切换 昵称」「模仿 关闭」。默认 admins 为空。授权依赖 QQ 网关的文本标签，不能用于强身份认证，建议优先用面板。

## 可选的向量检索

默认可使用 BM25。启用混合检索需在同一 Python 环境运行 python -m pip install -r requirements.txt。从 [BGE 中文模型](https://huggingface.co/Xenova/bge-small-zh-v1.5) 获取 vocab.txt 和 onnx/model_quantized.onnx，分别放到数据目录下的 model/vocab.txt 和 model/model.onnx。点击「补建向量」或运行 python rag.py embed。模型缺失时仅用关键词检索。

## 隐私和测试

仓库不含真实聊天数据、人物档案、凭据或模型权重。只导入有权使用的语料，并告知群成员机器人身份。导入、建档与检索在本机完成。生成回复时，当前对话、风格摘要和最多三条样本会进入宿主会话，可能被保存并发送给配置的模型服务。规则过滤不能保证完全匿名。

运行 npm test 进行本地测试。面板追加不生成盲测集。若需盲测，在独立的 DSH_MIMIC_HOME 目录运行 python rag.py build 文件路径，该操作会重建该目录的语料库。使用 python blind.py 昵称 预览，只有 --live 会使用 DEEPSEEK_API_KEY 和 DEEPSEEK_MODEL 调用外部 API。不要提交配置、样本或本机数据。
