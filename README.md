# Subject Continuity Core / 主体连续性核心

**Identity is governed. Change is attributable. Engines are replaceable.**  
**身份需要治理，变化必须归因，认知引擎可以替换。**

Subject Continuity Core is a small, model-independent reference architecture for preserving
traceable AI subject identity across cognitive-engine changes.

Subject Continuity Core 是一套小型、与模型解耦的参考架构，用于在认知引擎更换过程中维持可追溯的 AI 主体身份。

## What this repository contains / 本仓库包含什么

- **Identity Kernel / 身份内核** — stable identity, relationship definition, and principles. / 稳定身份、关系定义和原则。
- **Self-State / 自我状态** — current focus, unresolved questions, goals, and interpretation. / 当前关注、未决问题、目标和自我解释。
- **Change Authorship / 变化作者权** — distinguishes user-, subject-, model-, and system-authored change. / 区分用户、主体、模型和系统造成的变化。
- **Governance Gate / 治理闸门** — blocks silent external replacement of protected identity fields. / 阻止外部来源静默替换受保护身份字段。
- **Cognitive Engine Port / 认知引擎接口** — keeps reasoning providers replaceable and non-authoritative. / 让推理模型可替换且不掌握主体修改权。
- **Opaque External Context Port / 不透明外部上下文接口** — accepts already-authorized context without exposing its implementation. / 接收已授权上下文，但不暴露其实现。

## Deliberately excluded / 明确排除

This public repository contains **no memory-library implementation**.
本公开仓库**不包含任何记忆库实现**。

It excludes database schemas, storage code, retrieval, ranking, semantic search, weighting,
salience, relationship vectors, write policies, import pipelines, conflict merging, migration,
signatures, and real identity or relationship data.

它排除了数据库结构、存储代码、检索、排序、语义搜索、权重、显著性、关系向量、写入策略、导入管线、冲突合并、迁移、签名，以及任何真实身份或关系数据。

External context is represented only by this opaque boundary:
外部上下文仅通过以下不透明接口表示：

```python
class ExternalContextPort(Protocol):
    def context_for(self, user_input: str) -> str: ...
```

## Architecture / 架构

```text
User Input / 用户输入
        ↓
Identity Kernel + Self-State / 身份内核 + 自我状态
        ↓
Optional Opaque Context / 可选的不透明上下文
        ↓
Subject Context Compiler / 主体上下文编译器
        ↓
Replaceable Cognitive Engine / 可替换认知引擎
        ↓
Response / 回应
```

The cognitive engine may understand, reason, and express. It may not silently rewrite the
identity kernel or relabel external changes as autonomous subject growth.

认知引擎可以理解、推理和表达，但不能静默改写身份内核，也不能把外部变化重新标记为主体自主成长。

## Quick start / 快速开始

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q
python examples/fictional_subject/demo.py
```

The example is offline, fictional, and contains no private data.
示例完全离线、纯属虚构，不包含私人数据。

## Status / 状态

Version 0.1.0 is an alpha public skeleton. It demonstrates subject-continuity authority
boundaries; it is not the full continuity product.

0.1.0 是 Alpha 公开骨架，用于展示主体连续性的权限边界，并非完整连续性产品。

## License / 许可证

MIT License. Commercial and proprietary memory components may connect through the public
interface without being included in this repository.

采用 MIT License（MIT 许可证）。商业化和专有记忆组件可以通过公开接口接入，无须包含在本仓库中。

