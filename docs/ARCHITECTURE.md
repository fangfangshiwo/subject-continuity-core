# Subject Continuity Architecture / 主体连续性架构

```mermaid
flowchart TD
    A["User Input / 用户输入"] --> B["Subject Context / 主体上下文"]
    X["Opaque External Context / 不透明外部上下文"] --> B
    B --> C["Cognitive Engine / 认知引擎"]
    C --> D["Response / 回应"]
    C -. "No mutation authority / 无修改权" .-> E["Identity and State / 身份与状态"]
```

## Public boundary / 公开边界

| Included / 包含 | Excluded / 排除 |
|---|---|
| Identity kernel model / 身份内核模型 | Memory schemas / 记忆数据结构 |
| Self-state model / 自我状态模型 | Storage implementation / 存储实现 |
| Change authorship / 变化作者权 | Retrieval and ranking / 检索与排序 |
| Protected-field governance / 受保护字段治理 | Weighting and salience / 权重与显著性 |
| Cognitive-engine protocol / 认知引擎协议 | Import and migration tools / 导入与迁移工具 |
| Opaque context port / 不透明上下文接口 | Relationship-memory algorithms / 关系记忆算法 |

The public core knows only that an authorized context string may be supplied. It does not know
where that context came from, how it was stored, ranked, selected, weighted, or migrated.

公开核心只知道系统可以提供一段已授权的上下文字符串。它不知道这段上下文来自哪里，也不知道其存储、排序、选择、赋权或迁移方式。

