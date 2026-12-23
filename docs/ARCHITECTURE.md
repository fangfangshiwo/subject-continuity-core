# Subject Continuity Architecture / 主体连续性架构

## Runtime flow / 运行流程

```mermaid
flowchart TD
    A["User Input / 用户输入"] --> B{"Explicit memory command? / 是否为显式记忆命令"}
    B -->|"Yes / 是"| C["Local SQLite Memory / 本地 SQLite 记忆"]
    B -->|"No / 否"| D["BM25 + Optional Vector Search / BM25 + 可选向量检索"]
    C --> E["Source ID / 来源编号"]
    D --> F["RRF Fusion / RRF 融合"]
    F --> G["Authorized Context / 已授权上下文"]
    G --> H["Subject Context Compiler / 主体上下文编译器"]
    H --> I["Replaceable Cognitive Engine / 可替换认知引擎"]
    I --> J["Response / 回应"]
```

The community edition is a complete local-memory loop: explicit write, local persistence,
retrieval, traceable context injection, and response generation. It does not depend on the
private governance service.

社区版形成完整的本地记忆闭环：显式写入、本地持久化、检索、可追溯上下文注入和回答生成。它不依赖私有治理服务。

## Retrieval / 检索

1. FTS5 supplies BM25 keyword ranking. / FTS5 提供 BM25 关键词排序。
2. When available, Ollama supplies embeddings from `qwen3-embedding:0.6b-q8_0`. / Ollama 可用时，由 `qwen3-embedding:0.6b-q8_0` 生成语义向量。
3. RRF combines independent rankings and deduplicates results. / RRF 合并独立排序并去重。
4. Each result carries a Source ID that points to the local record. / 每条结果携带指向本地记录的来源编号。
5. If embedding fails, the request continues with BM25 only. / 向量服务失败时，本次请求继续使用 BM25。

Question search uses the existing index. It looks for complete coverage first, then retrieves
partial matches using adjacent Han pairs and whole words. Literal matches and higher coverage
rank first within the keyword list. Without FTS5 the same checks run on a scan of confirmed
records. A compound identifier such as B-12 must match in either channel.

自然问句检索沿用现有索引，先保留覆盖全部关键词的记录，再用连续汉字对和完整单词补充候选。
关键词排序优先考虑原文命中和覆盖度。没有全文索引时，同样的检查逐条作用于已确认记忆。
查询中的 B-12 等复合编号在关键词和向量两路都要核对。

The embedding model is a retrieval component, not the conversational model. / 向量模型只负责检索，不负责聊天回答。

## Write authority / 写入权限

The public edition uses explicit user commands for long-term-memory writes. Ordinary model output
has no authority to create, promote, correct, or delete a long-term memory.

公开版只有用户显式命令可以写入长期记忆。普通模型输出无权创建、晋升、纠正或删除长期记忆。

Explicit CRUD and basic provenance are public. Automatic promotion, dual weighting, conflict
resolution, salience policy, relationship mapping, and private change-authorship decisions remain
outside this repository.

显式增删改查与基础溯源是公开能力；自动晋升、双权重、冲突消解、显著性策略、关系映射和私有变化作者权判定不在本仓库中。

## Provider boundary / 模型服务边界

The same compiled context can be sent to:

- Echo / 离线回声模式；
- an OpenAI-compatible API / OpenAI 兼容接口；
- Ollama / Ollama 本地生成模型。

The cognitive engine may understand, reason, and express. It may not silently rewrite the identity
kernel or relabel external changes as autonomous subject growth.

认知引擎可以理解、推理和表达，但不能静默改写身份内核，也不能把外部变化重新标记为主体自主成长。

## Public boundary / 公开边界

| Included / 包含 | Excluded / 排除 |
|---|---|
| Identity kernel and self-state models / 身份内核与自我状态模型 | Real identity or relationship data / 真实身份或关系数据 |
| Protected-field public gate / 受保护字段公开闸门 | Private authorship decision core / 私有作者权判定核心 |
| SQLite memory schema and CRUD / SQLite 记忆结构与增删改查 | Automatic promotion policy / 自动晋升策略 |
| FTS5, BM25, optional embeddings, RRF / FTS5、BM25、可选向量、RRF | Dual weights and private salience thresholds / 双权重与私有显著性阈值 |
| Explicit writes and Source IDs / 显式写入与来源编号 | Conflict-governance state machine / 冲突治理状态机 |
| Echo, OpenAI-compatible, and Ollama adapters / 回声、OpenAI 兼容接口与 Ollama 适配器 | Subject recognition and relationship mapping / 主体识别与关系映射 |
| Fictional examples and public tests / 虚构示例与公开测试 | Private datasets and evaluation suites / 私有数据与评测集 |

## Non-claim / 非主张

This is an independently designed reference implementation. It does not reproduce, verify, or
claim equivalence with ChatGPT's official memory architecture.

这是独立设计的参考实现，不复刻、不验证、也不主张等同于 ChatGPT 官方记忆架构。
