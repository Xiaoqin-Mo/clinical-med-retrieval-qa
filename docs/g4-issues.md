# G4 垂直切片 — 议题草案

- **状态：** 已于 2026-12-19 作为 #14–#23 开启
- **日期：** 2026-12-19
- **关卡：** G4 垂直切片（[工程流程](../engineering-process.md) §3，追踪议题 #9）
- **范围契约：** [MVP 范围](mvp-scope.md) §2（MVP-0）
- **相关：** [实验计划](eval/experiment-plan.md)、
  [实验议题草案](eval/experiment-issues.md)

**排版：** 每个议题一节，按开启顺序排列。标题就是议题标题，标签就是它携带的标签，
围栏块是议题描述。每个议题都链接到 #9；没有一个改变
[工程流程](../engineering-process.md)中的 G4 退出标准——它们正是这些标准所需的工作。

## 依赖顺序

| 议题 | 标题 | 标签 | 依赖 |
|---|---|---|---|
| [#14](https://github.com/BerryUIKI/Indexa/issues/14) | `[G4] 导入：扫描、文件标识、内容版本与存储模式` | `enhancement` | — |
| [#15](https://github.com/BerryUIKI/Indexa/issues/15) | `[G4] 解析：Markdown、TXT 与文本 PDF 到不可变 extraction` | `enhancement` | #14 |
| [#16](https://github.com/BerryUIKI/Indexa/issues/16) | `[G4] 索引：分块、嵌入、Qdrant outbox worker 与可恢复作业` | `enhancement` | #14、#15 |
| [#17](https://github.com/BerryUIKI/Indexa/issues/17) | `[G4] 检索：混合搜索与证据锚点` | `enhancement` | #16 |
| [#18](https://github.com/BerryUIKI/Indexa/issues/18) | `[Decision] 选择 MVP-0 回答模型边界` | `decision`、`architecture` | 在 #19 之前任意时间 |
| [#19](https://github.com/BerryUIKI/Indexa/issues/19) | `[G4] 回答与引用：单轮回答、锚点、校验门禁` | `enhancement` | #17、#18 |
| [#20](https://github.com/BerryUIKI/Indexa/issues/20) | `[G4] 桌面 UI：Vue 渲染器与外壳写入命令` | `enhancement` | 渐进，在 #14–#19 之后 |
| [#21](https://github.com/BerryUIKI/Indexa/issues/21) | `[Eval] 评测运行器：从产品产出运行文件` | `quality` | 检索部分在 #17 之后，回答在 #19 之后 |
| [#22](https://github.com/BerryUIKI/Indexa/issues/22) | `[Eval] 完成语料 v1：私有切片与 gold v3 PDF 标注` | `quality` | 金标准在 #15 之后；私有切片任意时间 |
| [#23](https://github.com/BerryUIKI/Indexa/issues/23) | `[G4] 证据：第 1 次运行基线、下限、一致性 κ 与 G4 检查清单` | `quality` | #14–#22 |

S4b（按 Recall@10 选择默认嵌入层级）需要在开发集上完成 4 与 8；它记录在 #9 上，不是
单独的议题。

---

## 草案 1 — `[G4] 导入：扫描、文件标识、内容版本与存储模式`

**标签：** `enhancement`

```markdown
## Context

G3 留下的是只读仓储与仅支持 GET 的路由。标识链的表已经存在（`0001_schema_v1.sql`
中的 `sources`、`source_locations`、`documents`、`content_versions`、`content_blobs`），
但没有任何代码写入它们；schema-v1 说写入路径将随拥有其事务边界的摄取服务一起到来。

MVP-0 需要文件夹导入、受管与链接存储模式、单知识库内按内容哈希精确去重、手动重扫
（不启用文件系统监视器）以及保留版本（ADR-004、ADR-005、MVP 范围 §2）。

## Scope

- 核心中拥有事务边界的摄取服务；带作用域仓储上的写入方法。每次写入都携带 `Scope`；
  不存在无作用域路径。
- 文件夹注册与递归扫描；手动重扫。MVP-0 不启用监视器。
- 按 ADR-004 实现标识：`Source` UUID；`SourceLocation` 历史记录路径、卷与原生文件 ID
  （S2）；重命名/移动检测；SHA-256 内容哈希；字节变化时创建 `ContentVersion` 并保留
  旧版本；哈希期间文件变化则重试；不跟随符号链接与 junction；`missing` 与 `offline`
  状态。
- 去重：仅在同一知识库内按内容哈希（`content_blobs`）；绝不跨知识库查询哈希
  （ADR-002 I6，硬性不变量 1）。
- 按 Source 选择存储模式（ADR-005）：受管模式把字节复制到 blob 存储；链接模式默认不
  存字节并保留提取文本；`keep_snapshot` 可按 Source 选择。
- 为导入/重扫与进度增加增量式 `/v1` 写入路由；用
  `uv run python tools/export_openapi.py` 重新生成 `openapi/indexa-v1.json`。
- 如果摄取状态需要新表或新列，增加仅向前的迁移 `0002_*.sql` 并在 `schema_audit.py`
  中覆盖它。
- 路径处理是敌意输入面：路径穿越、符号链接逃逸与特殊文件以 problem 文档拒绝。

## Acceptance criteria

- 将文件夹导入知识库 A 会创建 Source、Document 与 ContentVersion；同一知识库中的相同
  文件被去重；知识库 B 无法读取或探测它们（相同 404，无哈希预言机）。
- 重命名/移动保留 Source ID；编辑创建新的 ContentVersion 并保留旧的；删除链接文件将
  状态设为 `missing` 并保留版本。
- 路径穿越与符号链接情形有负向测试；SQL 保留在 `src/indexa/storage`。
- 新路由有隔离金丝雀，且 OpenAPI 漂移测试通过。
- 为 G4 测量并记录：1,000 篇文档导入成功率 ≥98%；10k 文件第二次扫描 ≤首次扫描时间的
  10%（MVP-0 退出标准）。
- 相关：#9；ADR-002、ADR-004、ADR-005、ADR-014、ADR-015。
```

## 草案 2 — `[G4] 解析：Markdown、TXT 与文本 PDF 到不可变 extraction`

**标签：** `enhancement`

```markdown
## Context

ADR-009 为 MVP-0 选择了专用技术栈：Markdown 与纯文本直接读取，文本型 PDF 使用
`pdfplumber`。S1 测得 PDF 为 24 ms/页，而 Docling 为 5.6 s/页。Extraction 不可变，
并供给引用锚点（ADR-006）与 chunk（ADR-004）。

## Scope

- `DocumentParser` 接口与格式路由，能检测格式并明确拒绝 Markdown、TXT 与文本 PDF
  之外的内容。
- Extraction 写入器：文本、`text_hash`、页码映射、章节树、表格、解析器名称与版本、
  配置哈希、偏移编码版本。偏移是 Unicode 码点（ADR-006）。
- 确定性输出：对同一 ContentVersion 解析两次得到相同文本与摘要。重新解析创建新的
  Extraction；绝不更新已有 Extraction。
- 扫描版、加密、空或损坏的 PDF 可见地失败（作业状态），绝不悄悄产生空 extraction。
- 将 `pdfplumber` 加入运行时依赖；许可证门禁
  （`uv run python tools/check_dependencies.py`）与 `THIRD_PARTY_NOTICES.md` 必须通过。

## Acceptance criteria

- 语料 v1 中的每篇 Markdown、TXT 与文本 PDF 都能解析；文本摘要在重跑与跨机器间稳定。
- 页码映射条目与文本的码点偏移对齐；CJK 与其他多字节文本通过偏移测试。
- 不支持的、加密的与扫描版 PDF 产生带原因的可见失败。
- Extraction 行不可变（无更新路径；ADR-006“重新解析”）。
- 许可证门禁通过。
- 相关：#9；ADR-004、ADR-006、ADR-009、S1。
```

## 草案 3 — `[G4] 索引：分块、嵌入、Qdrant outbox worker 与可恢复作业`

**标签：** `enhancement`

```markdown
## Context

Schema v1 已有 `index_generations`、`chunks` 与 `index_outbox`，但没有 worker 或引擎
代码；`jobs` 表被刻意留到摄取流水线设计它时（schema-v1 决策 6）。ADR-008 定义了
outbox 协议、确定性 point ID、租约、退避、死信、对账与 generation 切换。S6 测得
嵌入式 Qdrant 存储为 5.7–7.8 points/s，仅单进程，没有快照，因此 SQLite 是唯一的备份
权威。S4 测得 BGE-M3 int8 每 512 token chunk 耗时 570 ms（100k chunk 需 16–19 小时）；
有记录的备选方案把索引器限制在批大小 8 与 256 token chunk。

## Scope

- 基于 Extraction 的确定性分块器：chunk 行携带字符偏移、文本哈希、页码与章节路径
  （ADR-004）。分块参数是 `IndexGeneration` 标识的一部分。
- `Embedder` 端口使用 BGE-M3 int8 ONNX（`onnxruntime`）；一次前向同时产出稠密向量
  与稀疏头所需的 token 状态（S4）。默认嵌入层级稍后由 S4b 选择，因此层级是 generation
  上的配置。
- 嵌入式 Qdrant，每个知识库一个 collection（ADR-003），稠密与稀疏向量，payload 携带
  `kb_id`、`generation_id`、`chunk_id`、`document_id`、`payload_hash`；point ID 为
  `uuid5(generation_id, chunk_id)`（ADR-008 S3）。
- Outbox worker：带租约认领、幂等应用、标记已应用、退避与 N 次尝试后进入死信、回收
  过期租约、启动时与按计划对账、从 SQLite 重建 generation、原子切换活跃指针。
- `jobs` 表（向前迁移 `0002_*.sql`）：为导入、解析与索引持久化作业状态，使重启可恢复；
  通过增量 API 路由暴露状态。
- 单进程拥有存储。索引期间 kill -9 故障注入是必需测试。

## Acceptance criteria

- 重放任何 outbox 操作都是幂等的；在提交与写入之间，或写入与标记之间发生 kill，不会
  留下缺失或重复的 point。
- 删除 Qdrant 数据并从 SQLite 重建得到相同的 point 集合；对账报告缺失、孤立与已修复
  计数。
- 活跃 generation 绝不暴露构建中的 generation；查询绝不读取非活跃 generation。
- 被中断的作业在重启后恢复；死信行可见。
- 测试覆盖确定性 point ID、租约/退避/死信、generation 切换与 kill -9 情形；隔离金丝雀
  包括 outbox。
- 相关：#9；ADR-003、ADR-008、S4、S6、S7。
```

## 草案 4 — `[G4] 检索：混合搜索与证据锚点`

**标签：** `enhancement`

```markdown
## Context

MVP-0 检索是在嵌入式 Qdrant 存储上的 BGE-M3 稠密 + 稀疏配 RRF 融合，重排作为开关
（MVP 范围 §2）。LAT-1 为 100k chunk 上的搜索设定 P95 ≤ 800 ms 预算。S5 测得 CPU 对
50 个候选重排耗时 14–48 s，因此重排器是可选层级，CPU 默认返回恒等排序。

## Scope

- 使用固定模型进行查询嵌入（稠密 + 稀疏）；仅针对该知识库的 collection 与活跃
  generation 做 Qdrant 搜索。
- 稠密与稀疏两条腿的 RRF 融合；可选重排端口，CPU 上为恒等排序。
- 每个命中映射到其 chunk，并映射到确切文本的证据锚点
  `(extraction_id, char_start, char_end, quote_hash)`（ADR-006）；chunk 从不被引用。
- 增加增量式 `/v1` 搜索路由；重新生成 OpenAPI 契约。

## Acceptance criteria

- Q3（罕见标识符）与 Q4（改写）分层可区分：纯稠密与纯稀疏的比较各自在对方的分层上
  失败（为实验 E1 做准备）。
- 结果只来自活跃 generation 与带作用域的知识库；跨知识库与其他 generation 的金丝雀
  不返回任何内容。
- 每个命中携带可通过证据路由解析的有效锚点。
- 测量并记录 LAT-1 P50/P95；在 100k chunk 索引上检查 ≤800 ms P95 预算，或记录偏差。
- 相关：#9；ADR-002、ADR-003、ADR-006、ADR-008、S4、S5、S6。
```

## 草案 5 — `[Decision] 选择 MVP-0 回答模型边界`

**标签：** `decision`、`architecture`

```markdown
## Context

MVP-0 需要带引用的单轮回答，但回答模型及其运行时尚未选定。ADR-011 §7.2 正是因此把
LAT-2 留作“已测量但未固定”，并把问题列为开放问题 2：本地 Ollama 模型还是随包运行时。
模型端点是外部提供方边界，因此该选择需要 ADR（工程流程 §4）。

## Decision required

记录一份 ADR，涵盖：

- MVP-0 使用哪个回答模型与运行时，权重从何而来（随包附带、首次使用时下载，还是由用户
  提供）；
- 核心如何校验加载的模型标识，与桌面监督保持一致（核心在其运行与索引 generation 中
  记录所加载的内容）；
- 评测工具按 ADR-011 §6.4 在每个运行文件中固定什么（回答模型摘要、提示版本）；
- 对照桌面预算的延迟与内存预期，以及离线行为；
- 通过许可证门禁的许可证与安装包占用后果。

## Acceptance criteria

- ADR 已接受并从 `docs/adr/README.md` 链接。
- 草案 6 引用该 ADR；LAT-2 可以对照所选模型测量。
- ADR 被接受之前不落地任何回答模型代码。
- 相关：#9；ADR-007、ADR-011（§6.4、§7.2、开放问题 2）、桌面监督。
```

## 草案 6 — `[G4] 回答与引用：单轮回答、锚点、校验门禁`

**标签：** `enhancement`

```markdown
## Context

ADR-007 把回答流水线定义为三个阶段——结构化生成、校验、渲染——schema 已经有
`claims`、`evidence_spans`、`artifacts`、`verifications` 与 `inference_steps`。其不变量
C4 与 C10（每条已发布引用都有 Verification 记录；生成的 claim 绝不作为来源 claim 渲染）
仍然延后，因为生成流水线尚不存在。标注指南固定了推理标记：句子以 `Inference:`（英文）
或 `推断：`（中文）开头。

## Scope

- 使用草案 5 选定的回答模型进行结构化生成：章节/claim、证据引用、多跳结论可选的
  `InferenceStep`。
- 校验门禁：结构性（引用存在、同一知识库、span 可解析、引文哈希匹配）与语义性（支持
  判断存入 `verifications`）；无支持的引用绝不作为有支持渲染。
- 渲染：引用是结构化锚点 `(extraction_id, char_start, char_end, quote_hash)`；每个
  事实性句子携带引用或确切的推理标记；语料缺少证据时弃答。
- 增加返回句子、引用与推理标记的增量式 `/v1` 提问路由；重新生成 OpenAPI 契约。
- 不可信文档：提取文本被分隔，绝不成为对工具或模型调用的指令（硬性不变量 7）。

## Acceptance criteria

- 每条发出的引用都能通过证据路由解析；引文哈希匹配；被篡改的 extraction 报告为无效，
  绝不重定向。
- 每个事实性句子都有引用或确切的 `Inference:` / `推断：` 标记；每条已发布引用都有
  Verification 行（C10）。
- 没有支持 span 的 Q5 类问题弃答，而不是凭常识回答。
- 放入文档文本的提示注入夹具无法改变工具或模型行为。
- 为所选模型记录 LAT-2；隔离金丝雀覆盖提问路由。
- 相关：#9；ADR-006、ADR-007、ADR-011、标注指南 §5。
```

## 草案 7 — `[G4] 桌面 UI：Vue 渲染器与外壳写入命令`

**标签：** `enhancement`

```markdown
## Context

ADR-001 确定 Tauri 2 配 Vue 3 渲染器。`ui/index.html` 是占位；桌面监督说垂直切片会
带来真实界面。渲染器从不持有令牌：它调用 Tauri 命令，由 Rust 外壳发起 HTTP 请求
（ADR-015 决策 6）。外壳当前只暴露只读的 `core_state`、`core_health` 与
`core_get(path)`。

## Scope

- Tauri 外壳内的 Vue 3 渲染器；webview 中不含令牌。
- MVP-0 用户闭环：创建、切换与删除知识库；拖放与文件夹导入并选择受管/链接；摄取与
  索引进度及重试；搜索；带引用的单轮对话；沿引用回到 extraction 中的确切文本；版本
  列表与打开旧版本的 extraction；数据目录、模型端点与重排开关设置。
- 写入（POST）的外壳命令，使用与 `core_get` 相同的路径守卫（`/v1/` 前缀、无协议
  方案、无空白、无 `..`），并配 Rust 测试。
- 文档文本按不可信数据渲染（转义，无原始 HTML），遵循 ADR-015。

## Acceptance criteria

- `docs/mvp-scope.md` §2 中的闭环在窗口中可用：导入 → 提问 → 沿引用到达确切文本。
- 渲染器中绝不出现令牌；Rust 测试覆盖写入代理路径守卫。
- 作业失败可见并提供重试操作。
- 相关：#9；ADR-001、ADR-015、桌面监督。
```

## 草案 8 — `[Eval] 评测运行器：从产品产出运行文件`

**标签：** `quality`

```markdown
## Context

ADR-011 §6.2 说评测工具通过 HTTP API 所调用的同一批应用服务驱动产品。今天
`indexa_eval` 可以生成、校验、评分、测量一致性并打印指纹，但没有任何东西从产品产出
运行文件。ADR-011 §6.3 还列出了 `eval-retrieval` CI 作业（手动触发、关卡前、开发集、
仅 CPU）；目前只有 `eval-metrics` 存在。

## Scope

- `python -m indexa_eval run` 驱动核心（HTTP 冒烟模式或服务层），执行一个切分，并将
  运行文件写入 `eval/runs/`，携带 ADR-011 §6.4 要求的来源信息（语料与金标准版本、
  评测工具提交、Python 与库版本、模型摘要、种子、硬件指纹）。
- 现有 `score` 路径消费它；`--floor` 与 `--record-heldout` 正常工作。
- 增加 `eval-retrieval` 工作流作业（`workflow_dispatch`），仅 CPU，使用固定嵌入模型。
- 评测工具保持在产品依赖图之外；产品永不导入 `indexa_eval`。

## Acceptance criteria

- 开发集的一次运行产出的运行文件能被 `score` 接受，且除本次运行合理存在的警告外无其他
  警告。
- 测试覆盖针对桩的运行器以及运行文件中的来源字段。
- CI 包含 `eval-retrieval` 作业，且 `eval-metrics` 仍然通过。
- 相关：#9；ADR-011 §6，实验计划 §3 与 §4。
```

## 草案 9 — `[Eval] 完成语料 v1：私有切片与 gold v3 PDF 标注`

**标签：** `quality`

```markdown
## Context

在清单不完整时，基线策略拒绝发布基线。语料 v1 有 60 篇文档中的 50 篇：私有切片
（10 篇 PDF）缺失，且 gold v2 没有 15 篇公开 PDF 的 span。ADR-016 §5 说这些标注在解析
技术栈存在后落在 gold v3。金标准校验目前只读取已提交文本文件并跳过 PDF（“PDF 在解析
后校验”）。

## Scope

- 按 `docs/eval/private-slice.md`：产品负责人选择 10 篇 PDF，把盐保存在仓库之外，用
  `python -m indexa_eval private` 记录加盐哈希与语言。内容绝不进入仓库。
- 在标注之前先决定如何为金标准校验提供 PDF 提取文本（例如每篇 PDF 一个已提交的提取
  附属文件，或对照记录的产品提取摘要校验）；金标准 span 需要可哈希的提取文本。
- Gold v3：按已冻结的标注指南为 15 篇公开 PDF 标注来源 claim 与查询；保持分层切分
  精确（ADR-016 §3）。
- 在任何新标注之前，把重叠样本大小定为书面决策（60 条查询下为 10 还是 12）。

## Acceptance criteria

- `uv run python -m indexa_eval validate` 报告完整清单（60 篇文档、25 篇 PDF）以及其
  span 全部通过校验的金标准版本。
- 不提交任何私有内容；只有加盐摘要与语言。
- 金标准版本在标注指南与基线策略中注明。
- 相关：#9；ADR-011 §1、ADR-016 §5、标注指南、私有切片流程。
```

## 草案 10 — `[G4] 证据：第 1 次运行基线、下限、一致性 κ 与 G4 检查清单`

**标签：** `quality`

```markdown
## Context

只有证据在 #9 中链接后 G4 才关闭。关卡要求 MVP-0 验收标准、检索与引用指标以及崩溃
恢复测试（工程流程 §3）。基线策略要求完整语料、已记录的一致性、具名切分、区间，以及
供关卡使用的人工标签。

## Scope

1. 用草案 8 在开发集上运行第 1 次运行；将基线报告与 JSON 写入
   `docs/eval/baselines/YYYY-MM-DD-mvp0-run1.{md,json}`，含 95% 区间与基线策略列出的
   每个字段；由第 1 次运行设定 `floors.json`（ADR-011 §7.3）。
2. 在发布基线之前，对第 1 次运行重叠样本执行一致性协议
   （`docs/eval/experiment-plan.md` §4；实验议题草案 2）。
3. 如果关卡声称其数字，在 G4 运行留出集一次，并用 `--record-heldout` 记录；报告打印
   次数。
4. 为每条 MVP-0 退出标准记录证据链接：1,000 篇文档导入成功率 ≥98%；10k 文件第二次
   扫描 ≤10%；引用可解析性 100%；崩溃恢复（被中断的摄取与索引恢复，索引从 SQLite
   重建）；带区间的检索 Recall@10；100k chunk 上搜索 P95 ≤800 ms；每个暴露面的隔离
   金丝雀；来源变化或被删除后链接历史引用仍可解析。
5. 错过的发布目标记录其数字、原因与计划（ADR-011 §7.3 规则 3）；绝不改写目标。
6. 在 #9 上勾选 G4 并附链接，或记录仍缺少的内容。

## Acceptance criteria

- 基线报告、一致性 JSON 与 `floors.json` 已提交。
- 每条 G4 退出标准都有证据链接或已记录的未达成。
- 只有在上述全部完成之后 #9 才显示 G4 关闭；接下来开启 G5。
- 相关：#9；ADR-011、ADR-016、基线策略、实验计划 §4–5。
```
