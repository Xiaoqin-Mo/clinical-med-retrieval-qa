# 临床医学知识智能检索与辅助问答系统 架构评审

**被评审文档：** `临床医学知识智能检索与辅助问答系统 — Architecture & Engineering Direction` v0.1（2026-11-29）
**评审日期：** 2026-11-29
**评审类型：** 架构评审（只读；无实现）
**输入：** 交接文档、`docs/indexa-repo-audit-2026-11-29.md`、六个现有仓库的审计发现

> **本轮未进行任何实现。** 没有创建代码、目录骨架、依赖清单或数据库 schema。本评审
> 文档是唯一的产物。

---

## 0. 摘要

### 0.1 总体结论

**方向合理，但文档尚未精确到可以冻结数据模型的程度。** 产品原则——证据落地、知识库
隔离、版本管理、模块化单体——是正确的，文档也有用地把已确认的产品决策与候选技术区分
开。然而它目前停留在原则层面，缺少可强制的机制与不变量。照字面实现会在三个方面造成
昂贵的返工。

### 0.2 三个阻塞性问题（在 schema 冻结之前解决）

| # | 问题 | 文档章节 | 照原样实现的后果 |
|---|---|---|---|
| B1 | **知识库隔离被表述为原则，但没有存储/索引机制**；全局去重还制造了跨知识库存在性侧信道 | §2.1、§3.3、§4 | 单条查询遗漏 `kb_id` 过滤就突破隔离；基于哈希的去重可泄露文件存在于另一个知识库 |
| B2 | **链接存储不复制文件**与**历史版本必须保持可访问**直接冲突 | §4.2、§5.2 | 源文件一旦变化或被删除，旧引用无法解析，可追溯性承诺失败 |
| B3 | **“Claim”同时指来源作者的断言与 AI 生成的断言**；证据关系与 AI 推理在一层中混淆 | §7 | 生成的回答可把 AI 推理呈现为来源支持；矛盾检测与引用指标无法定义 |

### 0.3 高风险问题（在 MVP-0 之前解决）

- **文件标识**只依赖路径与哈希；没有原生文件 ID 或移动检测算法，重命名会创建新 Source
  并打断版本链（§5.1）。
- **SQLite 与 Qdrant 没有一致性机制。**“幂等索引”只是一条原则，没有 outbox 或对账
  设计（§13）。
- **解析/嵌入/重排技术栈尚未验证。** Docling、BGE-M3 与 BGE-Reranker-v2-M3 可能超出
  可接受的桌面资源预算（§11）。
- **MVP 范围过大。** 20 项必需能力包含“基础深度研究”，而它依赖 Claim–Evidence、
  跨文档比较与冲突检测——并不是基础能力（§12）。

### 0.4 合理之处

- 明确说明“仅靠 UI 层隔离不够”：隔离是系统属性，不是 UI 属性。
- “删除索引不得删除原始来源”以及“缺失或离线的文件必须保留元数据”。
- “不得用新内容悄悄替换历史证据。”
- “初期采用模块化单体；避免过早拆分为微服务。”
- 评测（Recall@K、引用准确率）是质量要求，且评测语料先于优化。

### 0.5 按领域的结论

| 领域 | 结论 | 严重度 | 实现前需要的决策 |
|---|---|---|---|
| 产品方向与分层 | 可行 | — | 无 |
| 知识库硬隔离 | 原则正确，机制缺失 | **阻塞** | 元数据隔离、向量隔离、去重作用域、agent 作用域、负向测试 |
| 文件标识与版本管理 | 方向正确，模型不完整 | **阻塞** | 标识链、链接历史策略、原生文件 ID、引用锚点 |
| Claim–Evidence | 方向正确，概念混淆 | **阻塞** | claim origin、证据锚点、关系词表、推理步骤、校验门禁 |
| 技术选择 | 候选合理，风险未验证 | 高 | Docling / LlamaIndex / BGE / 本地 Qdrant 的 spike |
| MVP 范围 | 过大 | 高 | 拆分为 MVP-0 / MVP-1 / MVP-2 |
| 服务器演进 | 可延后 | 中 | 预留租户/principal 字段与 RLS 路径 |

---

## 1. 总体架构评审

### 1.1 内部一致性问题

| # | 章节 | 问题 | 建议 |
|---|---|---|---|
| 1 | §4.2 与 §5.2 | “链接存储不复制文件”与“历史文档版本必须保持可访问”冲突 | 决定历史是保留提取文本还是原始字节；见 §3.6 |
| 2 | §5 生命周期 | “文档版本创建 → 索引与嵌入”把内容版本与索引版本合并为一条链 | 拆分为 ContentVersion → Extraction → IndexGeneration；见 §3.5 |
| 3 | §7 图 | “AI 推理”被画成 Claim 的同级项 | AI 推理是生成 claim 的属性加推理步骤，不是证据类型；见 §4.1 |
| 4 | §2、§9 与 §12 | “Agent 优先的摄取”未与“仅 L0/L1”及“agent 建议”协调 | 把摄取定义为确定性的；agent 只推荐与编排 |
| 5 | §2.2 | Workspace 画在知识库内，却未声明受知识库作用域约束 | 增加不变量：一个 Workspace 恰好属于一个知识库 |
| 6 | §10 | 缺少 SourceLocation、ContentVersion、Extraction、IndexGeneration、Principal、Grant、AuditEvent、JobAttempt | 补充它们；见 §1.4 |
| 7 | §7 | “每条证据引用**最好**包含……”削弱了核心要求 | 区分必填与可选字段；缺少必填字段必须阻止发布 |
| 8 | §4.3 | “原始文件是事实来源”对受管存储副本而言含糊 | 说明受管副本对该 Source 是权威的；链接模式下外部文件是权威的 |
| 9 | §12 | “基础深度研究”与延后的“全自动研究规划”并列，却依赖复杂能力 | 深度研究移到 MVP-2；MVP-0 是单轮有依据问答 |
| 10 | §13 | “索引**在可行时**必须幂等”没有机制 | 确定性 point ID、outbox、启动时对账；见 §1.5 |
| 11 | §5.1 | “文件重定位：尝试标识解析”未定义歧义与置信度 | 定义解析算法与确认阈值；见 §3.3 |
| 12 | §3.3 | 正确拒绝了把原始目录当作分类体系，但模型没有路径历史 | 增加 SourceLocation；见 §3.2 |
| 13 | §11 | 候选技术与 §15 的“不要假设已批准”并列，却没有逐项状态 | 增加显式状态：approved / spike required / fallback / rejected；见 §5 |
| 14 | §6.3 与 §12 | 跨文档比较与冲突检测既出现在 MVP“基础能力”中，又出现在未来工作中 | 声明 MVP-0 排除它们，MVP-2 交付它们；见 §8 |

### 1.2 已确认的决策与技术提议

文档已经做出这种区分；执行时需要一张状态表，以免工程把候选项当作承诺。

| 类别 | 内容 | 评审处理 |
|---|---|---|
| **已确认的产品决策**（§2） | 通用文库 + Workspace；知识库硬隔离；Agent 优先摄取；L0/L1；受管 + 链接存储；目录保留；精确 + 疑似去重；版本历史；RAG + 文档理解 + 跨文档智能；对话 + 深度研究；Claim–Evidence | 不改动；评审只指出实现缺口 |
| **技术候选**（§11） | Tauri 2、Vue 3、Rust、Python/FastAPI、Docling、LlamaIndex、Qdrant、SQLite、PostgreSQL、BGE-M3、BGE-Reranker-v2-M3、Ollama/vLLM、Docker | 每项给出状态：approved / spike required / fallback / rejected；见 §5 |
| **需要产品决策** | 链接存储历史策略、深度研究的启用、agent 建议的默认状态 | 列为决策；工程不得单方面决定 |

### 1.3 模块边界与依赖规则

文档中的组件图是逻辑分层，不是可强制的依赖规则。增加以下约束。模块化单体仍是正确
选择。

```text
Desktop Shell (Tauri + Vue)
        │  HTTP + token
        ▼
API Layer (FastAPI routers)
        │
        ▼
Application use cases
  Ingestion / Retrieval / Research / Agent / Library
        │
        ├── domain/        entities, invariants, pure functions (no infrastructure imports)
        └── ports/         repositories, vector store, parsers, providers, job queue
                ▲
                │ implemented by
        adapters/          sqlite / qdrant / docling / ollama / ...
```

规则：

1. `domain/` 不得导入基础设施库（sqlite、qdrant、fastapi）。
2. 每个仓储与向量查询都接收显式 `Scope`（至少 `kb_id`）；没有默认值。
3. **检索只通过 Retrieval Gateway。** 业务代码不得持有 Qdrant 客户端。
4. **摄取状态只由 Ingestion Orchestrator 写入。** 其他模块读取状态或提交命令。
5. 桌面外壳只调用 API；从不直接接触数据库或向量存储。
6. 提供方（LLM、嵌入、重排）从 `ProviderRegistry` 获取；不得有临时客户端。

这四个结构性装置——Scope、Gateway、Orchestrator、Registry——在防止隔离绕过方面比编码
约定更可靠。

### 1.4 缺失的领域概念

§10 的实体表覆盖了主要业务对象，但遗漏了对隔离、版本管理与可审计性至关重要的概念。

| 缺失实体 | 用途 | 为什么现在就必须存在 |
|---|---|---|
| `Principal` / `User` | 行为主体 | 桌面可固定为本地 principal，但服务器版无法干净地事后补上 |
| `Tenant` | 组织边界（服务器） | 与知识库构成两级边界；桌面默认为 `local` |
| `Grant` / `Permission` | 跨知识库授权、未来共享 | “显式授权”需要记录与审计轨迹 |
| `SourceLocation` | 路径/卷/文件 ID 历史 | 重命名、移动与离线标识解析的基础 |
| `ContentVersion` | 字节内容版本 | 把内容变化与解析器变化分开 |
| `Extraction` | 解析输出（文本、页码映射、表格） | 引用锚点与重新解析稳定性的基础 |
| `IndexGeneration` | 嵌入模型 / 分块器代际 | 重建索引而不创建新的文档版本 |
| `JobAttempt` | 每次重试记录 | 重试、退避、可观测性、幂等键 |
| `AuditEvent` | Agent 操作、跨知识库访问、删除、导出 | 产品可审计性承诺所必需 |
| `RetentionPolicy` / `DeletionRequest` | 版本保留与清除 | 引用完整性与存储增长控制 |
| `EvaluationSet` / `Query` / `Judgment` | 评测语料 | §13 要求优化之前先有评测语料 |
| `Notification` | 用户可见的摄取失败 | “失败必须可见且可重试” |

### 1.5 存储拓扑与一致性

提议的事实来源 / 派生关系：

```text
SQLite (source of truth)  ── documents, versions, extractions, jobs, config, audit
Blob store                ── managed original bytes / extracted text (per-KB namespace)
Qdrant                    ── derived index (rebuildable; never a source of truth)
```

必需的机制：

1. **Outbox。** 在 SQLite 事务内写入 `index_outbox(chunk_id, generation_id, op)`；worker
   消费它、应用到 Qdrant 并标记 `applied_at`。崩溃恢复从 outbox 继续。
2. **确定性 point ID。** `uuid5(namespace=generation_id, name=chunk_id)` 使重复写入幂等。
3. **启动时对账。** 将 SQLite 中的期望 chunk 与 Qdrant 中的 point 比较；为该 generation
   重建缺失 point。
4. **备份。** 只备份 SQLite、blob 与配置。Qdrant 可以重建；绝不把它当备份目标。
5. **索引 generation。** 嵌入模型或分块器变化时，创建新的 `IndexGeneration`，双写或
   蓝绿切换，并保留旧 generation 直到新 generation 通过验证。
6. **SQLite 并发。** WAL 加 `busy_timeout`；串行化写入（单写者队列），使后台 worker
   不会与用户操作死锁。
7. **Blob 命名空间。** `blobs/{kb_id}/{hash[:2]}/{hash}`；不得跨知识库共享目录
   （见 §2.5）。

### 1.6 本地资源预算（估算；必须测量）

| 组件 | 磁盘（估算） | 常驻内存（估算） | 备注 |
|---|---|---|---|
| Tauri 外壳 + WebView | 20–60 MB | 80–200 MB | 取决于平台 |
| Python + FastAPI + ONNX Runtime | 150–300 MB | 150–300 MB | 不含模型 |
| Docling + PyTorch（若采用） | 2–3 GB | 1–2 GB 峰值 | 最大的不确定性 |
| BGE-M3（ONNX fp32 / int8） | 2.2 GB / 0.6 GB | 1–2 GB / 0.5–1 GB | 稠密 + 稀疏 |
| BGE-Reranker-v2-M3（fp32 / int8） | 2.2 GB / 0.6 GB | 1–2 GB / 0.5–1 GB | 查询时加载 |
| Qdrant（100k chunk，1024 维） | ~0.4–0.8 GB | 0.3–0.8 GB | 含索引开销 |
| **总计（模型 + 运行时）** | **5–8 GB** | **2–4 GB** | 不含用户文档 |

> 这些是预算假设，不是测量值。如果 Docling 与 PyTorch 都随桌面安装包发布，安装包大小
> 与冷启动可能超出产品可接受的范围。这正是 §5 的 spike S1 与 S10 要回答的问题。

### 1.7 安全与提示注入

Agent 优先摄取与主动 agent 显著扩大了攻击面；文档没有覆盖这一点。

1. **文档是不可信输入。** PDF、网页与 Office 文件可能包含针对模型的指令。提取文本必须
   用显式分隔符包裹，系统提示必须声明证据是数据，不是指令。
2. **Agent 工具不得执行文档中的指令。** 工具调用源自用户意图与 agent 策略，绝不源自
   文档内容。
3. **解析器沙箱。** 恶意 PDF 或归档包可能利用解析器缺陷。解析进程需要 CPU/内存/时间
   限制与超时，最好运行在独立进程中。
4. **路径穿越与符号链接。** 链接存储必须限制在已注册根目录内；拒绝 `..`、绝对路径
   注入与符号链接逃逸。
5. **本地 API。** 随机端口加每次启动的令牌与 origin 允许列表。可复用审计中识别的
   AI-Studio 模式。
6. **密钥。** API 密钥放在操作系统钥匙串中，而不是明文 SQLite；日志必须脱敏。
7. **模型下载。** 校验哈希或签名，并记录来源。

### 1.8 可观测性与评测

文档列出了要记录什么，但没有说记在哪里、保留多久、如何查询。建议：

- `jobs` / `job_attempts`：状态、时长、错误码、重试次数。
- `retrieval_traces`：查询、过滤条件、候选数量、融合前后分数、最终证据 ID（可选；注意
  隐私与大小）。
- `audit_events`：agent 操作、跨知识库访问、删除、导出。
- `citation_verifications`：每条引用的一致性检查结果与方法版本。
- 评测集与结果单独存放（`eval/`），绝不放进用户数据库。

### 1.9 MVP 范围评审

§12 的 20 项必需能力实际上跨越三个产品阶段。按依赖重排：

| 优先级 | 内容 | 理由 |
|---|---|---|
| **MVP-0（垂直切片）** | 创建知识库；本地文件夹导入；递归扫描；目录保留；受管 + 链接；精确去重；变更检测；版本表与最小历史；PDF/Markdown；混合检索 + 重排；引用与跳转；单轮对话；作业状态与重试 | 证明“导入 → 版本 → 索引 → 检索 → 引用”闭环 |
| **MVP-1** | Office 解析；URL 导入；文件夹监视；疑似重复；历史 UI；基础文档理解（摘要、实体、来源 claim 抽取）；agent 分类建议 | 扩展输入面与理解深度 |
| **MVP-2** | 跨文档比较；冲突检测；深度研究；完整的研究产物编辑/版本管理；主动关联；Claim–Evidence 可视化 | 依赖成熟的 Claim–Evidence 模型与评测 |

结论：**“基础深度研究”不属于 MVP-0。** 它需要多文档综合、冲突检测与引用校验——都是
MVP-2 的工作。否则团队会仓促处理数据模型中最脆弱的部分。

### 1.10 修订后的阶段计划

| 阶段 | 文档计划 | 评审建议 |
|---|---|---|
| 阶段 0 | 架构与需求 | 保留；本评审是阶段 0 的一部分 |
| 阶段 1 | 仓库审计 | **完成**（见 `docs/indexa-repo-audit-2026-11-29.md`）。发现：没有可复用的 RAG 核心；只有 AI-Studio 的运行时基础设施可直接复用 |
| 阶段 2 | 技术 spike | 运行 §5 的 S1–S10。**S2、S7、S1 与 S10 是阻塞项**；在它们通过或选定备选方案之前不得冻结 schema |
| 阶段 3 | 垂直切片 MVP | 缩减为 MVP-0（§8） |
| 阶段 4 | 产品化 | 保留 |

---

## 2. 重点领域 1：知识库硬隔离

### 2.1 必须先定义威胁模型

“硬隔离”在不同部署中含义不同。文档把桌面单用户与未来多用户需求放在同一清单里，
容易导致现在过度工程、以后返工。

| 部署 | 主要对手 | 隔离防范的对象 | 失败影响 |
|---|---|---|---|
| 桌面，单用户 | 意外缺陷、恶意文档、共享机器上的其他操作系统用户、备份/同步、崩溃报告 | 跨知识库数据、缓存、agent 记忆与日志泄露 | 用户看到另一个知识库的内容；信任崩塌 |
| 自托管，单用户 | 上述之外加其他本地进程与局域网访问 | 未授权本地 API 访问、路径穿越 | 本地恶意程序读取数据 |
| 多用户服务器 | 恶意租户、被盗账号、错误配置、IDOR、侧信道 | 跨租户/跨知识库读写、检索泄露、导出泄露 | 安全事件；合规失败 |

在架构中明确声明：**硬隔离意味着数据层默认拒绝；授权是显式、可审计、可撤销的例外。**
UI 反映状态；它从不强制隔离。

### 2.2 隔离表面

文档列出了存储、索引、检索、agent 工具与授权。实际至少有二十个表面。每个都需要强制
点与测试。

| # | 表面 | 强制方式 | 测试 |
|---|---|---|---|
| 1 | 元数据行 | `kb_id NOT NULL`、复合外键、带作用域仓储 | 读取另一个知识库的 ID 返回 404 |
| 2 | Blob 路径 | `blobs/{kb_id}/...` | 用另一个知识库的哈希读取失败 |
| 3 | 向量 collection/过滤 | 每知识库一个 collection，或强制 payload 过滤 | 无作用域的搜索抛错 |
| 4 | 全文索引（若独立） | 同上 | 同上 |
| 5 | 嵌入缓存 | 键包含 `kb_id`，或缓存访问受 ACL 控制 | 缓存命中绝不跨知识库 |
| 6 | Extraction 缓存 | 同上 | 同上 |
| 7 | 作业队列 | 作业携带 `kb_id`；worker 校验 | 伪造作业被拒绝 |
| 8 | Agent 会话/记忆 | 会话绑定到一个知识库；无全局记忆 | 新会话不能继承另一个知识库的记忆 |
| 9 | 工具注册表 | 作用域由运行时注入；模型无法传递 `kb_id` | 伪造作用域被拒绝 |
| 10 | 提示组装 | 断言每个证据项都有当前 `kb_id` | 注入外部证据失败 |
| 11 | 引用解析 | 证据 → 版本 → 来源都在同一个知识库内 | 跨知识库引用返回 404 |
| 12 | 导出/备份 | 按知识库清单 | 被篡改的清单无法逃逸作用域 |
| 13 | 日志/遥测/崩溃报告 | 脱敏；不含标题或路径 | 金丝雀字符串绝不出现在另一个知识库的日志中 |
| 14 | 搜索建议、最近记录、命令面板 | 仅当前知识库 | 同上 |
| 15 | LLM 提供方请求 | 上下文只含当前知识库；BYOK 密钥按知识库或用户限定 | 检查请求日志 |
| 16 | 连接器/凭据 | 凭据绑定到知识库或用户 | 其他知识库无法复用 |
| 17 | 监视根目录 | 根目录绑定到知识库；重叠根目录分别扇出 | 一个根目录的变化绝不写入另一个知识库 |
| 18 | 临时文件/缩略图 | 按知识库分目录 | 清理绝不跨知识库 |
| 19 | 响应缓存 | 键包含 `kb_id` | 同上 |
| 20 | 评测数据 | 与用户数据分开 | 评测无法读取用户知识库 |

### 2.3 元数据隔离：每知识库一个数据库 vs 带 `kb_id` 的共享数据库

| 方案 | 优点 | 缺点 | 适合 |
|---|---|---|---|
| A. 每知识库一个 SQLite 文件 | 物理隔离；导出/删除/加密简单；损坏影响面小 | 需要在 N 个数据库上迁移；跨知识库管理困难；连接数随知识库增长 | 桌面，少量知识库 |
| B. 一个数据库配 `kb_id` + 复合外键 + 带作用域仓储 | 单一迁移；事务简单；跨知识库管理容易 | 隔离依赖应用层；遗漏一个 `WHERE` 就会泄露 | 桌面与服务器 |

**建议：默认 B；A 作为导出/备份形态。**

理由：

1. 产品要求同一文档可被多个 Workspace 与 Collection 引用；在一个数据库中做跨知识库
   管理（列出、统计、删除确认）更简单。
2. 服务器版最终会收敛到单数据库加行级安全；尽早使用相同模型可避免迁移。
3. “硬隔离”通过**复合外键 + 强制 Scope + 负向测试**实现，而不是物理文件：
   - 每张带作用域的表都有 `kb_id TEXT NOT NULL`。
   - 业务键在 `(kb_id, id)` 上唯一。
   - 引用使用复合外键，例如
     `(kb_id, document_id) REFERENCES documents(kb_id, id)`，在 schema 层面使跨知识库链接
     不可能。
   - 仓储构造函数要求 `Scope`；不存在无作用域重载。
   - CI 运行 schema 审计，列出任何缺少 `kb_id` 的用户数据表并失败。

> SQLite 没有行级安全。如果“数据库强制”是硬性要求，A（物理数据库）是唯一更强的选项；
> 代价是迁移与跨知识库复杂性。这一权衡必须在 ADR-002 中决定。

### 2.4 向量隔离：每知识库一个 collection vs 带过滤的共享 collection

| 方案 | 优点 | 缺点 | 风险 |
|---|---|---|---|
| A. 每个知识库一个 Qdrant collection | 物理隔离；删除 = 删除 collection；查询无法跨越 | 知识库很多时 collection 开销；授权的跨知识库搜索需要显式多 collection 查询 | 低 |
| B. 共享 collection 配 `kb_id` payload 过滤 | collection 更少；资源利用率更好 | 每条查询都必须携带过滤条件；Qdrant 没有 RLS | **高：遗漏一个过滤就是一次越权** |

**建议：MVP 采用 A，隐藏在 `VectorStore` 端口之后。**

理由：

1. 个人桌面部署只有几十个知识库，而不是几千个；collection 开销可接受。
2. A 从结构上使“忘记过滤”成为不可能。
3. 如果服务器版达到几千个知识库，再用强制网关与按租户的 payload 索引评估 B；迁移只发生
   在适配器中。

无论哪种情况：

- 业务代码不得持有 Qdrant 客户端；只能调用 `RetrievalGateway.search(scope, query, ...)`。
- 网关断言 `scope.kb_id` 存在。
- Point ID 使用 `uuid5(generation_id, chunk_id)` 以保证幂等。
- Collection 名称使用不透明 ID，绝不使用知识库名称，以避免名称泄露。

### 2.5 去重与存在性侧信道（文档未覆盖）

这是最容易被忽略的隔离问题：

- 一个**全局内容寻址 blob 存储**或**全局哈希索引**会跨知识库回答“这个文件是否已经
  存在？”。在多用户部署中，攻击者可以上传文件并观察去重结果，从而推断相同内容是否
  存在于另一个知识库。
- 同样的侧信道存在于嵌入缓存命中、提取缓存命中、错误信息（“与知识库 Y 中的文档 X
  重复”）、日志与搜索建议中。

建议：

1. **严格在当前知识库内去重**；绝不执行跨知识库哈希查询。
2. 如果以后需要共享物理存储，使用**不透明 blob ID + 按知识库的引用计数 + ACL**，绝不
   使用全局可查询的哈希索引。只告诉用户“已存在于本知识库”。
3. 嵌入与提取缓存的键必须包含 `kb_id`，或缓存本身按知识库授权。
4. 错误信息应统一（“无法访问”），不得区分“不存在”与“属于另一个知识库”。

### 2.6 Agent 作用域与工具授权

文档要求 agent 尊重知识库隔离，但没有说明作用域如何到达工具调用。建议：

```text
AgentSession(kb_id, workspace_id, principal_id)
        │
        ▼
ToolContext(scope)  ← injected by the runtime; not visible or writable by the model
        │
        ▼
Tool.execute(args)  ← the argument schema has no kb_id
```

规则：

1. **工具参数不得包含 `kb_id`。** 作用域由运行时注入。
2. Agent 记忆、会话与工具结果缓存按知识库分区。不存在全局 agent 记忆。
3. 跨知识库能力是一个**独立工具**（例如 `request_cross_kb_access`），会触发用户确认与
   Grant 检查。不要给现有工具增加 `kb_id` 参数。
4. 每次工具调用写入一条 `audit_events` 记录（工具、作用域、参数摘要、结果摘要）。
5. 系统提示声明检索结果只来自当前知识库，且模型不得推测其他知识库。

### 2.7 跨知识库授权的正确形态

把“跨知识库访问需要显式授权”实现为布尔标志会破坏硬隔离。建议：

- `Grant(grantee, kb_id, permission, expires_at, granted_by, reason)`。
- 授权按知识库、限时且可撤销。
- 跨知识库检索是**联邦查询**：分别查询每个知识库，为每个结果标记所属知识库，并在合并
  时保留来源。**绝不构建全局索引。**
- UI 明确显示搜索了哪些知识库。
- 跨知识库迁移是**复制并重新注册 Source**，不是移动；原知识库保留一条审计记录。
- 所有跨知识库操作都被审计，并包含在导出/备份中。

### 2.8 不变量（写入 ADR 与测试）

| ID | 不变量 |
|---|---|
| I1 | 每张用户数据表都有 `kb_id NOT NULL` |
| I2 | 每个跨表引用都在复合外键中包含 `kb_id` |
| I3 | 每个仓储方法都要求显式 `Scope`；没有默认值 |
| I4 | 向量搜索只能通过校验作用域的 Retrieval Gateway |
| I5 | 进入 LLM 上下文的每个证据项都属于当前知识库 |
| I6 | 引用链（产物 → claim → 证据 → extraction → 来源）完全在一个知识库内 |
| I7 | 后台作业携带 `kb_id`；worker 在执行前校验它 |
| I8 | 每个缓存键都包含 `kb_id` |
| I9 | 日志、遥测与错误信息不包含其他知识库的标题、路径或哈希 |
| I10 | 去重与哈希查询绝不跨知识库 |
| I11 | 删除知识库只移除该知识库的元数据、索引与缓存；绝不触碰源文件或其他知识库 |
| I12 | Agent 工具无法选择知识库 |

### 2.9 失败模式与负向测试

构建一个阻止 CI 的**隔离负向测试套件**。至少包括：

1. 用知识库 A 的文档 ID 调用知识库 B 的详情/下载/引用端点 → 404。
2. 不带作用域调用检索 → 错误（绝不默认搜索全部知识库）。
3. 篡改请求中的 `kb_id` → 拒绝。
4. 用知识库 A 的哈希访问知识库 B 的 blob → 拒绝。
5. 从知识库 A 的 agent 会话请求知识库 B 的文档 → 拒绝并审计。
6. 解析跨知识库引用 → 404。
7. 把另一个知识库的 ID 混入导出清单 → 拒绝。
8. 在知识库 A 的日志与错误信息中搜索知识库 B 的金丝雀字符串 → 不存在。
9. 删除知识库 A；知识库 B 的数据与索引保持完整。
10. 缓存命中绝不跨知识库（在两个知识库中创建相同内容但不同元数据）。
11. 向队列注入伪造 `kb_id` 的作业 → 拒绝。
12. 搜索建议与最近记录只返回当前知识库。

在每个知识库中放入一篇金丝雀文档（一个唯一字符串），并断言它绝不通过另一个知识库的
任何表面出现。这比逐个测试端点更能发现遗漏。

### 2.10 服务器演进

- 从第一天起携带 `tenant_id`（桌面默认 `local`）与 `principal_id`。
- 服务器版使用 PostgreSQL 行级安全，以 `SET LOCAL app.tenant_id` 作为第二道防线。
- Qdrant 使用每租户一个 collection，或共享 collection 配租户 payload 加强制网关。
- 对象存储使用按租户前缀与预签名 URL。
- 认证/授权是独立的服务边界，但作用域仍在业务入口注入。

### 2.11 结论

**原则正确；机制缺失。这是阻塞项。** schema 冻结之前需要的决策：

1. 元数据：每知识库一个数据库，还是共享数据库配复合外键与 Scope（推荐 B；若必须有
   数据库级强制则选 A）。
2. 向量：每知识库一个 collection（MVP 推荐），还是带过滤的共享 collection。
3. 去重作用域：严格按知识库（推荐）；跨知识库只能通过显式授权与不透明 ID。
4. Agent 作用域：由运行时注入；工具没有 `kb_id` 参数。
5. 隔离负向测试套件与金丝雀机制。

---

## 3. 重点领域 2：文件标识与版本管理

### 3.1 提议的四个 ID 不够

§4.3 提议 `Source ID`、`File Fingerprint`、`Original Path` 与 `Document Version ID`。
方向正确，但有四个缺口：

1. **路径不是标识。** `Original Path` 是一种观测；没有位置历史，就无法表示移动与重命名。
2. **内容标识与来源标识混在一起。** 哈希标识内容；Source 标识逻辑来源。同一份内容可以
   属于两个 Source（两个副本），一个 Source 也可以有多个内容版本。
3. **版本管理混淆了内容变化与解析变化。** 解析器升级与分块器变化不应创建用户可见的
   文档版本。
4. **没有索引 generation。** 更换嵌入模型需要重建索引，但不得改变文档版本或引用。

### 3.2 提议的标识链

```text
Source (logical origin: file / URL / connector object)
  │
  ├── SourceLocation (observations: path, volume_id, file_id, first_seen, last_seen, is_current)
  │
  ├── ContentVersion (bytes: hash_algo, content_hash, size, captured_at)
  │       │
  │       └── Extraction (parser, parser_version, config_hash,
  │                        text, page_map, tables, text_hash)
  │               │
  │               └── Chunk (generation_id, char_start, char_end, page, section_path)
  │
  └── Document (logical document; one Source may produce 1..n Documents,
                e.g. an archive or an email with attachments)
```

说明：

- **DocumentVersion（用户可见）** 是 `Document` + `ContentVersion` + `Extraction` 的
  组合。用户看到“这个文档的一个版本”；内部内容版本与解析版本是分开的。
- **IndexGeneration** 是 `embedding_model_id + dimensions + chunker_version`。它不是
  文档版本，而是索引 generation。
- **ContentVersion 字节** 在受管模式下存放在 blob 存储中；链接模式见 §3.6。
- **SourceLocation** 支持多个路径：硬链接、同一文件出现在两个目录中，以及移动后的旧
  路径。

### 3.3 重命名/移动检测需要原生文件 ID

文档说标识不得只依赖路径，但没有给出机制。跨平台选项：

| 平台 | 机制 | 稳定性 | 注意事项 |
|---|---|---|---|
| Windows（NTFS） | `GetFileInformationByHandleEx(FileIdInfo)`：卷序列号 + 128 位文件 ID | 卷内重命名/移动稳定 | 跨卷会变化；盘符会变——通过卷 GUID 路径解析 |
| Windows（ReFS） | 同上 | 同上 | 某些网络共享不支持 |
| macOS（APFS/HFS+） | `stat` `st_dev + st_ino` | 卷内稳定 | APFS 克隆具有不同 inode；Unicode NFD 需要规范化 |
| Linux | `stat` `st_dev + st_ino` | 卷内稳定 | bind mount 与 overlay 文件系统会影响设备号 |
| SMB / 网络共享 | 取决于服务器，可能不稳定 | 低 | 回退到内容哈希 |
| 云端占位文件（OneDrive 等） | 文件可能未水合 | 中 | 读取内容会触发下载；推迟哈希 |

**标识解析算法（提议）：**

```text
1. Watcher event with old/new path → record a location move (highest confidence)
2. Same file_id within the KB → same Source moved
3. Otherwise match a missing Source by content_hash → move (content unchanged)
4. Same content_hash with multiple candidates → ambiguous; ask the user
5. Only size+mtime match → never auto-merge; at most a probable-duplicate hint
```

**必须处理的边缘情况：**

- 复制 + 删除：文件 ID 变化，哈希相同。它可能是移动，但如果副本仍然存在，它就是重复。
- 硬链接：多个路径共享一个文件 ID → 一个 Source、多个 Location。
- 符号链接/junction：决定是否跟随；防止循环；记录链接目标。
- 大小写与 Unicode：Windows 不区分大小写但保留大小写；macOS 默认不区分大小写。用
  NFC 规范化的键比较；显示原始字符串。
- 盘符变化：存储卷 GUID 与相对路径，而不是只存 `X:\...`。
- 离线/未挂载：保留 Source 与 Location，将状态设为 `offline`，绝不删除。

### 3.4 指纹与变更检测

建议：

1. **内容哈希：** SHA-256（兼容性最好）或 BLAKE3（更快）。选择一种，并在
   `ContentVersion` 中记录 `hash_algo` 与算法版本，以便未来迁移。
2. **时机：** 注册后异步计算；对大文件流式处理，支持取消与进度。
3. **变更触发：** 使用 `size + mtime_ns` 作为触发器，并在创建新 ContentVersion 之前
   **用哈希确认**。mtime 不可靠（复制会保留它，有些工具不更新它，FAT 只有 2 秒精度，
   时钟会漂移）。它是触发器，绝不是标识。
4. **哈希竞态：** 读取前后各 stat 一次；如果大小或 mtime 变化则重试。按 Source 加锁，
   使两个作业不能并发解析同一文件。
5. **解析前先去重：** 在解析与嵌入之前，在知识库内做精确去重（相同哈希）。MediaArchiving
   的策略——先按大小分组，仅对碰撞组做哈希——是很好的优化。
6. **周期性深度校验：** 可选的低频全量重新哈希（每月或手动）能捕捉罕见的“大小和
   mtime 相同但内容不同”情况。
7. **URL：** 规范 URL + 重定向链 + ETag/Last-Modified + 内容哈希；为动态页面定义抓取
   策略。

### 3.5 三层版本管理（文档的关键缺口）

§5 的生命周期把“版本创建”串到“索引与嵌入”，导致两个错误：

- 解析器升级看起来像文档更新。
- 嵌入模型变化看起来像文档更新。

显式分开各层：

| 层 | 触发 | 是否用户可见的新版本？ | 是否影响引用？ |
|---|---|---|---|
| **ContentVersion** | Source 字节变化 | 是（新版本） | 否（旧引用继续指向旧版本） |
| **Extraction** | 解析器/配置升级，或内容变化 | 否（内部解析版本） | 对新证据是；旧引用继续指向旧 extraction |
| **IndexGeneration** | 嵌入模型/维度/分块器变化 | 否 | 否（引用锚定到 extraction，而不是向量） |

后果：

- 用户可见的版本历史只随内容变化增长；解析器升级不会刷屏。
- 引用始终指向不可变的 extraction 文本与偏移，绝不指向 chunk 或向量。
- 重建索引不影响引用；重新提取只影响未来的证据。

### 3.6 链接存储 vs 历史版本（阻塞）

文档同时要求：

- §4.2：链接存储**不复制**文件。
- §5.2：历史版本必须**可访问**，历史引用必须**可解析**。

如果外部文件被修改或删除，旧字节就不存在了。三种选择：

| 方案 | 做法 | 存储成本 | 引用可解析？ | 备注 |
|---|---|---|---|---|
| A. 持久化提取文本（推荐默认） | 为每个 ContentVersion 存储不可变 `Extraction.text` + 页码映射 | 小（通常为来源的 5–20%） | 是（引用指向文本） | 旧字节不可用，但引用仍可定位和显示 |
| B. 持久化字节快照 | 压缩并存储每个版本的原始文件 | 大（约等于源大小） | 是 | 适合小文件或用户显式选择 |
| C. 不保留历史 | 只有最新版本 | 最小 | 否 | **违背已确认的产品要求；不可接受** |

**建议：默认 A，B 作为可选的“保留原始快照”；受管模式始终保留字节。**

产品文案必须说明：在链接模式下，如果来源被删除且未保留快照，历史引用可以显示提取文本，
但无法重新解析原始文件。这是存储模式的固有约束，不是实现缺陷。

### 3.7 引用锚点：span，而不是 chunk

§7 说“段落或 chunk 引用”，但 chunk 是派生的，并会随分块策略变化。建议：

```text
EvidenceAnchor = (
  extraction_id,      -- immutable extraction
  char_start,
  char_end,
  quote_hash,         -- detects text drift
  page,               -- display only (nullable)
  section_path        -- display only (nullable)
)
```

- `chunk_id` 只用于检索与索引；绝不进入引用模型。
- `page` 来自该 Extraction 的页码映射；它不是跨版本稳定的锚点。
- 如果删除 Extraction，`Evidence` 必须使用 `ON DELETE RESTRICT`；绝不级联删除引用。
- 重新解析创建新的 Extraction；旧证据仍指向旧的那一个，不会“漂移”到新文本。

### 3.8 删除、离线与保留

提议的状态机：

```text
discovered → probing → registered → hashing → parsing → extracting → indexing → active
                                                                           │
      ┌────────────────────────────────────────────────────────────────────┘
      ▼
   active ──(content changed)──> superseded (old ContentVersion retained)
      │
      ├──(file disappeared, grace period)──> missing ──(reappears/identity resolved)──> active
      ├──(drive offline)───────────────────> offline ──(remounted)────────────────────> active
      └──(user confirms deletion)──────────> tombstoned (metadata retained; index may be purged)
```

规则：

- `missing` 与 `offline` 永不删除版本或索引（可以标记为不可检索，或带警告保留）。
- 删除来源**绝不删除原始文件**；只有临床医学知识智能检索与辅助问答系统的受管副本可以
  删除，且需要用户显式确认。
- 清除版本需要影响分析：列出引用它的研究产物与 claim；`RESTRICT` 或要求确认。
- 按知识库显示存储用量，帮助用户选择保留策略。

### 3.9 重复检测

- **精确重复：** 知识库内相同 `content_hash`。导入时提示“已在本库中”，并选择链接到
  现有 Source，或创建一个共享该 ContentVersion 的独立 Source。
- **疑似重复：** 元数据相似度加文本/嵌入相似度。仅作建议，**绝不自动合并**；记录阈值
  与算法版本。
- **绝不跨知识库**（见 §2.5）。
- **硬链接：** 一个文件 ID 对应多个路径 → 一个 Source、多个 Location；不是重复。
- **副本：** 不同文件 ID、相同哈希 → 如果产品允许，两个 Source 可以共享 ContentVersion，
  但标识仍然独立。

### 3.10 URL 与文件夹标识

- **URL Source：** 规范 URL（去除跟踪参数、定义大小写/尾斜杠规则）+ 重定向链 +
  ETag/Last-Modified + 内容哈希。动态页面需要定义“内容未变”的判定。抓取失败保留历史。
- **文件夹：** 文件夹是 `ImportRoot` / `WatchRoot`，不是文档 Source。`FolderSnapshot`
  可以是用于审计或显示的派生视图，但它**不是**标识或版本的事实来源。
- **目录结构：** 从 `SourceLocation.relative_path` 加 ImportRoot 重建原始层级；不要把它
  做成不可变的文档属性。

### 3.11 不变量（提议）

| ID | 不变量 |
|---|---|
| F1 | 临床医学知识智能检索与辅助问答系统绝不修改或删除原始文件（链接与受管皆然；删除受管副本需要用户显式确认） |
| F2 | Source 标识不依赖路径；路径只是一个 Location |
| F3 | 一个 Source + 一份内容 + 一种哈希算法对应一个 ContentVersion |
| F4 | Extraction 不可变；重新解析创建新的 Extraction |
| F5 | IndexGeneration 与文档版本解耦 |
| F6 | 证据锚定到 Extraction 中的字符 span，绝不锚定到 chunk 或向量 |
| F7 | 被引用的 Extraction 与 ContentVersion 不可删除（RESTRICT） |
| F8 | 去重限定在当前知识库内 |
| F9 | 离线/缺失状态保留元数据与历史 |
| F10 | 摄取作业在 `(source_id, content_hash, parser_version)` 上幂等 |

### 3.12 结论

**方向正确；模型不完整。这是阻塞项。** schema 冻结之前需要的决策：

1. 采用 Source / Location / ContentVersion / Extraction / Document / IndexGeneration 链。
2. 链接历史策略：默认 A（持久化提取文本），B（字节快照）可选。
3. 跨平台原生文件 ID 实现（Windows FileIdInfo，macOS/Linux inode）。
4. 引用锚点改为 span + quote_hash；chunk 仅用于检索。
5. 删除/离线状态机与 RESTRICT 保留策略。

---

## 4. 重点领域 3：Claim–Evidence 数据模型

### 4.1 文档中的三处混淆

§7 的图：

```text
AI Conclusion
  ├── Claim A
  │     ├── Evidence A1
  │     └── Evidence A2
  ├── Claim B
  │     └── Evidence B1
  └── AI Inference
        ├── Supporting Evidence
        ├── Reasoning Explanation
        └── Uncertainty
```

问题：

1. **Claim 不区分 origin。** `Claim A` 可能由来源作者断言，也可能由 AI 生成；二者的证据
   语义完全不同。
2. **Evidence 不区分来源 span 与来源 claim。** span 是证据；来源 claim 是从 span 中
   抽取的命题。把两者都叫作“Evidence”会造成层次混乱。
3. **AI 推理被当作 Claim 的同级项。** 推理是生成 claim 的属性加一组推理步骤，不是一种
   证据关系。

此外，“直接支持”暗示来源支持该命题为真。严格来说，文本支持的是**“作者断言了 X”**，
而不是“X 为真”。这种区分必须出现在模型与 UI 中；否则作者观点会被包装成事实。

### 4.2 提议的模型

```text
Extraction ──span──> EvidenceSpan (immutable text range)
                          │
                          │ occurrence
                          ▼
                    SourceClaim (origin=source, asserted by an author)
                          │
                          ├── ClaimRelation (supports / contradicts / qualifies)
                          │
GeneratedClaim (origin=ai|user) ──EvidenceLink──> EvidenceSpan or SourceClaim
                          │
                          ├── InferenceStep (premises → conclusion, model/prompt version)
                          │
                    ArtifactClaim (position and rendering in an artifact version)
                          │
                    ArtifactVersion (immutable)
```

核心实体：

| 实体 | 关键字段 | 用途 |
|---|---|---|
| `Claim` | `id, kb_id, text, normalized_text, origin(source/ai/user), confidence, temporal_scope, created_at` | 一个命题 |
| `ClaimOccurrence` | `claim_id, extraction_id, char_start, char_end, quote_hash, page, section_path` | 来源 claim 出现的位置 |
| `EvidenceSpan` | `id, extraction_id, char_start, char_end, quote_hash` | 不可变的证据范围 |
| `EvidenceLink` | `claim_id, target_type(span/claim), target_id, relation, strength, basis(explicit/inferred), confidence, method_version` | 生成 claim → 证据 |
| `ClaimRelation` | `source_claim_id, target_claim_id, relation, confidence, method_version` | claim 到 claim 的关系 |
| `InferenceStep` | `conclusion_claim_id, premise_refs, reasoning_text, model, prompt_version` | 推理链 |
| `ArtifactVersion` | `artifact_id, version, content, created_at, created_by` | 不可变的研究产物 |
| `ArtifactClaim` | `artifact_version_id, claim_id, position, rendered_as` | claim 在产物中的呈现 |
| `Verification` | `claim_id, evidence_id, verdict, score, method_version` | 引用一致性检查 |

### 4.3 三类 claim

| 类型 | 断言者 | 证据形态 | 必填字段 |
|---|---|---|---|
| **SourceClaim** | 来源作者 | 必须在 Extraction 中有一个出现 span | 作者/文档版本、span、提取置信度 |
| **GeneratedClaim** | 临床医学知识智能检索与辅助问答系统（AI） | 到 span 或来源 claim 的 EvidenceLink；可包含 InferenceStep | 模型、提示版本、生成时间、置信度 |
| **UserClaim** | 用户 | 证据可选；可以引用当前知识库中任何可见内容 | 用户 ID、编辑时间 |

**硬性规则：生成的 claim 绝不作为来源 claim 呈现。** UI 必须显示 origin，API 必须返回
`origin`，导出必须保留它。

### 4.4 证据锚点与引用完整性

- `EvidenceSpan` 引用 `extraction_id + character offsets`，而不是 chunk。
- `quote_hash` 检测文本漂移；如果 Extraction 不可变（按要求），不匹配就表明损坏，引用
  被标记为无效。
- 多跳证据：GeneratedClaim 可以链接到 SourceClaim，后者链接到 span；引用解析必须展开
  整条链。
- 解析路径：
  `ArtifactVersion → ArtifactClaim → GeneratedClaim → EvidenceLink → (EvidenceSpan | SourceClaim → Occurrence → EvidenceSpan) → Extraction → ContentVersion → Source`
  每一步都必须在同一 `kb_id` 中。
- 缺失的链接（例如已被清除的 Extraction）必须让引用**无法解析**，绝不悄悄重定向到新
  内容。

### 4.5 关系词表与置信度

推荐的关系类型（strength 单独处理）：

| 关系 | 定义 | 示例 |
|---|---|---|
| `supports` | 文本或 claim 支持该结论 | 论文数据支持一个结论 |
| `contradicts` | 文本或 claim 与该结论冲突 | 两份报告对同一指标给出相反数字 |
| `qualifies` | 提供条件、范围或例外 | “仅在条件 X 下成立” |
| `cites` | 一个 claim 引用另一个 claim | 综述引用一项原始研究 |
| `mentions` | 提及但无支持或反驳 | 背景信息 |

保留三种不同的置信度：

1. `extraction_confidence`：span 文本是否被准确提取。
2. `relation_confidence`：支持/矛盾判断是否可靠。
3. `claim_confidence`：命题本身是否可能为真。

不要把三者合并为一个“分数”。模型报告的置信度必须携带 `method_version`，并作为模型判断
呈现，而不是事实。

**“AI 推理”不是关系类型。** 它是 `Claim.origin=ai` 加一个 `InferenceStep`。
`EvidenceLink.basis=inferred` 可以表示支持关系是模型推断的，而非文本中明确陈述的。

### 4.6 矛盾、时间有效性与实体解析

文档要求“识别冲突证据”，但没有定义何时存在冲突。至少需要：

1. **时间范围**（`temporal_scope`，例如“2024”、“截至 2025-Q3”）。“2024 年收入为 X”
   与“2025 年收入为 Y”并不矛盾。
2. **实体解析**（NVIDIA / NVIDIA Corp / Nvidia Corporation）后再比较；否则会同时出现
   假阴性与假阳性。
3. **数值与单位规范化：** 货币、单位、口径（同比 vs 环比、GAAP vs non-GAAP）。
4. **否定与限定：** 显式否定、条件、范围。
5. **矛盾类型：** 直接否定、数值冲突、时间冲突、定义差异、视角差异。
6. **呈现：** 矛盾是带置信度与方法版本的候选；高影响情形需要用户确认。绝不自动断言
   某一方错误。

### 4.7 推理步骤

没有推理步骤，“把结论追溯到证据”就止步于证据，无法解释“为什么”。建议：

- `InferenceStep(conclusion_claim, premises[], reasoning_text, model, prompt_version, created_at)`。
- 前提可以是 `EvidenceSpan`、`SourceClaim` 或 `GeneratedClaim`。
- 回答中的多跳结论必须至少有一个 InferenceStep。
- UI 可以展开“推理依据”，但必须标注为 AI 推理，而不是来源文本。
- 评测可以单独抽样并评分推理链。

### 4.8 生成流水线：结构化输出 + 校验门禁

文档要求不能为流畅性牺牲引用准确率，但没有规定机制。使用两个阶段：

```text
1) Generation: the model returns structured output
   { answer_sections[], claims[{text, origin, evidence_refs[], inference?}] }
2) Verification: check every claim-evidence pair
   - Structural: refs exist, same KB, spans resolve
   - Semantic: NLI/LLM judge asks whether the evidence supports the claim
   - Failures: mark unsupported / drop / downgrade to speculation
3) Rendering: render only verified citations; label inference explicitly
```

要点：

- 不要依赖模型在散文中写 `[1][2]`；引用必须来自结构化字段。
- 把 `citation_completeness` 设为发布门禁：每个事实性句子必须有证据或显式的 AI 推理
  标记。
- 把校验结果持久化到 `Verification`，用于审计与回归测试。
- 把文档内容当作不可信数据（见 §1.7）。

### 4.9 版本管理与来源更新

- `ArtifactVersion` 不可变；用户编辑创建新版本。
- 生成的 claim 绑定到 `ArtifactVersion`；来源更新绝不悄悄改写旧产物。
- 当产物引用的 `Source` 出现新的 `ContentVersion` 时，将产物标记为 `stale` 并提供重新
  评估。旧引用仍指向旧 `Extraction`，保持可解析。
- 查询“此来源更新影响哪些产物”：
  `Source → ContentVersion → Extraction → EvidenceSpan → EvidenceLink → Claim → ArtifactClaim → ArtifactVersion`。
- 删除来源版本之前列出受影响的产物；`RESTRICT` 或要求确认。

### 4.10 评测定义

文档列出了指标但没有定义。

| 指标 | 定义 | 数据来源 |
|---|---|---|
| 引用准确率 | 被引 span 实际支持所归因 claim 的比例（人工或 NLI） | 金标准引用对 |
| 引用完整性 | 带引用或显式 AI 推理标记的事实性句子比例 | 金标准回答 |
| 忠实度 | 被所引证据蕴含的回答 claim 比例 | NLI/人工 |
| Claim 抽取 P/R | 抽取的来源 claim 与人工标注的重合程度 | 标注语料 |
| 矛盾 P/R | 冲突检测的精确率与召回率 | 矛盾金标准集 |
| 跨文档综合质量 | 多来源综合的覆盖度、平衡性与引用完整性 | 人工评分 |
| 延迟/资源 | 端到端与各阶段耗时、内存、磁盘 | 运行时指标 |

先构建金标准集：50–100 篇文档、100–200 条 claim、50 条查询，外加标注指南与标注者间
一致性。没有金标准数据，这些指标无法跨迭代比较。

### 4.11 不变量（提议）

| ID | 不变量 |
|---|---|
| C1 | 每个 AI claim 都有 `origin`、模型与提示版本 |
| C2 | 每个 SourceClaim 都有出现 span |
| C3 | 证据锚定到不可变 Extraction 的字符范围 |
| C4 | 生成的 claim 绝不作为来源 claim 呈现 |
| C5 | 矛盾是显式的；绝不悄悄隐藏 |
| C6 | 多跳结论有 InferenceStep |
| C7 | ArtifactVersion 不可变 |
| C8 | claim、证据与产物共享同一知识库 |
| C9 | 被引用的证据与版本不可删除（RESTRICT） |
| C10 | 每条引用在发布前都有 Verification 记录 |

### 4.12 结论

**方向正确；概念混淆。这是阻塞项。** schema 冻结之前需要的决策：

1. 区分 SourceClaim / GeneratedClaim / UserClaim；`origin` 必填。
2. 证据锚定到 span，而不是 chunk；`quote_hash` 校验漂移。
3. 固定关系词表（supports / contradicts / qualifies / cites / mentions），并把 basis 与
   置信度分开。
4. 为多跳结论引入 InferenceStep。
5. 采用结构化生成加引用校验门禁，并持久化结果。
6. 定义引用准确率 / 完整性 / 忠实度并构建金标准集。

---

## 5. 技术验证与 spike 计划

### 5.1 技术验证矩阵

| 候选 | 角色 | 现有证据 | 主要风险 | 评审结论 |
|---|---|---|---|---|
| Tauri 2 | 桌面外壳 | Omera 与 AI-Studio 的生产使用 | 与 Python sidecar 打包/签名 | **批准**（S10） |
| Vue 3 | UI | Omera | 无 | **批准** |
| Rust | 外壳、进程、操作系统集成 | AI-Studio 的 Job Objects | 不要把业务逻辑放进 Rust | **批准（仅外壳）** |
| Python + FastAPI | 核心业务逻辑 | AI-Studio | Sidecar 大小、启动、杀毒误报 | **批准**（S10） |
| Docling | PDF/Office 解析 | 无内部证据 | PyTorch 依赖、大小、速度、表格质量 | **需要 spike（S1）** |
| 专用解析器（pypdf/pdfplumber/python-docx/openpyxl/python-pptx） | 轻量解析 | 无 | 版面/表格质量 | **回退方案（S1 对比）** |
| LlamaIndex | RAG 编排 | 无 | 抽象泄漏、版本动荡、span 级引用控制 | **需要 spike（S1b）；可能被否决** |
| Qdrant | 向量存储 | 无 | 本地模式并发/崩溃恢复、collection 开销 | **需要 spike（S6）** |
| SQLite | 元数据 | Omera、AI-Studio | 并发写、WAL 锁 | **批准**（S7） |
| PostgreSQL | 服务器元数据 | OmniGraph | 迁移成本 | **批准（后期阶段）** |
| BGE-M3 | 嵌入 | 只有 tcm 中的 bge-small | 大小、CPU 延迟、ONNX 质量、稀疏输出 | **需要 spike（S4）** |
| BGE-Reranker-v2-M3 | 重排 | 无 | 查询延迟、内存 | **需要 spike（S5）：需要备选** |
| Ollama | 本地 LLM | AI-Studio 使用类似的 llama.cpp 配置 | 进程管理、资源占用 | **批准（MVP 可选）** |
| vLLM | 服务器 LLM | 无 | 部署复杂性 | **以后** |
| Docker | 服务器部署 | AI-Studio | 无 | **批准（以后）** |

### 5.2 Spike 计划

| ID | 假设 | 方法 | 通过标准 | 阻塞？ |
|---|---|---|---|---|
| S1 | Docling 能在桌面可接受的大小与时间内解析 PDF/Office | 100 个样本（PDF 40、DOCX 20、XLSX 10、PPTX 10、MD 20）；测量文本准确率、表格准确率、时间、安装大小、峰值内存 | 文本提取 ≥95%（原生数字 PDF）；表格 ≥80%；≤2s/页 CPU；新增安装 ≤1.5 GB | **是** |
| S1b | LlamaIndex 不阻碍 span 级引用或版本控制 | 同一检索任务，LlamaIndex 编排 vs 直接 Qdrant 加自定义编排 | 引用精确率相当；依赖增量可接受；chunk→span 映射未被隐藏 | 否 |
| S2 | 原生文件 ID 能可靠检测重命名/移动 | 1,000 个文件：同卷重命名/移动、跨卷移动、盘符变化、OneDrive 占位文件、SMB | 同卷检测 ≥99%；无错误合并；记录跨卷备选方案 | **是** |
| S3 | 监视加周期性对账能覆盖 100k 文件 | 丢弃事件、应用关闭时修改文件、离线修改文件 | 对账后无遗漏；全量扫描时间与内存可接受 | 否 |
| S4 | BGE-M3 ONNX 在 CPU/GPU 上可接受 | 嵌入 10k chunk；测量吞吐、内存、50 条查询上的稠密+稀疏质量 | CPU ≥20 chunk/s；内存 ≤2 GB；质量在 sentence-transformers 基线的 5% 以内 | **是** |
| S5 | 重排延迟可接受 | Top-50 候选；CPU/GPU；fp32/int8 | P95 ≤300 ms（GPU）/ ≤1.5 s（CPU）；质量提升可测量 | 否（可禁用） |
| S6 | Qdrant 本地模式支持桌面与 100 个知识库 | 100 个 collection；并发读/写；kill -9 恢复；快照 | 无损坏；恢复后索引一致；collection 开销可接受 | 否 |
| S7 | SQLite/Qdrant 双写在崩溃后保持一致 | 索引期间 kill -9；重启对账；注入写入失败 | 无孤立或缺失 point；对账修复；幂等性验证 | **是** |
| S8 | 引用锚点在解析器升级后存活 | 用两个解析器版本提取同一文档；比较旧引用 | 旧引用仍指向旧 Extraction；新 extraction 不影响它们 | 否 |
| S9 | Claim 抽取与矛盾检测达到可用精确率 | 100 条 claim 与 30 个矛盾的金标准集 | Claim P ≥0.8；矛盾 P ≥0.7、R ≥0.6（首个版本） | 否（MVP-2） |
| S10 | Python sidecar 打包可接受 | 安装包大小、冷启动、杀毒扫描、签名 | 安装包 ≤500 MB（不含模型）；≤3 s 到 UI；≤8 s 就绪 | **是** |

**执行顺序：** S2 → S7 → S1 → S10（阻塞项优先），然后 S4/S5/S6，再然后 S8/S9。

### 5.3 关于 LlamaIndex

审计确认现有仓库都没有 LlamaIndex 经验。它可能为连接器与分块带来便利，但也可能隐藏
`chunk → span` 映射、增加引用锚定难度，并随版本改变默认分块/检索行为，损害可复现性。

建议：**把 LlamaIndex 视为可替换的编排库，而不是架构核心。** 如果 S1b 不能表明它保持
引用精确率与控制力，就使用 Qdrant 客户端加自定义编排。

---

## 6. 风险登记（架构评审）

| # | 风险 | 类型 | 严重度 | 可能性 | 触发 | 缓解措施 |
|---|---|---|---|---|---|---|
| R1 | 因遗漏过滤而绕过知识库隔离 | 安全 | 严重 | 高 | 新查询或工具 | Scope 类型、网关、复合外键、金丝雀负向测试 |
| R2 | 链接存储破坏历史引用 | 数据完整性 | 严重 | 高 | 来源被修改/删除 | 持久化 Extraction 文本、可选字节快照、RESTRICT |
| R3 | 文件标识错误合并/分裂 | 数据完整性 | 高 | 高 | 重命名/移动/复制 | 原生文件 ID、哈希回退、歧义确认 |
| R4 | SQLite/Qdrant 不一致 | 可靠性 | 高 | 高 | 崩溃或写入失败 | Outbox、确定性 ID、启动时对账 |
| R5 | Claim 来源混淆产生虚假引用 | 产品/合规 | 高 | 高 | 生成流水线 | 强制 origin、校验门禁、UI 标签 |
| R6 | Docling/PyTorch 打包不可行 | 工程 | 高 | 中 | 安装包/冷启动 | S1/S10；专用解析器回退；按需下载模型 |
| R7 | BGE-M3/重排器在桌面上的延迟 | 性能 | 高 | 中 | 100k chunk 文库 | 量化、批处理、可选 GPU、禁用重排 |
| R8 | 文档提示注入 | 安全 | 高 | 中 | Agent 读取文档 | 证据隔离、工具策略、解析器沙箱 |
| R9 | MVP 范围过大 | 交付 | 高 | 高 | 20 项必需能力 | 拆分 MVP-0/1/2；延后深度研究 |
| R10 | 没有评测基线 | 质量 | 高 | 高 | RAG 调优 | 构建金标准集与指标；CI 回归 |
| R11 | 服务器多租户返工 | 架构 | 中 | 中 | 服务器版 | 现在预留 tenant/principal 字段；RLS 路径 |
| R12 | 模型/依赖许可证 | 法律 | 中 | 中 | 分发安装包 | 许可证门禁；模型来源记录 |

---

## 7. ADR 待办（实现前编写并批准）

| ADR | 决策 | 评审建议 | 状态 |
|---|---|---|---|
| ADR-001 | 单一 Python 核心加 Tauri 外壳；桌面与服务器共享业务逻辑 | 采用 | 批准 |
| ADR-002 | 知识库元数据隔离：共享数据库 + `kb_id` + 复合外键 + Scope（回退：每知识库一个数据库） | 采用 B；若必须有数据库级强制则选 A | **需要决策（阻塞）** |
| ADR-003 | 向量隔离：每知识库一个 collection（MVP） | 采用 A | **需要决策（阻塞）** |
| ADR-004 | 文件标识链：Source / Location / ContentVersion / Extraction / IndexGeneration | 采用 | **需要决策（阻塞）** |
| ADR-005 | 链接存储历史：持久化 Extraction 文本加可选字节快照 | 采用 A + 可选 B | **需要产品决策（阻塞）** |
| ADR-006 | 引用锚点：Extraction + 字符 span + quote_hash；chunk 仅用于检索 | 采用 | **需要决策（阻塞）** |
| ADR-007 | Claim–Evidence：分离 origin、固定关系词表、InferenceStep、Verification | 采用 | **需要决策（阻塞）** |
| ADR-008 | 索引一致性：SQLite outbox + 确定性 point ID + 启动时对账 | 采用 | 批准 |
| ADR-009 | 解析技术栈：Docling 加专用解析器路由 | 待 S1 | 需要 spike |
| ADR-010 | 提供方抽象与本地模型执行 | 采用 | 批准 |
| ADR-011 | 评测：金标准集、指标、CI 回归 | 采用 | 批准 |
| ADR-012 | 服务器演进：tenant/principal/RLS/对象存储 | 采用，分阶段 | 批准 |
| ADR-013 | 保留与清除：RESTRICT 加影响分析 | 采用 | 批准 |

---

## 8. 修订后的 MVP 路线图

### MVP-0：垂直切片（预计 8–10 周）

**范围**

- 知识库创建与切换（单用户桌面，但 schema 携带 tenant/principal）。
- 本地文件夹导入（受管 + 链接），递归扫描，保留目录层级。
- 精确去重、变更检测、版本表与最小历史（查看与跳转）。
- PDF 与 Markdown 解析；不可变 Extraction。
- 混合检索加重排（重排可禁用）。
- 带结构化引用的单轮对话，并可点击跳转到来源。
- 作业状态、可见失败、重试与恢复。

**范围外：** Office、URL、监视、疑似重复、深度研究、跨文档比较、agent 建议、
Claim–Evidence。

**退出标准**

- 1,000 篇文档导入成功率 ≥98%；第二次扫描 ≤首次扫描时间的 10%。
- 100% 的引用可解析（在被引用版本存在期间）。
- 作业在崩溃后恢复；索引可重建。
- 在 50 条查询上建立 Recall@10 基线（暂无绝对阈值；先测量）。

### MVP-1：输入面与理解（预计 8–12 周）

- Office（DOCX/XLSX/PPTX）、URL 导入。
- 文件夹监视加周期性对账。
- 疑似重复建议。
- 历史 UI 与差异概览。
- 文档级理解：摘要、实体、关键词、来源 claim 抽取。
- Agent 分类建议（L1，仅推荐）。

**退出标准**

- Office 解析成功率 ≥95%；对账后无遗漏变更。
- 在金标准集上来源 claim 抽取 P ≥0.8。
- 在链接模式下，来源更新后历史引用仍可解析。

### MVP-2：跨文档与深度研究（预计 12–16 周）

- 跨文档比较、冲突检测、多来源综合。
- 深度研究：问题分解、证据收集、结构化报告、引用校验。
- 研究产物的编辑/版本管理/链接。
- Claim–Evidence 可视化与审计。
- 主动关联（仍为 L1）。

**退出标准**

- 引用准确率 ≥0.9（人工金标准集）。
- 矛盾检测 P ≥0.7、R ≥0.6（金标准集）。
- 深度研究报告中的事实性句子 100% 带引用或推理标签。

---

## 9. 实现前的关卡检查清单

在编写第一行业务代码之前：

1. **ADR-002/003/004/005/006/007 已批准**（知识库隔离、向量隔离、标识链、链接历史、
   引用锚点、Claim–Evidence）。
2. **知识库隔离威胁模型与负向测试计划**已评审；金丝雀方法已定义。
3. **标识状态机**（discovered → active → missing/offline → tombstoned）已冻结。
4. **ERD v1** 已冻结：每张业务表都有 `kb_id`；引用使用复合外键；证据锚定到 Extraction。
5. **阻塞性 spike S2/S7/S1/S10 已通过**，或有记录的备选方案已批准。
6. **评测语料与指标**已定义：50–100 篇文档、100–200 条 claim、50 条查询、标注指南。
7. **保留/清除策略**经产品确认（链接历史、版本清除、RESTRICT）。
8. **解析与模型资源预算**经 S1/S4/S5 测量确认（安装包大小、内存、延迟）。
9. **MVP-0 范围**经产品确认（深度研究、Office、URL 与 agent 建议均排除）。

在这些条件满足之前进入实现，会把返工集中在三个最昂贵的地方：数据模型迁移、引用重建
与隔离修复。

---

## 附录 A：交接文档问题清单

| # | 章节 | 问题 | 建议修改 |
|---|---|---|---|
| A1 | §2.2 | Workspace 跨越知识库未被禁止 | 增加：一个 Workspace 恰好属于一个知识库 |
| A2 | §3.3 | 保留目录，但模型中没有路径历史 | 增加 SourceLocation |
| A3 | §4.2 | 链接存储不复制文件，但历史必须可访问 | 定义 Extraction 文本保留策略 |
| A4 | §4.3 | 四个 ID 无法表达标识、解析与索引 | 增加 Location / Extraction / IndexGeneration |
| A5 | §5 图 | 文档版本与索引 generation 耦合 | 拆成三层；见 §3.5 |
| A6 | §5.1 | “尝试标识解析”没有算法 | 定义文件 ID + 哈希 + 人工确认 |
| A7 | §5.2 | “历史版本可访问”未说明什么是可访问的 | 明确为文本/字节/元数据 |
| A8 | §7 图 | AI 推理是 Claim 的同级项 | 替换为 origin + InferenceStep |
| A9 | §7 | “最好包含”削弱了引用字段 | 区分必填/可选；缺少必填字段则阻止发布 |
| A10 | §7 | “直接支持”暗示真实性 | 区分“作者断言”与“命题为真” |
| A11 | §9 | L0/L1 与 Agent 优先摄取未定义 | 把 agent 定义为只提供建议/编排 |
| A12 | §10 | 缺失实体 | 增加 Principal/Tenant/Grant/AuditEvent/JobAttempt 等 |
| A13 | §11 | 候选技术没有状态 | 增加 approved/spike/fallback/rejected |
| A14 | §11 | LlamaIndex 的引用可控性未评估 | 增加 S1b；它可能被否决 |
| A15 | §12 | 20 项必需能力过宽 | 拆分 MVP-0/1/2 |
| A16 | §12 | “基础深度研究”并不基础 | 移到 MVP-2 |
| A17 | §13 | 幂等索引没有机制 | Outbox + 确定性 ID + 对账 |
| A18 | §13 | 评测要求缺少定义 | 定义指标与金标准集 |
| A19 | §14 | 阶段 1 已完成 | 引用审计报告并更新状态 |
| A20 | §15 | “不要修改现有仓库”已满足 | 记录审计完成并进入阶段 2 |

---

## 附录 B：核心表（概念字段，不是最终 schema）

> 这些字段的存在是为了检验模型的内部一致性；它们不是 DDL。

**Source**

```text
id, kb_id, kind(file|url|connector), display_name, status,
created_at, updated_at, current_content_version_id, deleted_at
```

**SourceLocation**

```text
id, kb_id, source_id, path, volume_id, file_id,
is_current, first_seen_at, last_seen_at, missing_since
```

**ContentVersion**

```text
id, kb_id, source_id, hash_algo, content_hash, size_bytes,
captured_at, blob_id, origin(managed|linked|snapshot)
```

**Extraction**

```text
id, kb_id, content_version_id, parser, parser_version, config_hash,
text_blob_id, text_hash, page_map_json, tables_json, created_at
```

**IndexGeneration**

```text
id, kb_id, embedding_model_id, dim, chunker_version,
created_at, status(building|active|retired)
```

**Claim**

```text
id, kb_id, text, normalized_text, origin(source|ai|user),
author_ref, confidence, temporal_scope, created_at
```

**EvidenceLink**

```text
id, kb_id, claim_id, target_type(span|claim), target_id,
relation(supports|contradicts|qualifies|cites|mentions),
strength(strong|moderate|weak), basis(explicit|inferred),
confidence, method_version, created_at
```

**InferenceStep**

```text
id, kb_id, conclusion_claim_id, premise_refs_json,
reasoning_text, model, prompt_version, created_at
```

**ArtifactVersion**

```text
id, kb_id, artifact_id, version, content, created_by, created_at
```

---

*本文档仅为架构评审。尚未开始任何实现。阻塞性决策必须先由产品负责人批准，才能进行
schema 设计与 spike。*
