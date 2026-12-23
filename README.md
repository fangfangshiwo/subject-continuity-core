# Subject Continuity Core / 主体连续性核心

**A runnable local-memory community edition with a replaceable cognitive engine.**

**一个可以独立运行、可替换认知引擎的本地长期记忆社区版。**

Subject Continuity Core combines a small subject-continuity reference architecture with a
local, inspectable memory layer. The community edition is useful on its own and does not require
the private continuity-governance system.

Subject Continuity Core 将小型主体连续性参考架构与本地、可检查的记忆层组合在一起。社区版可以独立使用，不依赖未公开的连续性治理系统。

> This project does not reproduce or claim to reproduce ChatGPT's official memory system.
>
> 本项目不复刻、也不声称复刻 ChatGPT 官方记忆系统。

## Community memory / 社区记忆能力

- **Local SQLite storage / 本地 SQLite 存储** — memories stay on the user's machine by default. / 记忆默认保存在用户本机。
- **FTS5 + BM25 retrieval / FTS5 + BM25 关键词检索** — works without an embedding model. / 没有向量模型也能运行。
- **Question search / 自然问句检索** — matches adjacent Chinese characters, words and identifiers without requiring the whole question. / 可按连续汉字、单词和编号找回记忆，无须复述整句。
- **Optional semantic retrieval / 可选语义检索** — uses Ollama and `qwen3-embedding:0.6b-q8_0`. / 通过 Ollama 使用 `qwen3-embedding:0.6b-q8_0`。
- **RRF fusion / RRF 倒数排名融合** — combines keyword and vector rankings and removes duplicates. / 融合关键词与向量排序并去重。
- **Source IDs / 来源编号** — every recalled memory can be traced to a stored record. / 每条召回记忆都能追溯到存储记录。
- **Explicit writes / 显式写入** — long-term memory is written only after a user command. / 只有用户明确下令才写入长期记忆。
- **Recent session context / 最近会话上下文** — bounded recent turns support normal multi-turn chat without becoming long-term memory. / 有界的最近对话支持多轮聊天，但不会自动变成长记忆。
- **Replaceable model providers / 可替换模型服务** — Echo, OpenAI-compatible API, or Ollama. / 支持离线回声、OpenAI 兼容接口或 Ollama。
- **Graceful fallback / 自动降级** — if embedding is unavailable, retrieval continues with BM25. / 向量服务不可用时自动继续使用 BM25。

## Quick start / 快速开始

```bash
git clone https://github.com/fangfangshiwo/subject-continuity-core.git
cd subject-continuity-core

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install .

python -m subject_continuity init
python -m subject_continuity configure
python -m subject_continuity chat
```

Windows PowerShell / Windows PowerShell 激活命令：

```powershell
py -3.10 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install .
```

Optional semantic retrieval / 可选语义检索：

```bash
ollama pull qwen3-embedding:0.6b-q8_0
```

The embedding model is about 639 MB and is downloaded from Ollama; it is not included in this
repository. Without it, the system continues in BM25-only mode.

向量模型约 639 MB，由 Ollama 下载，不随本仓库分发。没有它时，系统继续以 BM25 关键词模式运行。

See [Quick start](docs/QUICKSTART.md) for commands, provider configuration, and a cross-session
test. / 命令、模型配置和跨会话验证方法见[快速使用教程](docs/QUICKSTART.md)。

## Chat commands / 聊天命令

```text
/remember 我喜欢简洁回答
/memories
/search 简洁
/update <memory_id> <新内容>
/forget <memory_id>
/exit
```

Normal chat may retrieve memories, but it does not silently promote chat text into long-term
memory. / 普通聊天可以检索记忆，但不会静默把聊天内容晋升为长期记忆。

## Architecture / 架构

![Community memory runtime / 社区记忆版运行链路](docs/assets/community-runtime.png)

## Public and private boundary / 公开与私有边界

| Included in this repository / 本仓库包含 | Not included / 不包含 |
|---|---|
| Local memory CRUD / 本地记忆增删改查 | Automatic memory promotion / 自动记忆晋升 |
| SQLite, FTS5, BM25 / SQLite、FTS5、BM25 | Dual-weight policy / 双权重策略 |
| Optional embeddings and RRF / 可选向量与 RRF 融合 | Memory conflict state machine / 记忆冲突治理状态机 |
| Manual writes and deletion / 人工写入与删除 | Private change-authorship decision logic / 私有变化作者权判定逻辑 |
| Source IDs and basic provenance / 来源编号与基础溯源 | Subject recognition and relationship mapping / 主体识别与关系映射 |
| Public identity and engine interfaces / 公开身份与模型接口 | Real memories, relationship data, and private evaluations / 真实记忆、关系数据与私有评测集 |

The public edition exposes the usable memory plumbing, not the private decision system that
decides what deserves promotion, whose account wins a conflict, or who authored a change.

公开版提供可用的记忆管线，但不公开“什么值得晋升、冲突时相信谁、变化由谁创造”的私有决策系统。

## Existing continuity core / 原有连续性核心

- **Identity Kernel / 身份内核** — stable identity, relationship definition, and principles. / 稳定身份、关系定义和原则。
- **Self-State / 自我状态** — current focus, unresolved questions, goals, and interpretation. / 当前关注、未决问题、目标和自我解释。
- **Change Authorship labels / 变化作者权标签** — records the declared source of a proposed change. / 记录变化提案所声明的来源。
- **Governance Gate / 治理闸门** — prevents silent replacement of protected public fields. / 阻止受保护公开字段被静默替换。
- **Cognitive Engine Port / 认知引擎接口** — keeps model providers replaceable and non-authoritative. / 让模型服务可替换且不掌握身份修改权。

## Tests and fictional demo / 测试与虚构示例

```bash
python -m pip install -e ".[dev]"
pytest -q
python examples/fictional_subject/demo.py
python -m subject_continuity doctor
```

The included example is fictional and contains no private data. / 示例完全虚构，不包含私人数据。

## Privacy / 隐私

Do not commit local databases, configuration files, API keys, real identity kernels, private
conversations, or relationship data. Review every staged file before publishing; `.gitignore`
is not a security boundary.

不要提交本地数据库、配置文件、API 密钥、真实身份内核、私人对话或关系数据。发布前必须检查每个暂存文件；`.gitignore` 不是安全边界。

## Status / 状态

Version 0.2.1 is an alpha community-memory edition. It is a runnable reference implementation,
not a full private continuity product. / 0.2.1 是 Alpha 社区记忆版：它是可运行的参考实现，不是完整私有连续性产品。

## License / 许可证

MIT License. Private governance and commercial components may connect through the public
interfaces without being included in this repository. / 采用 MIT License（MIT 许可证）。私有治理与商业组件可以通过公开接口接入，无须包含在本仓库中。
