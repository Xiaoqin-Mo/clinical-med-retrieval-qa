# 临床医学知识智能检索与辅助问答系统 — 项目状态与上下文交接

**日期：** 2026-11-29
**仓库：** https://github.com/BerryUIKI/Indexa（公开）
**阶段：** 实现前。架构评审已完成。尚未编写任何应用代码。

---

## 1. 一段话概括产品

临床医学知识智能检索与辅助问答系统是一个本地优先的 AI 知识工作台。它导入异构文档、
理解其结构与 claim、通过混合检索查找证据、跨文档比较 claim，并产出回答与研究产物，
其中每个重要结论都能追溯到来源位置。知识库是主要的数据与安全边界。已确认的产品决策
记录在产品交接文档（v0.1，2026-11-29）中。

## 2. 已完成的工作

- **阶段 0——架构评审：** 已完成，有三个阻塞性问题。
- **阶段 1——仓库审计：** 已完成，覆盖六个仓库。
- **仓库：** 以 Apache-2.0 初始化，在 GitHub 上公开。
- **工程流程：** 已定义，包含 G0–G5 关卡。
- **议题待办：** 为决策、spike 与追踪开启了九个议题。

## 3. 仓库审计——结论

| 仓库 | 结论 | 贡献内容 |
|---|---|---|
| OmniGraph | 仅参考；不复用代码 | 唯一完整的混合 RAG（RRF、rerank、ACL、索引 generation），但位于 AFFiNE EE 之下且含 AGPL/无许可证 crate |
| Omera | 借鉴设计；不直接复用代码 | Tauri 2 + Vue 3 + SQLite；增量扫描、watcher 日志、迁移、ONNX 推理 |
| AI-Studio | 复用基础设施代码（Apache-2.0） | Rust `desktop-runtime`/`launcher` 进程生命周期；本地令牌 + origin 中间件 |
| MediaArchiving | 仅参考 | Magic-byte 探测；先按大小碰撞再哈希去重；可恢复扫描 |
| BerryAI | 不采用 | DeepSeek Harness 分支；Electron/Node；领域不匹配 |
| tcm-retrieval-bench | 仅参考 | BM25/稠密基线与 Recall/nDCG/MRR 指标；无许可证 |

关键事实：Qdrant、LlamaIndex、BGE-M3 与 sqlite-vec 在六个仓库中**一个都没有出现**。
临床医学知识智能检索与辅助问答系统的检索核心必须从零构建。

## 4. 架构评审——阻塞性问题

1. **知识库硬隔离没有存储/索引机制。** 隔离必须在数据层默认拒绝。全局去重还会制造
   跨知识库存在性侧信道。
2. **链接存储与历史版本相互矛盾。**“不复制文件”与“历史版本必须保持可访问”在来源
   变化或消失时无法同时成立。
3. **Claim–Evidence 混淆了来源 claim 与 AI 生成的 claim。** 必须分离 origin、证据
   锚点、关系类型与推理步骤。

高风险项：原生文件标识、SQLite/Qdrant 双写一致性、Docling/BGE 桌面资源占用，以及
过于庞大的 MVP。

## 5. 提议的架构（尚未批准）

- **桌面：** Tauri 2 + Vue 3 外壳；Rust 只负责操作系统集成、进程生命周期与更新。
- **核心：** 一个 Python FastAPI 服务，桌面与服务器共享；不存在第二份业务逻辑实现。
- **存储：** SQLite 作为事实来源；Qdrant 作为可重建的派生索引；blob 存储负责受管字节。
- **索引一致性：** SQLite outbox、确定性 point ID、启动时对账。
- **标识：** `Source → SourceLocation → ContentVersion → Extraction → IndexGeneration`；
  引用锚定到不可变 Extraction 的 span，而不是 chunk。
- **Claim：** `origin`（source/ai/user）必填；关系词表
  `supports/contradicts/qualifies/cites/mentions`；多跳结论使用 `InferenceStep`；
  渲染引用前设置校验门禁。
- **服务器版：** 同一个核心镜像、带租户/principal 字段与 RLS 的 PostgreSQL、对象存储、
  Qdrant 服务器模式。

## 6. 工程约定

- **语言：** 所有项目材料使用英文——文档、注释、提交、议题、pull request、ADR。
- **工作流：** 主干开发。`main` 是唯一长期分支且必须保持可发布；小提交；不用长期
  功能分支。
- **提交：** 英文 Conventional Commits。
- **许可证：** Apache-2.0。第三方复用记录在 `THIRD_PARTY_NOTICES.md`。
- **决策：** 不可逆或成本高的选择记录为 `docs/adr/` 中的 ADR。

## 7. 仓库内容

```text
README.md
CONTRIBUTING.md
LICENSE
NOTICE
THIRD_PARTY_NOTICES.md
.editorconfig
.gitattributes
.gitignore
docs/indexa-repo-audit-2026-11-29.md
docs/architecture-review-2026-11-29.md
docs/engineering-process.md
```

## 8. 议题待办

| # | 标题 | 类型 | 状态 / 建议 |
|---|---|---|---|
| 1 | 选择知识库隔离强制模型 | 阻塞性决策 | 元数据方案 B（单库 + `kb_id` + 复合外键 + Scope）；向量每知识库一个 collection；按知识库去重 |
| 2 | 链接存储的文件标识链与历史版本 | 阻塞性决策 | 采用标识链；持久化 Extraction 文本；原生文件 ID spike S2 |
| 3 | 分离来源 claim 与生成 claim | 阻塞性决策 | 采用 origin 分离、span 锚点、InferenceStep、校验门禁 |
| 4 | SQLite/Qdrant 一致性：outbox 与确定性 point ID | 决策 | 批准 outbox + `uuid5(generation_id, chunk_id)` + 对账 |
| 5 | 评估 Docling 与专用解析器及 LlamaIndex | Spike | 在 ADR-009 之前运行 S1/S1b |
| 6 | 将 MVP 拆分为 MVP-0/1/2；把深度研究排除在 MVP-0 之外 | 产品决策 | 批准拆分 |
| 7 | 定义检索与引用评测基线 | 质量决策 | 金标准集 + 指标定义 |
| 8 | 为服务器版预留租户与 principal 模型 | 决策 | 现在预留字段；以后加 RLS |
| 9 | 架构关卡 G0–G5 | 追踪 | 保持开启直到 G5 |

## 9. 关卡与状态

| 关卡 | 状态 | 所需证据 |
|---|---|---|
| G0 范围 | 开启 | 议题 #6 |
| G1 决策 | 开启 | 议题 #1–#3、ADR-002 至 ADR-007 |
| G2 Spike | 未开始 | S2、S7、S1、S10（阻塞项）；然后是 S4/S5/S6 |
| G3 工程基础 | 未开始 | OpenAPI v1、schema v1、迁移测试、CI 关卡 |
| G4 垂直切片 | 未开始 | MVP-0 验收标准 |
| G5 发布 | 未开始 | 已签名安装包、beta/stable、回滚演练 |

## 10. 后续行动（按顺序）

1. 解决 **#1**（知识库隔离），然后 **#2**（标识/版本），然后 **#3**（Claim–Evidence）。
2. 编写并批准 **ADR-002 至 ADR-007**；关闭对应议题。
3. 解决 **#6**（MVP 范围）与 **#7**（评测基线）。
4. 运行阻塞性 spike **S2**（原生文件标识）与 **S7**（SQLite/Qdrant 一致性），然后
   **S1** 与 **S10**。
5. 构建 G3 工程基础：OpenAPI、schema v1、迁移、CI 关卡。
6. 仅在 G3 之后开始 MVP-0 垂直切片。

## 11. 新设备上的恢复清单

```bash
git clone https://github.com/BerryUIKI/Indexa.git
cd Indexa
gh auth status
```

然后：

1. 阅读 `README.md`、`docs/architecture-review-2026-11-29.md` 与
   `docs/engineering-process.md`。
2. 打开议题 #1–#3 并添加决策或评论。
3. 在 G3 关闭之前不要编写应用代码。
4. 不需要任何仅本地状态：所有项目材料都在仓库中。
5. 原始产品交接文档保存在上一台设备的 `C:\Users\ArtSu\Downloads\writing-block.md`；
   如果仍然需要，将其复制到新设备。

## 12. 注意事项

- 由于 `F:\dev` 未挂载，审计使用的是各仓库 GitHub `origin` 的 HEAD；未覆盖未推送的
  本地更改。
- 审计与评审是静态的：没有执行任何被审计的代码。
- 仓库是公开的。它不包含密钥；请保持如此。
- GitHub CLI 以 `BerryUIKI` 身份认证；仓库是公开的，推送发往 `origin/main`。
