# Changelog / 更新日志

## 0.2.1 - Question retrieval / 自然问句检索

- Search confirmed records using adjacent Han characters and word coverage. / 使用相邻汉字和单词覆盖度检索已确认记忆。
- Reserve candidates for complete keyword matches before widening the search. / 优先保留完整命中，再扩大候选范围。
- Check compound identifiers in keyword and vector results. / 在关键词和向量结果中核对复合编号。
- Keep storage, write permissions, source IDs and model interfaces unchanged. / 保持存储结构、写入权限、来源编号和模型接口不变。

## 0.2.0 - Community memory edition / 社区记忆版

- Added local SQLite memory storage and explicit CRUD. / 加入本地 SQLite 记忆存储与显式增删改查。
- Added FTS5/BM25 keyword retrieval. / 加入 FTS5/BM25 关键词检索。
- Added optional Ollama embeddings with `qwen3-embedding:0.6b-q8_0`. / 加入可选 Ollama 向量检索。
- Added vector similarity, RRF fusion, deduplication, and Source IDs. / 加入向量相似度、RRF 融合、去重与来源编号。
- Added BM25 fallback when embeddings are unavailable. / 向量服务不可用时自动降级为 BM25。
- Added Echo, OpenAI-compatible API, and Ollama provider choices. / 加入离线回声、OpenAI 兼容接口和 Ollama 服务选项。
- Added local initialization, configuration, chat, and diagnostics commands. / 加入本地初始化、配置、聊天与诊断命令。
- Added bounded recent-session context without automatic long-term promotion. / 加入有界的最近会话上下文，但不会自动晋升为长期记忆。
- Restricted the local application directory and memory database to owner-only permissions on supported systems. / 在支持的系统上将本地目录和记忆数据库限制为仅所有者可访问。
- Kept automatic promotion, dual weighting, conflict governance, subject recognition, relationship mapping, real data, and private evaluations out of the public repository. / 自动晋升、双权重、冲突治理、主体识别、关系映射、真实数据和私有评测继续不公开。
- Clarified that the project does not reproduce ChatGPT's official memory system. / 明确本项目不复刻 ChatGPT 官方记忆系统。

## 0.1.0 - Public subject skeleton / 公开主体骨架

- Added identity kernel and self-state models. / 加入身份内核与自我状态模型。
- Added explicit change-authorship labels. / 加入明确的变化作者权标记。
- Added protected-field governance. / 加入受保护字段治理。
- Added replaceable cognitive-engine protocol. / 加入可替换认知引擎协议。
- Added opaque external-context interface. / 加入不透明外部上下文接口。
- Excluded all memory-library implementation. / 排除全部记忆库实现。
