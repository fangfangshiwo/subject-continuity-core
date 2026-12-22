# Security Policy / 安全策略

## Local-first does not mean risk-free / 本地优先不等于零风险

The community edition stores memories and configuration on the user's machine. It does not ship
real memories, identity data, relationship mappings, API keys, or the private governance core.

社区版把记忆与配置保存在用户本机。本仓库不携带真实记忆、身份数据、关系映射、API 密钥或私有治理核心。

## Never commit / 禁止提交

- API keys, tokens, passwords, or `.env` files / API 密钥、令牌、密码或 `.env` 文件；
- local SQLite databases or exported conversations / 本地 SQLite 数据库或导出的对话；
- real identity kernels, relationship data, or private context / 真实身份内核、关系数据或私有上下文；
- signatures, encryption keys, private evaluations, or proprietary governance code / 签名材料、加密密钥、私有评测或专有治理代码。

Review every staged file and the complete Git history before publishing. `.gitignore` is a
convenience, not a security boundary.

发布前检查每个暂存文件和完整 Git 历史；`.gitignore` 只是辅助工具，不是安全边界。

## Provider privacy / 模型服务隐私

Local storage does not guarantee that every prompt stays local. When an OpenAI-compatible remote
provider is configured, the compiled prompt and recalled memory context are sent to that provider.
Echo mode and a fully local Ollama setup can operate without sending prompts to a remote model.

本地存储不代表所有提示词都留在本地。配置 OpenAI 兼容远程服务后，编译后的提示词和召回记忆上下文会发送给该服务商。离线回声模式和完全本地的 Ollama 配置可以不向远程模型发送提示词。

Use a dedicated, least-privilege API key when possible. Do not paste a key into chat, source code,
issues, logs, screenshots, or command history. / 尽量使用权限最小化的专用 API 密钥；不要把密钥粘贴到聊天、源码、议题、日志、截图或命令历史中。

## Database security / 数据库安全

The local database is not encrypted by this project. Anyone who can read the user's data directory
may be able to read stored memories. Use operating-system account protection and full-disk
encryption when the data is sensitive.

本项目不会自动加密本地数据库。能够读取用户数据目录的人，可能直接读取其中的记忆。保存敏感数据时，应使用操作系统账户保护和全盘加密。

On supported systems, the application directory is set to `700` and the configuration and SQLite
files to `600`. These permissions do not replace full-disk encryption. / 在支持的系统上，应用目录权限设为 `700`，配置文件和 SQLite 文件设为 `600`；这不能替代全盘加密。

Deleting a memory removes the active local record but is not guaranteed to erase copies in backups,
filesystem snapshots, remote-provider logs, or previously exported files.

删除记忆会移除当前本地记录，但不能保证同时抹除备份、文件系统快照、远程服务日志或此前导出的文件。

## Embedding fallback / 向量降级

If the Ollama embedding service or model is unavailable, the system falls back to BM25 keyword
retrieval. A fallback is not a security failure, but it may change recall quality. / Ollama 向量服务或模型不可用时，系统降级为 BM25 关键词检索。这不是安全故障，但可能改变召回质量。

## Vulnerability reports / 漏洞报告

Do not include real user data, credentials, or private memory databases in a public issue. Provide a
minimal fictional reproduction instead. / 不要在公开议题中附带真实用户数据、凭据或私有记忆数据库；请使用最小化的虚构复现材料。
