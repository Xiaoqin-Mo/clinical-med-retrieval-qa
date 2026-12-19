# ADR-007: Claim–Evidence 模型

- **状态：** 已接受（2026-12-01 批准）
- **日期：** 2026-12-01
- **议题：** [#3](https://github.com/BerryUIKI/Indexa/issues/3)
- **相关：** ADR-006（引用锚点）、ADR-011（评测）、ADR-005（历史）

## 背景

产品必须区分三类不同的东西：

1. **来源事实与断言。** 文档说了什么，归属于其作者。
2. **AI 综合与推理。** 临床医学知识智能检索与辅助问答系统从一个或多个来源得出的结论。
3. **用户断言。** 用户撰写或编辑的内容。

交接文档要求：当关系仅仅是 AI 推理时，生成的回答绝不能暗示来源支持某个 claim。然而
§7 的图把“AI 推理”当作 claim 与证据的同级项，并用“Claim”同时表示来源断言与生成
结论。这种歧义会导致虚假引用，并使跨文档比较与冲突检测无法定义。

系统还需要对任何结论回答：

- 哪些确切证据支持或反驳它？
- 哪些推理步骤产生了它？
- 哪个产物版本包含它？
- 当来源变化时，哪些产物会受影响？

## 决策

采用 claim 优先的证据模型，明确区分 origin 并使用类型化链接。

### 实体

| 实体 | 职责 | 关键字段 |
|---|---|---|
| `Claim` | 带有不可变 origin 的命题 | `id`、`kb_id`、`origin`、`text`、`normalized_text`、`author_ref`、`confidence`、`temporal_scope` |
| `EvidenceSpan` | 某个 `Extraction` 中不可变的文本范围（ADR-006） | `id`、`kb_id`、`extraction_id`、`char_start`、`char_end`、`quote_hash` |
| `ClaimOccurrence` | 来源 claim 出现的位置 | `claim_id`、`evidence_span_id` |
| `ClaimEvidenceSpan` | 由某个 span 支持的 claim | `claim_id`、`evidence_span_id`、`relation`、`strength`、`basis`、`confidence`、`method_version` |
| `ClaimEvidenceClaim` | 由另一个 claim 支持的 claim | `claim_id`、`target_claim_id`、`relation`、`strength`、`basis`、`confidence`、`method_version` |
| `ClaimRelation` | 两个 claim 之间的关系 | `source_claim_id`、`target_claim_id`、`relation`、`confidence`、`method_version` |
| `InferenceStep` | 从前提到结论的推理 | `conclusion_claim_id`、`premises`、`reasoning_text`、`model`、`prompt_version` |
| `ArtifactVersion` | 不可变的研究产物 | `artifact_id`、`version`、`content`、`created_by`、`created_at` |
| `ArtifactClaim` | 在某个产物版本中呈现的 claim | `artifact_version_id`、`claim_id`、`position`、`rendered_as` |
| `Verification` | 校验 claim–evidence 对的结果 | `claim_id`、`evidence_link_id`、`verdict`、`score`、`method_version` |

使用两张类型化链接表（`ClaimEvidenceSpan`、`ClaimEvidenceClaim`）而不是一张多态证据表，
这样每条链接都有真正的复合外键，`kb_id` 不会发生分叉。

### Claim 来源

| Origin | 断言者 | 必需的来源信息 |
|---|---|---|
| `source` | 来源作者 | 至少一条指向 `EvidenceSpan` 的 `ClaimOccurrence` |
| `ai` | 临床医学知识智能检索与辅助问答系统 | 模型与提示版本；至少一条证据链接或一个 `InferenceStep` |
| `user` | 用户 | 用户标识与编辑时间；证据可选 |

规则：

1. `origin` 不可变。重新归类 claim 会创建一个新的 claim；绝不改变历史。
2. 生成的 claim 在 API、UI 或导出中都绝不能作为来源 claim 呈现。
3. 来源 claim 是“作者断言了某事”的证据，而不是该断言为真的证明。UI 必须把它标注为
   来源断言。
4. AI 推理不是一种证据类型。它是 `origin = ai` 的 claim 加上一条或多条 `InferenceStep`
   记录。

### 关系

| 关系 | 含义 |
|---|---|
| `supports` | 目标支持该 claim |
| `contradicts` | 目标与该 claim 冲突 |
| `qualifies` | 目标补充了条件、范围或例外 |
| `cites` | 一个 claim 引用另一个 claim |
| `mentions` | 提及，但既不支持也不反驳 |

每条链接记录：

- `strength`：`strong`、`moderate` 或 `weak`
- `basis`：`explicit`（文本中明确陈述）或 `inferred`（模型判断）
- `confidence`：`0.0` 到 `1.0`
- `method_version`：产生该链接的模型、提示与规则版本

三种置信度分开保留：

1. `extraction_confidence`：span 是否被正确读取？
2. `relation_confidence`：支持或矛盾的判断是否可靠？
3. `claim_confidence`：命题本身是否可能为真？

它们绝不合并为单一分数。

### MVP 不做全局规范化

每个 claim 出现位置都是独立的 `Claim`。不同文档中的相同句子不会自动合并。以后可以由
`ClaimCluster` 对等价 claim 分组以便跨文档比较，但它不得改写底层 claim 或其证据。

这避免了错误合并并保留了归属信息。跨文档比较使用 claim 之间的关系，而不是去重。

### 时间与实体限定

只有当范围与实体可比较时，矛盾才有意义：

- `temporal_scope` 记录时间范围，例如“2024”或“截至 2025-Q3”。
- `entity_refs` 将 claim 链接到抽取出的实体，以便在比较前解析别名。
- 数值与单位在比较前规范化。
- 矛盾是带置信度与方法版本的**候选**，不会被当作事实断言；高影响情形需要用户确认。

### 生成与校验

回答流水线分为三个阶段：

```text
1. Generation
   Structured output: sections, claims, evidence references, optional inference steps.

2. Verification
   Structural: references exist, same KB, spans resolve, quote hash matches.
   Semantic: NLI or LLM judge checks whether the evidence supports the claim.

3. Rendering
   Render only verified citations. Mark or remove unsupported claims.
   Label AI inference explicitly.
```

规则：

1. 引用来自结构化字段，而不是散文里写出的引用标记。
2. 每个事实性句子至少有一条证据链接或明确的 AI 推理标签。
3. 证据未通过校验的 claim 会被标记为不支持、移除或降级为推测；绝不作为有支持呈现。
4. 多跳结论至少需要一个 `InferenceStep`。
5. 校验结果存入 `Verification`，用于审计与回归测试。
6. 文档是不可信数据。提取文本必须被分隔，且绝不当作指令处理（见架构评审 §1.7）。

### 产物与过期

1. `ArtifactVersion` 不可变；用户编辑会创建新版本。
2. claim 绑定到其被呈现的产物版本。
3. 当来源获得更新的 `ContentVersion` 时，受影响的产物被标记为 `stale`；旧引用仍指向
   原始 `Extraction`。
4. “哪些产物受影响？”通过遍历
   `Source → ContentVersion → Extraction → EvidenceSpan → ClaimEvidence* → Claim → ArtifactClaim → ArtifactVersion`
   来回答。
5. 删除被产物引用的证据或版本会被阻止（`ON DELETE RESTRICT`），除非影响分析已被确认。

## 理由

- 显式 origin 防止最具破坏性的失败模式：把 AI 推理呈现为来源支持。
- 类型化链接让支持、矛盾与限定可查询、可测试。
- `InferenceStep` 让多跳推理可审计，而非黑盒。
- 产物版本化加上不可变证据满足“不得悄悄替换历史证据”的要求。
- 该模型支持跨文档比较与深度研究，无需以后重写 schema。

## 考虑过的替代方案

**只用行内引用。** 模型在句子旁写 `[1]`，系统存储引用。否决：没有 claim 标识、没有
关系类型、没有推理审计，也没有冲突检测的基础。

**每次回答使用临时 claim。** claim 只在生成回答时存在。否决：产物必须版本化并在来源
变化时重新评估；临时 claim 无法支持影响分析。

**MVP 中做全局 claim 规范化。** 跨文档合并相同 claim 为一个实体。否决：错误合并难以
逆转并会破坏归属。延后到 `ClaimCluster` 层。

**把 AI 推理当作一种证据关系。** 否决：它掩盖了来源陈述与模型结论之间的区别。

## 后果

### 正面

- 每个结论都可追溯到证据、推理与产物版本。
- 冲突检测与跨文档比较有明确的数据模型。
- 引用准确率与完整性变得可测量。
- 来源更新可以识别受影响的产物，而不改写历史。

### 负面

- 比仅引用的模型需要更多表与连接。
- 结构化生成与语义校验增加了延迟与模型成本。
- 提示与模型版本必须记录和维护。
- claim 抽取时机（摄取时还是按需）仍是未决问题，并影响成本。

## 验证

1. 来源 claim 至少有一次出现；生成的 claim 有证据或一个推理步骤。
2. 生成的 claim 返回时带有 `origin = ai`，绝不作为来源 claim 呈现。
3. 无支持的引用无法通过校验，且不作为有支持呈现。
4. 矛盾作为带置信度与方法版本的候选存储。
5. 更新来源会将受影响的产物标记为 `stale`，同时旧引用仍可解析。
6. 删除被证据引用的 extraction 会被拒绝。
7. 多跳结论至少有一个 `InferenceStep`。
8. 每条已发布的引用都有一条 `Verification` 记录。

## 不变量

| ID | 不变量 |
|---|---|
| C1 | 每个 AI claim 记录 origin、模型与提示版本 |
| C2 | 每个来源 claim 至少有一个出现 span |
| C3 | 证据锚定到不可变 `Extraction` 的 span |
| C4 | 生成的 claim 绝不作为来源 claim 呈现 |
| C5 | 矛盾是显式的，绝不悄悄隐藏 |
| C6 | 多跳结论有 `InferenceStep` 记录 |
| C7 | `ArtifactVersion` 不可变 |
| C8 | claim、证据与产物共享同一个 `kb_id` |
| C9 | 被引用的证据与版本不可删除（`RESTRICT`） |
| C10 | 每条已发布的引用都有 `Verification` 记录 |

## 未决问题

1. 来源 claim 应在摄取时为每篇文档抽取，还是在文档进入研究工作流时按需抽取？前者改善
   跨文档功能但增加成本。
2. 应使用何种语义校验方法与阈值：NLI 模型、LLM 裁判，还是两者结合？
3. 何时引入 `ClaimCluster`，使用什么相似度方法？
4. MVP UI 应暴露多少 claim 图：仅引用，还是可展开的证据面板？
5. 是否应允许用户创建的 claim 在没有证据的情况下引用 AI claim，应如何标注？

## 批准

由产品负责人在议题 #3 中于 2026-12-01 接受。本决策具有约束力；修改它需要新的取代 ADR。
