# Community Memory v0.2.1（社区记忆版）快速教程

这是一个能独立运行的本地长期记忆工具：用户明确保存记忆，系统在后续对话中检索并把相关证据交给聊天模型。

![社区记忆版运行链路](assets/community-runtime.png)

## 1. 安装

必须安装 Python 3.10+ 和 Git（版本管理工具）。Ollama（本地模型运行工具）是推荐组件，用于本地向量检索或本地聊天。

```bash
git clone https://github.com/fangfangshiwo/subject-continuity-core.git
cd subject-continuity-core
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
```

Windows（微软视窗系统）：

```powershell
py -3.10 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install .
```

## 2. 下载本地向量模型

```bash
ollama pull qwen3-embedding:0.6b-q8_0
```

模型约 639 MB，只负责语义检索，不负责聊天。未安装或启动失败时，系统自动退回 BM25（关键词排序）。

## 3. 初始化并启动

```bash
python -m subject_continuity init
python -m subject_continuity configure
python -m subject_continuity chat
```

`configure（配置）` 支持三种 Provider（服务商）：

- `echo`：离线回声，只用于检查链路；
- `openai_compatible`：OpenAI-compatible API（OpenAI 兼容接口）；
- `ollama`：Ollama 本地聊天模型。

使用远程 OpenAI-compatible API（OpenAI 兼容接口）时，召回的记忆上下文会发送给该服务商。

## 4. 记忆命令

```text
/remember 我每天早上九点处理猫舍工作
/memories
/search 猫舍
/update <memory_id> <新内容>
/forget <memory_id>
/exit
```

普通聊天只会检索记忆，不会自动写入长期库。

## 5. 验证跨会话记忆

```text
/remember 我最喜欢的项目颜色是紫色
/exit
```

重新启动后先验证本地持久化：

```text
/search 项目颜色
```

如果返回“项目颜色是紫色”和 Source ID（来源编号），说明本地保存与跨会话读取已经生效。

即使没有向量模型，也可以试试换一种问法。以下示例可在新建的测试库中运行：

```text
/remember 松木工坊的备用钥匙放在东门。
/search 松木工坊的备用钥匙在哪儿？
/search 备用钥匙，松木工坊的呢？
```

两次查询都应返回带有相同来源编号的记录。关键词检索仍需要词面线索，无法保证理解所有同义词或判断人物关系。

已安装向量模型时，再输入 `/search 这个方案应该采用哪一种配色`；能够返回同一条记忆，说明语义召回已经生效。

## 公开边界

本仓库只包含可运行的存储、检索、人工管理和模型适配层，不包含自动记忆晋升、双权重、冲突治理、主体识别、关系映射、真实记忆数据或私有评测集。
