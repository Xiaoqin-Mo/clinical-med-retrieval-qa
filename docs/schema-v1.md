# Schema v1

- **状态：** 已于 2026-12-02 在 `main` 上实现
- **事实来源：** [`src/indexa/storage/migrations/0001_schema_v1.sql`](../src/indexa/storage/migrations/0001_schema_v1.sql)
- **关卡：** G3 工程基础

Schema v1 把已接受的数据模型决策转化为表、键与约束。它是仓库中的第一批应用代码。

## 如何应用与检查

```powershell
uv sync --locked
uv run pytest
```

迁移执行器只向前应用带编号的 `.sql` 文件，在 `schema_migrations` 中以 SHA-256 校验和
记录每个版本，并在已应用的迁移被编辑时拒绝启动。

在启动时和 CI 中，schema 审计会内省 `sqlite_master`，并在任何隔离违规时失败。它检查
的是实际存在的数据库，而不是迁移文本，因此未来迁移添加的任何内容也会被审计。

## 增量迁移

- `0002_ingest_observations.sql`——为 `source_locations` 增加可空的 `size_bytes` 与
  `mtime_ns`，使手动重扫可以跳过对元数据未变化文件的哈希。没有表或约束变化；审计对
  该表保持原样覆盖。

## 表

| 分组 | 表 | ADR |
|---|---|---|
| 多租户 | `tenants`、`principals` | 012 |
| 知识库 | `knowledge_bases` | 002、012 |
| 标识链 | `sources`、`source_locations`、`documents`、`content_versions`、`extractions` | 004 |
| 索引 | `index_generations`、`chunks`、`index_outbox` | 008 |
| 去重 | `content_blobs` | 002 |
| Claim | `claims`、`evidence_spans`、`claim_occurrences`、`claim_evidence_spans`、`claim_evidence_claims`、`claim_relations`、`inference_steps` | 007 |
| 产物 | `artifacts`、`artifact_versions`、`artifact_claims`、`verifications` | 007 |
| 审计 | `audit_events` | 012 |
| 基础设施 | `schema_migrations` | — |

每张表都是 `STRICT`。每张承载知识库数据的表都携带 `tenant_id` 与 `kb_id`，对它的每个
引用都是覆盖这两列的复合外键。

## 强制矩阵

“结构性”表示数据库拒绝该操作。“已审计”表示 CI 与启动时检查它。“延后”表示约束需要
的代码尚不存在。

| 不变量 | 强制方式 |
|---|---|
| ADR-002 I1——每张用户数据表都有 `kb_id NOT NULL` | 已审计（`schema_audit`） |
| ADR-002 I2——每个引用在复合外键中包含 `kb_id` | 结构性 + 已审计 |
| ADR-002 I3——每个仓储方法都要求 `Scope` | 结构性（`ScopedRepository` 无无作用域构造函数）+ 已审计（`test_repositories`） |
| ADR-002 I4——SQL 只存在于 `storage/` | 已审计（`test_sql_confinement`） |
| ADR-002 I5——跨知识库引用不可能 | 结构性（`test_isolation`） |
| ADR-002 I6——去重绝不跨知识库 | 结构性（`content_blobs` 键） |
| ADR-002 I7——导出与删除带作用域 | 延后 |
| ADR-002 I8——错误不泄露其他知识库 | 延后 |
| ADR-007 C1——AI claim 记录模型与提示版本 | 结构性（`CHECK`） |
| ADR-007 C3、C9——证据锚定不可变 extraction；被引用证据不可删除 | 结构性（`ON DELETE RESTRICT`） |
| ADR-007 C4——生成的 claim 绝不作为来源 claim 呈现 | 结构性（`artifact_claims` 上的触发器） |
| ADR-007 C7——产物版本不可变 | 结构性（触发器只允许改 `is_stale`） |
| ADR-007 C8——claim、证据与产物共享同一知识库 | 结构性（复合外键） |
| ADR-007 C2——每个来源 claim 都有出现记录 | 延后（需要摄取顺序） |
| ADR-007 C5——矛盾是显式的 | 延后（策略，不是 schema） |
| ADR-007 C6——多跳结论有推理步骤 | 延后（需要生成流水线） |
| ADR-007 C10——每条已发布引用都有校验 | 延后（需要渲染门禁） |
| ADR-008 S2——每个 outbox 行携带 `kb_id` 与 `generation_id` | 结构性 |
| ADR-008 S3——确定性 point ID | 延后（代码，不是 schema） |
| ADR-008 S5——查询只读取活跃 generation | 结构性（部分唯一索引 + `CHECK (is_active = 0 OR state = 'ready')`） |
| ADR-008 S1、S4、S6、S7、S8——提交顺序、幂等、重建、对账、死信 | 延后（worker） |
| ADR-012——租户边界与 principal 身份 | 结构性 + 已审计 |

## 编写 schema v1 时做出的决策

这些是 ADR 留空或无法表达的取舍。每项都在迁移文件中以注释可见。

1. **来源位置唯一性**——ADR-004 同时说“每个 Source 只有一行是当前行”和“硬链接：一个
   Source 拥有多个当前位置”。Schema 按路径实现唯一性，并允许一个 Source 有多个当前行。
   由 [ADR-014](adr/0014-source-location-uniqueness.md) 解决。
2. **`content_versions` 同时属于一个 Source 和一个 Document。** ADR-004 把它画在 Source
   之下；多文档容器需要按文档的版本。两个外键都存在，复合键把文档固定到其来源，因此
   二者永远不会不一致。
3. **`index_outbox` 携带 `tenant_id`。** ADR-008 的 DDL 早于 ADR-012，而 ADR-012 要求
   每张受作用域约束的表都有租户。
4. **`audit_events` 按租户限定，而不是按知识库限定。** 删除知识库本身就是一条审计
   事件，因此 `kb_id` 可空且不携带外键。
5. **删除知识库分两阶段。** outbox 从 `knowledge_bases` 级联；先删除行会丢弃待处理的
   `drop_collection` 事件并泄漏 Qdrant collection。
6. **`grants`、`roles`、`tenant_memberships` 与 `jobs` 不在 schema v1 中。** 前三个属于
   服务器版（ADR-012）；`jobs` 属于摄取流水线，将随它一起设计。以后添加表是向前迁移；
   向二十张已有表添加 `tenant_id` 则不是——这就是现在预留多租户列而不添加这些表的
   原因。

## 仓储层

`indexa.storage.repositories` 将每次读取绑定到作用域。隔离保证来自类的形态，而不是每个
方法各自记得加谓词：

- 不使用真实作用域构造仓储会抛错。
- 每次读取都经过 `_select`，它在前面加上 `tenant_id = ? AND kb_id = ?`。子类不绕过基类
  就无法返回另一个知识库的行。
- 如果具体仓储自行调用 `.execute(`，测试会让构建失败。

有两个基类。`ScopedRepository` 接收 `Scope(tenant_id, kb_id, principal_id)`，几乎所有
地方都使用它。`TenantScopedRepository` 接收 `TenantScope(tenant_id, principal_id)`，
供 `knowledge_bases` 使用——它没有 `kb_id` 列，因为知识库作用域指向的正是它。

Schema v1 提供 `KnowledgeBaseRepository`、`SourceRepository`、`DocumentRepository` 与
`EvidenceRepository`。`EvidenceRepository.resolve` 在一次带作用域的读取中把锚点连接到
其 extraction、文档与来源；它是引用解析端点的存储半边。写入方法将随拥有其事务边界的
摄取服务一起到来；现在添加它们会在调用方存在之前固定一种形态。

## 尚未实现

Schema v1 与仓储基类是 G3 的一部分。G3 中仍未完成：

- 仓储上的写入路径，以及拥有它们的摄取服务。
- 针对真实 v1 之前数据库的迁移测试——目前还没有更早版本，因此测试套件覆盖应用、
  幂等、校验和漂移与回滚。
- ADR-011 的评测工具。

OpenAPI v1 与服务边界已经实现；见 [API v1](api-v1.md) 与
[ADR-015](adr/0015-local-service-boundary.md)。Sidecar 监督已经实现；见
[桌面监督](desktop-supervision.md)。
