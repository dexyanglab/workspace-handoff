# Workspace Handoff

在同一个 Windows 用户下切换 Codex 实例后，从原工作区的本机对话继续任务。支持中文提示词。仅依赖 Python 标准库。

## 安装

使用 Windows PowerShell、Git 和 Python 3.10 或更高版本。确认目标目录尚不存在，执行

```powershell
git clone https://github.com/dexyanglab/workspace-handoff.git "$HOME/.agents/skills/workspace-handoff"
```

打开原项目文件夹并新建 Codex 对话，输入「$workspace-handoff 继续上个账号的工作」。如果出现多个候选，说明要继续的任务。若技能列表没有刷新，重启 Codex。

## 工作原理

Codex 负责写入本地日志。技能按需读取当前工作目录对应的用户消息和助手回复，排除当前线程，默认跳过已归档会话。按完整目录匹配，子目录、重命名目录和新的临时聊天目录不会自动合并。每页最多读取 16000 个字符，可向前翻页。

默认检查当前 CODEX_HOME、用户目录下的 .codex 和 Codex-Instance2/codex-home。其他配置可以在 resume.py 的 HOMES 列表中添加。脚本依赖 Codex 本地 JSONL 日志格式，格式变更可能影响读取。日志删除后无法恢复，工具调用和附件不会单独迁移。

## 隐私

限自己有权访问和共享的账号及项目使用。脚本本身只读，不联网，不上传日志，不修改 Codex 数据库。调用技能时，选中的历史文本和候选摘要会进入当前账号的模型上下文。简单脱敏无法识别所有秘密。请勿跨越组织或保密边界使用。

## 验证

在仓库根目录运行 `python -B -X utf8 test_resume.py`。测试使用临时模拟数据，覆盖目录隔离、当前线程排除、分页及敏感字段过滤。
