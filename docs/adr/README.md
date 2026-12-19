# 架构决策记录

本目录记录那些逆转成本很高的架构决策。流程定义见[工程流程](../engineering-process.md)。

## 格式

```text
# ADR-NNNN: 标题

- 状态：proposed | accepted | superseded by ADR-XXXX
- 日期：
- 议题：
- 相关：

## 背景
## 决策
## 理由
## 考虑过的替代方案
## 后果
## 验证
## 未决问题
```

## 规则

- 按顺序编号。不要重新编号或删除 ADR。
- 已接受的 ADR 不得编辑以改变其含义。应编写新的 ADR 来取代它。
- 产生决策的议题链接到该 ADR，ADR 也反向链接到议题。
- 实现该决策的 pull request 引用对应的 ADR。

## 索引

| ADR | 标题 | 状态 | 议题 |
|---|---|---|---|
| 0001 | [单核心架构](0001-single-core-architecture.md) | 已接受 | #9 |
| 0002 | [知识库元数据隔离](0002-kb-metadata-isolation.md) | 已接受 | #1 |
| 0003 | [向量索引隔离](0003-vector-isolation.md) | 已接受 | #1 |
| 0004 | [文件标识链](0004-file-identity-chain.md) | 已接受 | #2 |
| 0005 | [链接存储历史策略](0005-linked-storage-history.md) | 已接受 | #2 |
| 0006 | [引用锚点与版本管理](0006-citation-anchors.md) | 已接受 | #2 |
| 0007 | [Claim–Evidence 模型](0007-claim-evidence-model.md) | 已接受 | #3 |
| 0008 | [索引一致性](0008-index-consistency.md) | 已接受 | #4 |
| 0009 | [解析技术栈](0009-parsing-stack.md) | 已接受 | #5 |
| 0011 | [评测基线](0011-evaluation-baseline.md) | 已接受 | #7 |
| 0012 | [服务器版多租户演进](0012-server-tenancy.md) | 已接受 | #8 |
| 0013 | 保留与清除策略 | 计划中 | — |
| 0014 | [硬链接下的来源位置唯一性](0014-source-location-uniqueness.md) | 已接受 | #2 |
| 0015 | [本地服务边界与 HTTP API v1](0015-local-service-boundary.md) | 已接受 | #9 |
| 0016 | [金标准版本管理与公开切片标注](0016-gold-versioning-public-annotations.md) | 已接受 | #7、#9 |

ADR-0001 由架构评审预留，现已作为 G3 关卡的一部分在议题 #9 中记录并接受。所有已记录
的决策均已接受；ADR-0013（保留与清除）仍处于计划中。
