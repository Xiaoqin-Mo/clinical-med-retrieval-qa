# 临床医学知识智能检索与辅助问答系统 — 现有代码库与架构审计

- **审计日期：** 2026-11-29
- **审计角色：** 高级软件架构师 / 代码库审计员
- **被审计仓库：** OmniGraph、Omera、AI-Studio、MediaArchiving、BerryAI、tcm-retrieval-bench
- **审计类型：** 只读。未修改、删除或重命名任何被审计仓库。

---

## 0. 范围、方法与局限

### 0.1 审计来源

外部开发盘 `F:\dev` 在审计期间未挂载（该机器只有 C: 与 D: 物理磁盘）。在负责人确认下，
审计使用了每个仓库 GitHub `origin` 默认分支的 HEAD，浅克隆到临时目录。没有向项目写入
任何内容。

| 仓库 | 快照提交 | 快照日期 | 备注 |
|---|---|---|---|
| OmniGraph | `ea93d85` | 2026-09-03 | `main`；最后一次 GitHub 推送 2026-09-03 |
| Omera | `8bdd80e` | 2026-11-03 | `main`；其他 ref 活跃至 2026-11-28 |
| AI-Studio | `cf8e3d7` | 2026-11-29 | `main` |
| MediaArchiving | `3190780` | 2026-11-19 | `main` |
| BerryAI | `9fefcd43` | 2026-11-01 | `dev` |
| tcm-retrieval-bench | `1da5621` | 2026-09-22 | `main` |

### 0.2 方法与状态定义

- 阅读源文件、依赖清单（`Cargo.toml`、`package.json`、`requirements.txt`）、数据库
  schema、测试目录、CI 工作流与许可证文件。
- **README 声明不照单全收。** README 与代码之间的冲突会明确指出。
- 能力状态：
  - ✅ **完整实现**：存在生产调用路径，不是占位，且有测试或明确的运行时入口
  - 🟡 **部分实现**：可用但范围有限（仅部分文件类型 / 仅服务端 / 缺少关键步骤 / 测试薄弱）
  - ⛔ **骨架或占位**：只有类型、接口或脚手架
  - ❌ **未实现 / 未找到**

### 0.3 局限（必须理解）

1. **未覆盖未推送的本地修改。** GitHub HEAD 可能与 `F:\dev` 工作副本不同；本地未提交的
   实验不在这些结论范围内。
2. **浅克隆不包含完整历史。** 提交数来自 GitHub API；未评估分支演进与回滚成本。
3. **没有运行任何仓库**（只读审计）。结论基于静态阅读；“完整实现”不等于“已验证可运行”。
4. 未审计完整第三方依赖闭包；只检查了关键依赖与许可证风险点。

---

## 1. 执行摘要

### 1.1 一句话结论

**临床医学知识智能检索与辅助问答系统应作为新仓库构建，进行选择性代码复用并大量借鉴
设计——不派生自任何现有仓库。** 六个仓库都没有提供临床医学知识智能检索与辅助问答系统
所需的文档 RAG 引擎。唯一完整的混合检索实现位于 OmniGraph，其相关代码在 **AFFiNE 企业版
（EE）目录**下，并依赖 **AGPL-3.0** 与**无许可证**的 crate。无法复用。

### 1.2 关键发现

**发现 1：目标检索技术栈在现有仓库中几乎不存在。**
对全部六个仓库（所有文件类型）做全文搜索发现：

| 目标技术 | 出现次数 |
|---|---|
| Qdrant | **0** |
| LlamaIndex | **0** |
| BGE-M3 | **0** |
| BGE-Reranker | 仅在 OmniGraph 有一处 Cloudflare 托管的 `@cf/baai/bge-reranker-base` 引用（云端模型，不是本地 v2-m3） |
| sqlite-vec | **0** |
| pgvector | 仅 OmniGraph（30 个文件） |
| Rerank | 仅 OmniGraph（36 个文件） |
| BM25 | 仅 OmniGraph 与 tcm-retrieval-bench |
| Hybrid | 仅 OmniGraph（真正的 RRF 融合） |

换言之，临床医学知识智能检索与辅助问答系统的检索核心（BGE-M3 稠密+稀疏、Qdrant、本地
重排、混合检索）**必须从零构建**。现有仓库可以提供设计与评测参考，而不是引擎。

**发现 2：唯一完整的 RAG 实现带有双重许可证负担。**
OmniGraph 的混合检索位于 `packages/backend/server/src/plugins/copilot/`，受 **AFFiNE
企业版许可证**约束（禁止无订阅的生产使用与再分发）。其检索与 LLM 依赖 `memory-indexer`
与 `llm_adapter` 在 `deny.toml` 中被明确列入 **AGPL-3.0** 允许列表，`safefetch` 也
**没有上游许可证声明**。任何代码复用都会同时引入 EE 与 AGPL 约束。

**发现 3：Omera 是临床医学知识智能检索与辅助问答系统桌面技术栈最接近的匹配。**
Omera 是 Tauri 2 + Vue 3 + Rust + SQLite，Apache-2.0，728 次提交、108 stars、三平台 CI、
113 个测试相关文件。其文件扫描、增量索引、SHA-256 去重、文件系统监视日志、SQLite 迁移
纪律与 ONNX 本地推理（CLIP/WD14）都是高质量参考。然而所有业务逻辑都在 Rust 中，且它只
处理图像——没有文档解析、全文搜索或混合检索。

**发现 4：AI-Studio 提供了最成熟的“桌面外壳 + 本地 Python 服务”运行时模式。**
AI-Studio 是 FastAPI + Tauri 2（React）+ Rust launcher/desktop-runtime，Apache-2.0，
493 次提交。其 Rust `desktop-runtime` 实现了 Windows Job Objects、健康检查、优雅关闭与
单实例锁。`backend/app/core/session.py` 实现了每次启动的临时令牌加本地服务的 origin
允许列表。两者都契合临床医学知识智能检索与辅助问答系统的“桌面托管本地后端”需求，且
许可证干净——**本审计建议直接复用的唯一代码**。

**发现 5：另外三个仓库没有代码复用价值（但有一定参考价值）。**
- **MediaArchiving：** 3,124 行 Rust，仅 6 次提交，阶段 2 明确未实现。其 magic-byte
  探测与“先按大小碰撞再哈希”的去重策略值得借鉴，但代码是媒体归档 CLI，不是知识库组件。
- **BerryAI：** DeepSeek Harness（MIT）的镜像/轻微修改分支；全部 24,924 次提交与 51 位
  贡献者都来自上游。领域是 Electron + Node 上的编码 agent harness，与 Tauri + Python +
  Vue 不兼容。
- **tcm-retrieval-bench：** 研究基准脚本，**没有 LICENSE 文件**（默认保留所有权利），
  仅一次提交。其 BM25/稠密检索与 Recall/nDCG/MRR 指标是有用的方法参考；代码不可复用。

**发现 6：没有仓库解决“桌面 + 服务器共享单一业务逻辑”。**
- OmniGraph 维护两套实现（本地 nbstore + NestJS/Postgres 服务端）——正是临床医学知识
  智能检索与辅助问答系统必须避免的重复。
- Omera 仅桌面；其 `DatabaseDialect` 枚举（SQLite/MySQL/Postgres）**只有 SQLite
  实现**，是虚假的可移植性信号。
- AI-Studio 的 Python 后端既可在本地运行也可在 Docker 中运行——是单一业务逻辑唯一的
  接近示例——但它紧密耦合于图像生成。

这推动了临床医学知识智能检索与辅助问答系统的核心架构决策：**从第一天起业务逻辑只能有
一份拷贝**，且数据模型必须预留 `workspace_id`。

### 1.3 复用汇总

| 仓库 | 总体建议 | 可复用代码 | 仅参考 |
|---|---|---|---|
| OmniGraph | **仅参考（避免复用代码）** | 无 | 混合 RRF、ACL 过滤、索引 generation/租约 |
| Omera | **借鉴 + 选择性移植** | 无直接 Python 复用；设计可移植 | 扫描器、监视日志、SQLite 迁移、ONNX 推理 |
| AI-Studio | **复用基础设施代码** | `desktop-runtime`、`launcher`、`session.py`（Apache-2.0） | 进程监督、任务注册表、提供方代理 |
| MediaArchiving | **仅参考** | 无 | Magic-byte 探测、大小碰撞 + BLAKE3 去重、可恢复扫描 |
| BerryAI | **不采用** | 无 | 提供方中立的 LLM 服务、作业抽象 |
| tcm-retrieval-bench | **仅参考** | 无（无许可证） | 检索指标与基准方法 |

---

## 2. 仓库清单

### 2.1 OmniGraph

| 项目 | 内容 |
|---|---|
| 定位 | 派生自 AFFiNE / BlockSuite 的“多模态知识库 + 无限画布” |
| 技术栈 | TypeScript 5/6、React 19、NestJS、Electron 39、Rust（NAPI-RS/UniFFI）、Tauri 2（原型）、PostgreSQL + pgvector、Redis + BullMQ |
| 规模 | 10,135 个跟踪文件；5,845 个 `.ts`、1,126 个 `.tsx`、565 个 `.swift`、237 个 `.rs`；约 64,230 行服务端 TypeScript |
| 提交 | **13**（AFFiNE 快照导入，不是长期运行的项目）；0 stars、0 forks |
| 结构 | `packages/backend/{server,native}`、`packages/frontend/{core,apps,component,...}`、`blocksuite/`、`tools/`、`tests/` |
| 入口 | 服务端 `packages/backend/server/src/index.ts`；生产桌面 `packages/frontend/apps/electron/`；Tauri 原型 `packages/frontend/apps/tauri/src-tauri/src/main.rs` |
| 数据库 | PostgreSQL + pgvector（Prisma 6）；Redis（BullMQ / socket.io adapter） |
| 构建 | pnpm workspaces + Turborepo + Cargo workspace；`.docker/dev/compose.yml.example`（Postgres/Redis/Mailpit） |
| 测试 | 921 个测试相关文件（Vitest/Rust） |
| 许可证 | 根 LICENSE：MIT + **`packages/backend/server` 与 `packages/common/native` 的 AFFiNE EE 许可证**；BlockSuite 为 MPL-2.0 |
| 主要风险 | EE 生产限制；`deny.toml` 允许 AGPL（`memory-indexer`、`llm_adapter`、`path-ext`）；`safefetch` 无许可证；13 次提交意味着极高的上游同步成本 |

**README 与实现：** README 声称有“桌面客户端（Electron / Tauri）”与“高性能 Rust 核心”。
Tauri 应用实际上只有 **351 行**（`commands.rs` 71 + `storage.rs` 249 + `lib.rs` 25 +
`main.rs` 6），有七个命令（`get_system_info`、`save_canvas_nodes`、`load_canvas_nodes`、
`search_canvas_nodes`、`save_graph_links`、`get_all_graph_links`、`greet`）——一个 SQLite
图节点原型。生产桌面是 Electron。

### 2.2 Omera

| 项目 | 内容 |
|---|---|
| 定位 | 面向 AI 生成图像的本地资产管理器与提示词工作室 |
| 技术栈 | Tauri 2、Vue 3.5、Vite 6、Rust 2021、SQLite（rusqlite bundled）、ONNX Runtime（`ort`）、`notify` 文件监视 |
| 规模 | 619 个文件；约 44,800 行 Rust；52 个 Vue 文件；113 个测试相关文件 |
| 提交 | **728**，2 位贡献者；108 stars、6 forks；三平台 CI 加 macOS App Store 发布工作流 |
| 结构 | `crates/{omera-domain,omera-metadata,omera-scan,omera-storage,omera-tagger,omera-clip,omera-comfy}` + `src-tauri/` + Vue 前端 |
| 入口 | `src-tauri/src/main.rs` → `omera_lib::run()`；状态在 `src-tauri/src/lib.rs::AppState` |
| 数据库 | SQLite；仅追加的 `MIGRATIONS: &[&str]`（`crates/omera-storage/src/migrations.rs`），由 `PRAGMA user_version` 驱动 |
| 关键模块 | `omera-scan/src/scanner.rs::Scanner::scan_folder`；`omera-scan/src/pipeline.rs::compute_file_hash`；`src-tauri/src/watcher.rs::LibraryWatcher`；`omera-storage/src/db.rs::Database::search_similar_files`；`omera-clip/src/model.rs::ClipEngine` |
| 许可证 | Apache-2.0（干净） |
| 主要风险 | 无用户/认证模型；无全文搜索；`commands.rs` 有 5,378 行、169 个 Tauri 命令 |

### 2.3 AI-Studio

| 项目 | 内容 |
|---|---|
| 定位 | 图像生成创作工作区（云 API 或本地 ComfyUI/SD WebUI） |
| 技术栈 | Python 3.11 + FastAPI + aiosqlite；React 18 + Tauri 2.6；Rust launcher/desktop-runtime；Docker |
| 规模 | 527 个文件；190 个 `.py`、85 个 `.tsx`、20 个 `.rs`；`backend/tests` 下 91 个文件 |
| 提交 | **493**；3 stars、12 个开放议题（活跃） |
| 结构 | `backend/app/{api,core,runtime,runners,storage,schemas,nodes}`、`frontend/`、`desktop-runtime/`、`launcher/` |
| 入口 | `backend/app/main.py`（FastAPI，1,364 行，88 个端点）；`launcher/src/main.rs`；`frontend/src/main.tsx` |
| 数据库 | SQLite（`backend/app/storage/db.py`；表：projects/assets/runs/tasks/task_events/workflow_events/cache_entries/agent_conversations） |
| 关键模块 | `backend/app/runtime/supervisor.py::ComfySupervisor`；`backend/app/runtime/llama_server/llama_supervisor.py`；`backend/app/runtime/engine_manager.py`；`backend/app/core/task_registry.py::TaskLifecycleRegistry`；`backend/app/core/provider_broker.py::ProviderBroker`；`backend/app/core/session.py`；`desktop-runtime/src/lib.rs::spawn_backend` |
| 部署 | `Dockerfile` + `docker-compose.yml`（同一个 FastAPI 服务在本地或容器中运行） |
| 许可证 | Apache-2.0（完整 `LICENSE`）；GitHub 元数据标为 NOASSERTION（是元数据问题，不是许可证问题） |
| 主要风险 | 单体 `main.py`（1,364 行 / 88 个端点）；业务逻辑紧耦合 ComfyUI/图像生成；无用户模型 |

### 2.4 MediaArchiving

| 项目 | 内容 |
|---|---|
| 定位 | 面向大型媒体库的扫描-评估-规划-报告工作流（阶段 2 破坏性操作未实现） |
| 技术栈 | Rust 2021；`rusqlite`、`blake3`、`clap`、`walkdir`、`kamadak-exif`、`imagesize` |
| 规模 | 3,124 行 Rust；20 个文件；一个集成测试文件 |
| 提交 | **6**；0 stars |
| 结构 | `crates/mediaarchiving_core/{probe,inventory,scan,analysis,plan,policy,report,stage2}.rs` + `crates/mediaarchiving_cli` |
| 入口 | `crates/mediaarchiving_cli/src/main.rs`（`ma scan` / `ma plan` / `ma status`） |
| 数据库 | SQLite（`files`：path 主键、size、mtime、container、width/height/duration、hash） |
| 关键模块 | `probe.rs::sniff`（magic-byte 检测）、`scan.rs::hash_size_collisions`（仅对大小碰撞使用 BLAKE3）、`inventory.rs::size_collisions` |
| 许可证 | `Cargo.toml` 声明 “MIT OR Apache-2.0”，但仓库**没有 LICENSE 文件**，GitHub 元数据也显示无（不补文件则默认保留所有权利） |
| 主要风险 | 阶段 2 只有接口（`stage2.rs` 开头写 “Status: interfaces only”）；无检索或嵌入 |

### 2.5 BerryAI

| 项目 | 内容 |
|---|---|
| 定位 | **DeepSeek Harness（`@deepseek-ai/dsh`）的镜像/轻微修改分支**——编码 agent harness，与本项目领域无关 |
| 技术栈 | TypeScript、Node ≥24、Electron、pnpm workspaces、Cordis 插件框架 |
| 规模 | 20,233 个文件；6,042 个 `.ts`、821 个 `.tsx`；343 MB |
| 提交 | **24,924**，51 位贡献者（全部为上游历史）；默认分支最新提交是一次本地合并（`chore/pin-node-24`） |
| 结构 | `apps/{cli,desktop,desktop-host,web}`、`packages/{llm,jobs,fs,session,storage,sandbox,host,...}`、`python/sdk`、`native/system` |
| 入口 | `apps/cli`、`apps/desktop`（Electron）、`packages/host/webserver` |
| 数据库 | 会话 JSONL + `packages/storage/storage-sqlite` |
| 关键能力 | 提供方中立的 LLM 服务（`packages/llm/llm`）、后台作业（`packages/jobs`）、沙箱文件系统（`packages/fs`） |
| 许可证 | MIT；`THIRD_PARTY_NOTICES.md` 包含 `@anthropic-ai/claude-agent-sdk`（“SEE LICENSE IN README.md”）与一个 MPL-2.0 LibreOffice kit |
| 主要风险 | 领域不匹配；Node/Electron 运行时与 Tauri + Python 冲突；复用意味着引入 20k 个文件与插件框架 |

### 2.6 tcm-retrieval-bench

| 项目 | 内容 |
|---|---|
| 定位 | 面向中医古籍的 “Facet-Bridged Retrieval (FBR)” 研究基准，目标 SIGIR short/resource 论文 |
| 技术栈 | Python 3（大部分为标准库）；`jieba`、可选 `sentence-transformers`、NumPy |
| 规模 | 29 个文件；七个 `.py` 文件；一次提交 |
| 结构 | `benchmark/{build_corpus,build_pool,check_pool_recall,check_terms,metrics,retrievers,run_baselines}.py`；`queries/`、`gold/`、`paper/`、`docs/` |
| 入口 | `python benchmark/run_baselines.py` |
| 存储 | 无数据库；内存 BM25 + NumPy 向量 + `.npy` 缓存；`data/` 被 git 忽略 |
| 关键模块 | `retrievers.py::BM25`、`retrievers.py::VectorRetriever`、`metrics.py::{recall_at_k,ndcg_at_k,mrr}` |
| 许可证 | **无 LICENSE 文件**（默认保留所有权利）；语料源自 MIT 许可的 TCM-Library，但本仓库未声明许可证 |
| 主要风险 | 代码不可复用；只有 56 条查询且标注进行中；无混合融合或重排 |

### 2.7 外部依赖、构建与部署

| 仓库 | 关键外部依赖 | 构建 | 部署 / 分发 |
|---|---|---|---|
| OmniGraph | NestJS、Prisma 6、pgvector、BullMQ、ioredis、React 19、Electron 39、Tauri 2、NAPI-RS、`memory-indexer`、`llm_adapter`、`doc_extractor`、`affine_doc_loader` | pnpm workspaces + Turborepo + Cargo workspace；Node ≥22.12 | `.docker/dev/compose.yml.example`（Postgres/Redis/Mailpit）；GitHub Actions `release-desktop*.yml` 构建 Electron 桌面产物 |
| Omera | `rusqlite`（bundled）、`ort`（ONNX Runtime）、`tokenizers`、`notify`、`tauri 2`、`keyring`、`ureq`、`sha2`、`walkdir` | pnpm + `tauri build` + `cargo`；Rust 1.75+ | GitHub Releases；`mas-release.yml`（Mac App Store）、`signed-update-qualification.yml`、`windows-installer-size.yml` |
| AI-Studio | FastAPI、uvicorn、pydantic、aiosqlite、httpx、Pillow、quickjs-ng、React 18、Tauri 2.6、`ureq`、`windows-sys` | Vite + `tsc` + Cargo；`backend/requirements.txt` | `Dockerfile` + `docker-compose.yml`；launcher 发现 Python 并监督后端（`desktop-runtime`） |
| MediaArchiving | `rusqlite`、`blake3`、`clap`、`walkdir`、`kamadak-exif`、`imagesize`、`rayon` | `cargo build --release` | 单二进制 CLI；无服务器 |
| BerryAI | Cordis、Electron、DeepSeek SDK、`@anthropic-ai/claude-agent-sdk`、LibreOffice kit、tsdown | pnpm + `tsc` + tsdown；Node ≥24.9 | Electron 打包脚本（win/mac）、`package:*` |
| tcm-retrieval-bench | `jieba`、`sentence-transformers`、NumPy | `pip install -r benchmark/requirements.txt` | 研究脚本；无部署产物 |

### 2.8 跨仓库对比

| 维度 | OmniGraph | Omera | AI-Studio | MediaArchiving | BerryAI | tcm |
|---|---|---|---|---|---|---|
| 与临床医学知识智能检索与辅助问答系统桌面技术栈的契合度 | 低（React/Electron） | **高（Tauri 2 + Vue 3）** | 中（Tauri 2 + React + Python） | 低（CLI） | 低（Electron/Node） | 无 |
| 可复用代码量 | 0（被许可证阻挡） | 中（Rust，需要移植） | **中（Rust/Python 基础设施）** | 低 | 0（领域不匹配） | 0（无许可证） |
| 工程成熟度 | 低（13 次提交） | **高（728）** | 中高（493） | 低（6） | 高（上游） | 低（1） |
| 许可证干净度 | **很差（EE + AGPL）** | **好（Apache-2.0）** | **好（Apache-2.0）** | 中（声明/文件不一致） | 好（MIT，含特殊第三方） | **差（无许可证）** |
| 与临床医学知识智能检索与辅助问答系统的领域重叠 | 中（知识库/RAG） | 低中（图像资产） | 低（图像生成） | 低（媒体归档） | 无 | 低（检索评测） |

---

## 3. 经核实的实现矩阵

图例：✅ 完整实现 / 🟡 部分实现 / ⛔ 骨架 / ❌ 未实现或未找到。缩写：
OM=OmniGraph、OMe=Omera、AIS=AI-Studio、MA=MediaArchiving、BA=BerryAI、
TCM=tcm-retrieval-bench。

### 3.1 汇总表

| # | 能力 | OM | OMe | AIS | MA | BA | TCM |
|---|---|---|---|---|---|---|---|
| 1 | 文件扫描 | ❌ | ✅ | 🟡 | ✅ | ❌ | ❌ |
| 2 | 增量索引 | 🟡 | ✅ | ❌ | ✅ | ❌ | ❌ |
| 3 | 指纹与去重 | 🟡 | 🟡 | ✅ | ✅ | ❌ | ❌ |
| 4 | 文档解析 | 🟡 | 🟡 | 🟡 | 🟡 | 🟡 | 🟡 |
| 5 | 嵌入生成 | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ |
| 6 | 向量存储 | ✅ | 🟡 | ❌ | ❌ | ❌ | 🟡 |
| 7 | 全文搜索 | ✅ | ❌ | ❌ | ❌ | ❌ | ✅ |
| 8 | 混合检索 | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| 9 | 重排 | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| 10 | 模型路由 | ✅ | ❌ | ✅ | ❌ | ✅ | ❌ |
| 11 | 本地模型执行 | 🟡 | ✅ | ✅ | ❌ | ❌ | ✅ |
| 12 | 后台任务管理 | ✅ | 🟡 | ✅ | ❌ | ✅ | ❌ |
| 13 | 运行时进程管理 | ❌ | ❌ | ✅ | ❌ | ✅ | ❌ |
| 14 | 认证与授权 | ✅ | ❌ | 🟡 | ❌ | ❌ | ❌ |
| 15 | 多用户数据隔离 | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| 16 | 桌面–服务器通信 | 🟡 | ❌ | ✅ | ❌ | ✅ | ❌ |

### 3.2 按能力的证据

#### 1) 文件扫描

- **Omera ✅：** `crates/omera-scan/src/scanner.rs::Scanner::scan_folder`（第 232 行）；
  递归 `walkdir`、隐藏文件过滤、容器检测；完整的
  `ScanStats{found,added,updated,unchanged,removed}`；测试
  `incremental_scan_skips_unchanged_files`。
- **MediaArchiving ✅：** `crates/mediaarchiving_core/src/scan.rs::scan`；批处理（默认
  2,000）事务写入；`probe.rs::sniff` 从 32 字节 magic 前缀识别容器。
- **AI-Studio 🟡：** 只扫描模型目录（`/api/v1/models/scan`、`app/core/hub_inventory.py`），
  不是用户文档扫描。
- **OmniGraph / BerryAI / tcm ❌：** OmniGraph 在服务端导入文档但没有文件系统遍历器；
  BerryAI 只有 agent 的 `glob/grep` 工具；tcm 导出一个固定语料。

#### 2) 增量索引

- **Omera ✅：** `Scanner::scan_folder` 加载 `db.list_file_fingerprints(folder_id)`，
  跳过 `(size, mtime)` 匹配的文件（scanner.rs:261-290）；`ScanOptions.force` 支持强制
  重建。
- **MediaArchiving ✅：** 将 `(size, mtime)` 与现有清单比较（第 133-145 行），只重新
  探测变化的文件；`Inventory::prune_missing` 处理删除。
- **OmniGraph 🟡：** 在 `packages/backend/native/src/runtime/sql/embedding.sql` 与
  `backend_runtime/embedding/store.rs::claim_projection` 中有增量嵌入投影
  （`embedding_projections.status`、`content_revision`、`descriptor_revision`、
  `recipe_revision`、`next_attempt_at`、租约）；没有文件系统增量扫描。
- **AI-Studio / BerryAI / tcm ❌。**

#### 3) 指纹与去重

- **AI-Studio ✅：** `backend/app/core/content_identity.py::hash_file`（SHA-256，1 MB
  分块）；`managed_asset_identity` 验证内容未变；`app/core/cache.py::compute_content_hash`
  构建节点输出缓存键。
- **MediaArchiving ✅：** `scan.rs::hash_size_collisions`——**只对大小与其他文件碰撞的
  文件计算 BLAKE3**，避免全库哈希遍历；`Inventory::size_collisions` 使用
  `GROUP BY size HAVING COUNT(*) > 1`。
- **Omera 🟡：** `crates/omera-scan/src/pipeline.rs::compute_file_hash`（SHA-256）与
  `files_have_identical_content` 用于 AIGC 流水线清理队列与来源再校验；**没有全库
  去重索引**。
- **OmniGraph 🟡：** `embedding_indexes.fingerprint`（提供方/模型/端点指纹）与
  `content_revision` 保证索引一致；不是文件级去重。
- 其他 ❌。

#### 4) 文档解析

- **OmniGraph 🟡：** `packages/backend/native/src/doc_loader.rs` 通过外部 `doc_extractor`
  crate 解析与分块（`Chunk{index, content}`）；`doc.rs` 使用 `affine_doc_loader` 生成
  Markdown/搜索投影。**关键风险：** `doc_extractor` 与 `affine_doc_loader` 的 crates.io
  许可证元数据为空，且源自 AFFiNE 仓库（MIT + EE 混合）。
- **Omera 🟡：** 仅图像/视频元数据——`crates/omera-metadata/src/{pnginfo,exif,comfyui,novelai,easydiffusion,fooocus,invokeai,sidecar,video}.rs`
  提取提示词/模型/LoRA/采样器；无文本文档解析。
- **AI-Studio 🟡：** `app/core/media_validator.py` 仅校验图像字节与尺寸；无 PDF/Office
  解析。
- **MediaArchiving 🟡：** `probe.rs` 提取容器、尺寸、时长、EXIF 方向/ICC 标志；无正文
  文本提取。
- **BerryAI 🟡：** `packages/document/office-to-pdf` 通过 LibreOffice 转换；无分块或文本
  索引。
- **tcm 🟡：** `build_corpus.py` 从 TCM-Library frontmatter 导出分层 Markdown 与其三层
  标记（原文、古注、现代释义）；不是通用解析器。

#### 5) 嵌入生成

- **OmniGraph ✅：** `packages/backend/server/src/plugins/copilot/embedding/native.ts::NativeEmbeddingService`
  → `BackendRuntimeProvider.embedding*` → Rust `runtime/backend_runtime/embedding/worker.rs`；
  固定 **1024 维**、余弦（`embedding.sql` 有 `CHECK (dimensions = 1024)`）。
- **Omera ✅：** `crates/omera-clip/src/model.rs::ClipEngine`，使用 `ort`（ONNX Runtime）
  加载独立的视觉/文本模型与分词器并输出归一化向量；`crates/omera-tagger` 是 WD14 标签
  模型；模型从 HuggingFace 下载（`src-tauri/src/commands.rs::download_tagger_model`，
  支持镜像）。
- **tcm ✅：** `benchmark/retrievers.py::VectorRetriever`，`sentence-transformers` +
  `BAAI/bge-small-zh-v1.5`，归一化向量，`.npy` 缓存。
- **AI-Studio / MediaArchiving / BerryAI ❌。**

#### 6) 向量存储

- **OmniGraph ✅：** PostgreSQL + pgvector；`embedding_chunks` 写为 `::vector`
  （`embedding/store.rs:281-292`），带索引 generation 切换、租约围栏提交、GC 与按
  workspace 隔离。
- **Omera 🟡：** `file_embeddings(file_id, model_id, dimensions, embedding BLOB)`；
  `db.rs::search_similar_files`（第 2758 行）做**全表扫描并在 Rust 中计算余弦相似度**，
  用 `BinaryHeap` 取 top-K。适合几万张图像，不适合大规模或并发使用。
- **tcm 🟡：** 内存 NumPy 矩阵点积（`retrievers.py::VectorRetriever.search`）；无持久化
  向量存储。
- 其他 ❌。

#### 7) 全文搜索

- **OmniGraph ✅：** `packages/backend/native/src/search_index/` 基于 `memory-indexer`
  （带字段 schema、查询、聚合、排序的内存全文索引），加上基于 generation 的搜索运行时
  `runtime/backend_runtime/search/{generation,runtime,query_runtime}.rs`，带高水位线与
  快照一致性。
- **Omera ❌：** 无 FTS5；搜索是对提示词/模型/采样器做 SQL `LIKE` 拼接
  （`db.rs:908` 起：`json_extract(metadata,'$.prompt') LIKE ?` 等）。
- **tcm ✅：** `retrievers.py::BM25`（k1=1.5、b=0.75；字符二元组或 jieba 分词），纯内存。
- 其他 ❌。

#### 8) 混合检索

- **OmniGraph ✅：** `packages/backend/server/src/plugins/copilot/retrieval/document.ts::search`
  （第 97-232 行）并行运行词法（`searchDocsByKeyword`）与向量（`matchWorkspaceDocCandidates`），
  对向量侧重排，然后用 **RRF（`score = 1/(60+rank)`）**融合，按 `docId:unitId` 去重，
  每篇文档最多三个命中，返回 `retrievalMode: 'hybrid'|'lexical'|'vector'` 与
  `degradedReason`。
- **tcm ❌：** 每个检索器独立评估；无融合。
- 其他 ❌。

#### 9) 重排

- **OmniGraph ✅：** `packages/backend/server/src/plugins/copilot/embedding/rerank.ts::CopilotRerankService.rerank`
  通过 `EMBEDDING_RERANK_RUNTIME` 调用运行时；当分数数量不匹配或出错时**回退到距离排序**
  而不是失败。
- 其他 ❌。

#### 10) 模型路由

- **OmniGraph ✅：** `packages/backend/native/src/llm/route/catalog.rs` 定义
  `RouteOperation{Chat,Structured,Embedding,Rerank,Image,Transcription}` 与 `CatalogSlot`；
  `llm/byok/*` 支持自带密钥；`QuotaPolicy` 区分 system/internal/metered。
- **AI-Studio ✅：** `app/runtime/engine_manager.py`（751 行）管理 `managed_comfyui`、
  `managed_webui`、`fal_ai`、`siliconflow` 与自定义提供方；
  `app/core/provider_broker.py::ProviderBroker` 渲染模板并映射响应；
  `app/core/llm_client.py` 是 **OpenAI 兼容**客户端（内嵌 llama.cpp 与云端提供方）。
- **BerryAI ✅：** `packages/llm/llm` 提供提供方中立的流式服务，带 `llm-deepseek` 与
  `llm-pi-ai` 适配器；`llm-retry` 处理重试。
- 其他 ❌。

#### 11) 本地模型执行

- **AI-Studio ✅：** `app/runtime/llama_server/llama_supervisor.py` 管理内嵌 llama.cpp；
  `runtime/supervisor.py::ComfySupervisor` 管理 ComfyUI；`engine_manager` 区分受管/外部
  引擎，并保证外部引擎的零进程所有权。
- **Omera ✅：** 进程内 ONNX Runtime 推理（CLIP、WD14）；无独立服务。
- **tcm ✅：** 进程内 `sentence-transformers`（PyTorch）。
- **OmniGraph 🟡：** 通过 `llm_runtime` / `llm_adapter` 调用，但在服务端；未找到 Ollama
  或 vLLM 适配器。
- **BerryAI / MediaArchiving ❌。**

#### 12) 后台任务管理

- **AI-Studio ✅：** `app/core/task_registry.py::TaskLifecycleRegistry`（取消事件、更新/
  安装锁）、`app/core/workers.py`、`app/core/task_control.py`；任务状态通过
  `task_store.py` 持久化到 SQLite `tasks`/`task_events`。局限：进程内 asyncio 调度，
  无跨进程队列。
- **OmniGraph ✅：** 嵌入 worker（`embedding/worker.rs`）带租约/重试/GC；服务端
  BullMQ + Redis（`packages/backend/server/package.json` 中的 `bullmq`、`ioredis`）。
- **Omera 🟡：** `spawn_blocking`、线程与取消标志（`AppState` 中的 `clip_cancel`、
  `tagger_cancel`），加 `backup_scheduler.rs`；无通用作业队列或重试语义。
- **BerryAI ✅：** `packages/jobs`（注册表）+ `jobs-local`（进程本地存储、泵）+
  `tool-jobs`（面向模型的读/等待/取消）。
- **MediaArchiving / tcm ❌。**

#### 13) 运行时进程管理

- **AI-Studio ✅：** `launcher/src/backend.rs` 启动/等待/关闭后端；
  `desktop-runtime/src/lib.rs::{spawn_backend, wait_for_backend_ready, shutdown_backend}`；
  `supervisor.rs::ComfySupervisor` 使用 PID 文件、**进程身份校验**
  （`_verify_process_identity`）与自有可执行文件检查；Windows 使用 **Job Objects**
  （`desktop-runtime/Cargo.toml` 中的 `Win32_System_JobObjects`），使父进程退出时子进程
  被回收。
- **BerryAI ✅：** `packages/subprocess`、`apps/desktop/backend-controller.ts`。
- 其他 ❌（Omera 只调用系统 `open`/`explorer` 打开文件/文件夹；不监督依赖进程）。

#### 14) 认证与授权

- **OmniGraph ✅：** AFFiNE 认证与权限——`packages/backend/server/src/core/auth/`、
  `core/permission/{policy,service,permission-map,resource}.ts`；检索结果通过
  `doc.readable(...)` 与 `Doc.Read` 过滤（`retrieval/document.ts::readable`）。
- **AI-Studio 🟡：** 无用户模型；`app/core/session.py` 实现**每次启动的临时令牌**、
  origin 允许列表与敏感前缀检查（防范本地浏览器/其他进程），不是用户认证。
- 其他 ❌。

#### 15) 多用户数据隔离

- **OmniGraph ✅：** 嵌入表（`embedding_workspace_states`、`embedding_indexes`、
  `embedding_sources`、`embedding_projections`、`embedding_chunks`）与检索 ACL 都带
  `workspace_id`；服务端有 workspace 成员关系/权限。
- **Omera ❌：** `crates/omera-domain/src/collaboration.rs` 定义了变更日志与 OCC 结构，
  `engine.rs` 定义了 `DatabaseDialect{SQLite,MySql,Postgres}`，但**没有真正的多用户
  后端**（`db.rs:3659` 的 `dialect()` 总是返回 Sqlite）。
- 其他 ❌。

#### 16) 桌面–服务器通信

- **AI-Studio ✅：** 本地 HTTP（FastAPI）+ SSE（`app/api/creative.py`，`text/event-stream`）
  + WebSocket（`app/main.py::websocket_run_workflow`）；Rust launcher 处理端口探测
  （`launcher/src/port.rs`）、健康检查与令牌传递（`desktop-runtime` 读取 `session-token`）。
- **OmniGraph 🟡：** 服务端 GraphQL + socket.io；Electron 通过 IPC 调用 nbstore
  （`packages/frontend/apps/electron/src/helper/nbstore/`）；Tauri 原型只有七个命令。
- **Omera ❌：** 单进程；169 个 Tauri 命令直接访问 `AppState`；无独立服务。
- **BerryAI ✅：** Electron + `packages/host/webserver` + `apps/desktop/backend-controller.ts`。
- **MediaArchiving / tcm ❌。**

### 3.3 矩阵结论

1. **OmniGraph 是唯一具备完整检索覆盖的仓库**，但每个实现都在 EE 目录中并依赖 AGPL/
   无许可证 crate。其价值在于**设计参考**，而不是代码来源。
2. **Omera 在“文件进入系统”这一段最完整**（扫描/增量/指纹/监视/元数据/ONNX），但没有
   文本理解或检索。
3. **AI-Studio 在“进程与本地服务治理”上最完整**，且许可证干净——唯一可直接复用代码的
   来源。
4. **MediaArchiving 的去重策略**（只对大小碰撞做哈希）与**可恢复扫描**值得在临床医学
   知识智能检索与辅助问答系统的摄取层采用。
5. **没有仓库同时具备文档解析 + 嵌入 + 混合检索 + 多租户**；临床医学知识智能检索与
   辅助问答系统的检索核心必须自建。

---

## 4. 可复用模块评估

评分：耦合度 = 对原应用的依赖（越低越好）；可移植性 = 能否独立抽出（越高越好）；
兼容性 = 与临床医学知识智能检索与辅助问答系统目标架构（Tauri 2 / Vue 3 / Python /
FastAPI / Qdrant）的契合度。

| # | 模块 | 来源 | 功能 | 耦合度 | 可移植性 | 质量 | 兼容性 | 迁移成本 | 建议 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `desktop-runtime` + `launcher` | AI-Studio | 后端启动/健康/优雅关闭/Job Objects/单实例/端口探测 | 低 | **高** | 高（有测试） | **高** | **低** | **复用** |
| 2 | `core/session.py` 本地令牌与 origin 检查 | AI-Studio | 本地服务访问控制 | 低 | 高 | 中高 | **高** | **低** | **复用/适配** |
| 3 | `runtime/supervisor.py` 监督模式 | AI-Studio | PID 所有权、身份校验、日志、状态 | 中（路径/引擎约定） | 中 | 中高 | 高 | 中 | 参考 + 部分复用 |
| 4 | `core/task_registry.py` + `task_store` | AI-Studio | 任务生命周期、取消、持久化事件 | 中 | 中 | 中 | 中 | 中 | 参考（临床医学知识智能检索与辅助问答系统需要可插拔队列） |
| 5 | `provider_broker.py` + `llm_client.py` | AI-Studio | OpenAI 兼容调用、模板化自定义提供方 | 中（图像领域 schema） | 中 | 中 | 中 | 中 | 参考 |
| 6 | `omera-scan` 扫描器 | Omera | 递归扫描、增量、容器检测、统计 | 中（依赖 omera-domain ImageFile） | 中 | **高** | 中（Rust vs Python 核心） | 中高 | 参考 / 用 Python 重写 |
| 7 | `omera-storage` 迁移与仓储 | Omera | 仅追加迁移、事务、分页、索引 | 中（Omera 领域模型） | 中 | 高 | 中 | 中高 | 参考 |
| 8 | `watcher.rs` 变更日志 | Omera | notify + 750 ms 静默期 + 持久化变更日志 + 重试 | 中 | 中 | 高 | 中 | 中高 | 参考 |
| 9 | `omera-clip` / `omera-tagger` | Omera | ONNX 加载、预处理、分词器、HF 下载 | 低（仅领域类型） | 高（作为独立 crate） | 高 | 中（临床医学知识智能检索与辅助问答系统需要文本嵌入，不是 CLIP） | 中 | 参考（若保留 Rust 侧推理则可复用） |
| 10 | `probe.rs` magic-byte 检测 | MediaArchiving | 32 字节签名检测、扩展名不匹配 | 低 | 高 | 中高 | 高 | 低中 | **复用算法**（重写） |
| 11 | `scan.rs` 大小碰撞 + BLAKE3 | MediaArchiving | 只对同大小候选做哈希；可恢复的批写入 | 低 | 高 | 中高 | 高 | 低中 | **复用算法** |
| 12 | `retrieval/document.ts` 混合融合 | OmniGraph | RRF、ACL、降级模式、每文档上限 | 高（NestJS/Prisma/pgvector） | 低 | 高 | 低（TS/服务端） | 高 | **仅参考（不复制）** |
| 13 | `embedding/*` 索引 generation 与租约 | OmniGraph | 索引版本管理、投影状态机、GC | 高 | 低 | 高 | 低 | 高 | 仅参考 |
| 14 | `llm/route` 能力路由 | OmniGraph | 按操作路由模型、BYOK、配额 | 高 | 低 | 中高 | 中（仅概念） | 高 | 仅参考 |
| 15 | AFFiNE 认证/权限 | OmniGraph | 用户、workspace、RBAC | 非常高 | 低 | 高 | 低（EE） | — | **避免** |
| 16 | 提供方中立的 LLM 服务 | BerryAI | 统一调用词汇、适配器、重试 | 高（Cordis 插件系统） | 低 | 高（上游） | 低（Node） | 高 | 仅参考 |
| 17 | 检索指标 | tcm | Recall@k、nDCG@k、MRR | 无 | 高 | 中 | 高 | **低** | **复用算法**（重写） |

### 4.1 应当复用的代码（许可证干净）

**A. AI-Studio 的 `desktop-runtime` + `launcher`（Apache-2.0）**

- 源文件：`desktop-runtime/src/{lib.rs,setup_process.rs,setup_progress.rs,environments.rs,bootstrap.rs}`、
  `launcher/src/{main.rs,backend.rs,port.rs,single_instance.rs,update.rs}`
- 依赖：`ureq`、`serde_json`、`sha2`、`fs2`、Windows `JobObjects`
- 适配：把 `berry-runtime` 的“启动 Berry 后端”泛化为“启动临床医学知识智能检索与辅助
  问答系统 Core sidecar”；把健康契约改为临床医学知识智能检索与辅助问答系统的
  `/health`；把令牌文件名/路径改为临床医学知识智能检索与辅助问答系统的约定；移除环境
  安装/更新逻辑（临床医学知识智能检索与辅助问答系统 v1 不需要）
- 目标：`apps/desktop/src-tauri/crates/runtime`
- 复杂度：**低**（约 700 行可移植代码：`desktop-runtime/src/lib.rs` 中 420 行加
  `launcher` 中 265 行）

**B. AI-Studio 的 `backend/app/core/session.py` 本地访问控制（Apache-2.0）**

- 内容：每次启动写入应用数据目录的随机令牌；origin 允许列表；敏感前缀下非 GET 请求的
  强制检查
- 依赖：FastAPI/Starlette 请求对象
- 适配：把 `SENSITIVE_PREFIXES` 替换为临床医学知识智能检索与辅助问答系统的路由；为令牌
  文件设置显式 Windows ACL；服务器版替换为真实用户认证
- 目标：`services/core/src/indexa/security/local_session.py`
- 复杂度：**低**

### 4.2 应“参考后再重写”的设计（不复制代码）

**C. Omera 的扫描/监视/存储模式**

- 证据：`crates/omera-scan/src/scanner.rs`（增量 + 统计）、`src-tauri/src/watcher.rs`
  （静默期、持久化变更日志、批 512、风暴上限 1024）、
  `crates/omera-storage/src/migrations.rs`（仅追加迁移、`PRAGMA user_version`）
- 为何不复用：业务逻辑在 Rust 中，而临床医学知识智能检索与辅助问答系统的摄取必须与
  Python 解析/分块/嵌入共享事务与作业状态；直接复用会在“Rust 扫描”与“Python 索引”之间
  制造跨语言事务边界
- 做法：用 Python 实现相同语义；如果以后扫描成为瓶颈，在不改变接口的前提下移入 Rust
  sidecar

**D. MediaArchiving 的探测与去重**

- 证据：`probe.rs::sniff`、`scan.rs::hash_size_collisions`、`inventory.rs::size_collisions`
- 做法：临床医学知识智能检索与辅助问答系统的摄取先按大小分组，只对碰撞组计算
  BLAKE3/SHA-256；magic-byte 探测优先于扩展名

**E. OmniGraph 的检索设计（严格净室实现）**

- 证据：`retrieval/document.ts`（RRF k=60、`channels`、每文档最多三个命中、
  `degradedReason`）、`embedding/store.rs`（投影状态机、租约、generation）、`rerank.ts`
  （失败时回退）
- 做法：用 Python 重新实现相同语义；**不复制文件、函数名或注释**；在 `docs/adr/` 中
  记录设计来源与独立实现声明

### 4.3 应避免的模块

| 模块 | 原因 |
|---|---|
| OmniGraph `packages/backend/server/**` | EE 许可证：禁止无订阅的生产使用与再分发 |
| OmniGraph `memory-indexer` / `llm_adapter` / `safefetch` | AGPL-3.0 / 无许可证 |
| OmniGraph Tauri 原型 | 351 行骨架；无法承载产品 |
| BerryAI（全部） | 领域不匹配 + Node/Electron 运行时冲突 |
| tcm（全部） | 无许可证；研究脚本 |
| Omera `commands.rs` | 5,378 行单体，169 个命令；复用会引入其耦合 |
| Omera `cloud_sync` / `cloud_backup` | 与临床医学知识智能检索与辅助问答系统 v1 无关；引入 S3/WebDAV 复杂性 |

---

## 5. 架构差距分析

### 5.1 现有能力 / 需要重构 / 需要从零构建

| 能力领域 | 当前状态 | 临床医学知识智能检索与辅助问答系统结论 |
|---|---|---|
| Tauri 2 桌面外壳 | Omera（生产）、AI-Studio（生产） | **借鉴结构，不借鉴 UI**；临床医学知识智能检索与辅助问答系统使用 Vue 3，Omera 是唯一的 Vue 参考 |
| 本地服务托管 | AI-Studio（Job Objects/健康/关闭/令牌） | **可直接复用**（见 4.1） |
| 文件扫描/增量/监视 | Omera、MediaArchiving | **用 Python 重写**，相同语义 |
| 指纹/去重 | Omera（SHA-256）、MediaArchiving（BLAKE3 + 大小碰撞） | **重写**，采用大小碰撞策略 |
| 文档解析 | 无通用实现（OmniGraph 依赖外部 crate） | **从零构建**：PDF/MD/TXT/DOCX/HTML；OCR 以后 |
| 分块 | 只有 OmniGraph 的 `doc_extractor`（不可用） | **从零构建**：带偏移的 token 感知分块 |
| 嵌入生成 | Omera（CLIP/ONNX）、tcm（bge-small） | **从零构建**：BGE-M3（稠密 + 稀疏）、ONNX Runtime |
| 向量存储 | OmniGraph（pgvector）、Omera（BLOB） | **从零构建**：Qdrant；本地嵌入模式 / 服务器模式 |
| 全文搜索 | OmniGraph（AGPL）、tcm（内存 BM25） | **从零构建**：Qdrant 稀疏或 SQLite FTS5（二选一，见 5.4） |
| 混合检索 | OmniGraph（EE） | **从零实现 RRF** |
| 重排 | OmniGraph（EE） | **从零构建**：BGE-Reranker-v2-M3 ONNX |
| 模型路由 | AI-Studio、BerryAI、OmniGraph | **构建统一的 Provider 接口**，借鉴“按操作路由”概念 |
| 本地模型执行 | AI-Studio（llama.cpp）、Omera（ORT） | **借鉴**；临床医学知识智能检索与辅助问答系统 v1 使用 Ollama + ONNX 嵌入 |
| 后台作业 | AI-Studio（内存）、OmniGraph（BullMQ） | **从零构建**：可插拔作业队列（本地 asyncio / 服务端 Redis） |
| 进程管理 | AI-Studio | **复用** |
| 认证/授权 | 仅 OmniGraph（EE） | **从零构建**（服务器版阶段），但现在就要设计数据模型 |
| 多租户隔离 | 仅 OmniGraph（EE） | **从零构建**，第一张表起就带 `workspace_id` |
| 桌面–服务器通信 | AI-Studio | **借鉴**：localhost + 临时令牌 + SSE/WS |

### 5.2 架构冲突

1. **技术栈冲突：** OmniGraph（React 19 / Electron / NestJS / Postgres）与临床医学知识
   智能检索与辅助问答系统（Vue 3 / Tauri / Python / SQLite）几乎没有交集。复用其代码
   意味着把整个技术栈迁移到 AFFiNE 家族，违背临床医学知识智能检索与辅助问答系统的目标。
2. **语言边界冲突：** Omera 的业务逻辑是 Rust，而临床医学知识智能检索与辅助问答系统的
   检索生态是 Python。复用 Omera 的 Rust 业务层会迫使在 Rust 中重建 LlamaIndex/BGE
   生态，或维护 Rust/Python 双核心。
3. **许可证冲突：** OmniGraph 的 EE 与 AGPL 依赖直接冲突于“商业桌面产品 + 自托管服务器
   版”。
4. **领域耦合冲突：** AI-Studio 的核心模块（`creative_runner`、`workflow_service`、
   `engine_manager`）绑定 ComfyUI 概念；BerryAI 绑定 agent 会话/工具循环。两者都无法整体
   移植。
5. **运行时模型冲突：** BerryAI 要求 Node ≥24 主机；在临床医学知识智能检索与辅助问答
   系统的 Python sidecar 旁再加 Node 会显著增加安装包与启动复杂度。

### 5.3 一份业务逻辑能否同时支撑桌面与服务器？

**结论：现有仓库都没有直接提供，但 AI-Studio 证明了该模式可行；临床医学知识智能检索与
辅助问答系统必须自行实现。**

| 仓库 | 桌面 | 服务器 | 单一业务逻辑？ |
|---|---|---|---|
| OmniGraph | Electron + 本地 nbstore | NestJS + Postgres | **否**（两个存储/两套实现） |
| Omera | Rust + SQLite | 无 | 不适用（无服务器） |
| AI-Studio | 由 launcher 托管的 Python 后端 | Docker 中同一个 FastAPI | **是**（唯一的正面例子） |
| MediaArchiving | CLI | 无 | 不适用 |
| BerryAI | Electron + Node 主机 | 可在 Web 运行 | 是，但属于 Node 生态 |
| tcm | 脚本 | 无 | 不适用 |

**推荐决策：单一 Python 核心服务。**

- 桌面：Tauri 2 外壳 + Vue 3 UI + 由 Rust 外壳监督的 `indexa-core`（FastAPI）sidecar，
  绑定 `127.0.0.1` 并使用临时令牌。
- 服务器：Docker 中相同的 `indexa-core` 镜像，置于反向代理与认证之后。
- 差异只存在于装配层（配置、存储驱动、认证中间件），而不在业务逻辑。
- 数据模型从第一天起携带 `workspace_id`（桌面默认为本地 workspace），避免为服务器版做
  全表迁移。

**成本与风险：** Python sidecar 打包体积、启动延迟、杀毒误报、签名与自动更新是主要桌面
风险（风险 R3）。缓解：**只使用 ONNX Runtime，不引入 PyTorch**；用 PyInstaller/Nuitka
产出单目录 sidecar，并作为安装包的一部分签名。

### 5.4 关键存储与检索权衡

1. **SQLite 是唯一事实来源；Qdrant 是可重建索引。**
   - 文档、chunk、作业、设置与 workspace 元数据都在 SQLite。
   - Qdrant 只存向量与最小过滤字段，可通过 `embedding_model_fingerprint` 重建。
   - 这防止 Qdrant 变成不可恢复的系统记录。
2. **必须尽早决定全文搜索的位置：**
   - 方案 A：Qdrant 稀疏向量（BGE-M3 稀疏输出），与稠密向量同址，天然支持混合搜索。
   - 方案 B：SQLite FTS5（或 Tantivy sidecar）做 BM25，再与稠密检索融合。
   - 推荐：**默认 A**（与目标技术栈一致，少一个引擎），**B 作为离线/低资源回退**。不要
     同时维护两者。
3. **向量存储部署：** 首个桌面版本使用 Qdrant 本地模式或轻量 sidecar；服务器版使用
   Qdrant 服务器。通过 `VectorStore` 端口隔离，使业务代码永不依赖 qdrant-client 细节。

### 5.5 现有仓库的技术债教训

| 债务 | 证据 | 对临床医学知识智能检索与辅助问答系统的警示 |
|---|---|---|
| 单体入口 | AI-Studio `backend/app/main.py`，1,364 行 / 88 个端点 | 从一开始就拆分路由 |
| 上帝模块 | Omera `src-tauri/src/commands.rs`，5,378 行 / 169 个命令 | 按领域拆分 Tauri 命令；外壳保持轻薄 |
| 虚假的可移植抽象 | Omera `DatabaseDialect` 只有 SQLite 实现 | 要么实现两个后端，要么不引入该枚举 |
| 冻结的上游 | OmniGraph 13 次提交，AFFiNE 快照 | 不要 fork 大型上游；只借鉴设计 |
| 许可证混合 | OmniGraph EE+AGPL；MediaArchiving 声明/文件不一致 | 在 CI 中加依赖许可证门禁 |
| 没有评测基线 | 除 tcm 外都没有检索质量指标 | 在 M1 建立 Recall@k / nDCG 基线 |

### 5.6 缺失的关键抽象（临床医学知识智能检索与辅助问答系统必须构建）

1. `Document` / `Chunk` / `Provenance`：统一的文档模型，带源路径、修订、偏移与解析器
   版本。
2. `VectorStore` 端口：`upsert/delete/search/filter_by_workspace`，有本地与服务器实现。
3. `EmbeddingModel` / `Reranker` 接口：`model_id`、维度、归一化与**指纹**（用于索引
   版本管理）。
4. `JobQueue` 端口：本地 asyncio 实现；服务端 Redis/Celery 实现。
5. `MetadataRepository`：同一接口下的 SQLite 与 PostgreSQL 实现。
6. `ProviderRegistry`：LLM/嵌入/重排的能力与健康检查。
7. `WorkspaceScope`：贯穿每次查询与写入的租户上下文（桌面默认为单租户）。

---

## 6. 推荐迁移策略

### 6.1 原则

1. **创建新仓库；不 fork 任何现有仓库。**
2. **代码复用仅限于 Apache-2.0 基础设施模块**（AI-Studio），并保留版权声明与 NOTICE。
3. **设计借鉴一律意味着净室重写**，并在 ADR 中记录来源。
4. **不复制** EE/AGPL/无许可证代码；不复制领域耦合模块。
5. 按**能力**迁移，而不是按仓库迁移。

### 6.2 分阶段计划

#### 阶段 0：仓库与合规基线（1 周）

- 创建 `indexa` 仓库（本目录）并初始化 monorepo 骨架。
- 增加依赖许可证门禁：Rust `cargo-deny`、Python `pip-licenses`、Node
  `license-checker`；阻止 AGPL/SSPL/无许可证依赖进入运行时。
- 编写 `docs/adr/0001-architecture.md` 记录“单一 Python 核心 + Tauri 外壳”决策及备选
  方案。
- 产出 `THIRD_PARTY_NOTICES` 生成脚本。

#### 阶段 1：桌面运行时骨架（2 周）

| 项目 | 内容 |
|---|---|
| 来源 | AI-Studio `desktop-runtime`、`launcher` |
| 文件 | `desktop-runtime/src/lib.rs`、`launcher/src/{backend,port,single_instance}.rs` |
| 依赖 | `ureq`、`serde_json`、`sha2`、`fs2`、`windows-sys`（JobObjects） |
| 修改 | 泛化后端可执行文件/参数；健康契约改为 `/health`；令牌路径变为临床医学知识智能检索与辅助问答系统约定；移除安装/更新逻辑 |
| 目标 | `apps/desktop/src-tauri/crates/runtime` |
| 复杂度 | 低 |

同时实现 `local_session.py`（改自 AI-Studio `session.py`），位于
`services/core/src/indexa/security/`。

**验收：** Tauri 启动 → 启动 Python sidecar → 令牌握手 → 健康检查 → 窗口关闭后无孤儿
进程（Windows Job Object 生效）。

#### 阶段 2：摄取垂直切片（3–4 周）

| 项目 | 内容 |
|---|---|
| 参考 | Omera `scanner.rs`、`watcher.rs`、`migrations.rs`；MediaArchiving `probe.rs`、`scan.rs` |
| 实现 | Python：目录扫描、`(size, mtime)` 增量、BLAKE3/SHA-256（大小碰撞策略）、magic-byte 探测、变更日志、可恢复批处理 |
| 目标 | `services/core/src/indexa/ingest/` |
| 复杂度 | 中 |

**验收：** 10k 文件的首次与第二次扫描；删除/重命名/内容变化被正确反映；被中断的扫描
可恢复；识别重复。

#### 阶段 3：解析与分块（3 周）

- 从零构建：PDF（pypdf/pdfplumber）、Markdown/TXT、DOCX（python-docx）、HTML；统一的
  `Document`/`Chunk`/`Provenance`。
- 分块：token 感知（tiktoken），保留页码/偏移；解析器版本存入元数据。
- 目标：`services/core/src/indexa/ingest/parsers/`、`chunking/`。
- 复杂度：中高。

#### 阶段 4：检索核心（4–5 周）

| 项目 | 内容 |
|---|---|
| 参考 | OmniGraph `retrieval/document.ts`（RRF/ACL/降级）、`embedding/store.rs`（索引 generation）、`rerank.ts`（回退）；tcm `metrics.py` |
| 实现 | BGE-M3（ONNX，稠密 + 稀疏）→ Qdrant；RRF 融合；BGE-Reranker-v2-M3（ONNX，可选开关）；`VectorStore`/`EmbeddingModel`/`Reranker` 端口 |
| 目标 | `services/core/src/indexa/retrieval/` |
| 复杂度 | **高** |

**验收：** 在 50–100 条查询的内部集合上建立 Recall@10 / nDCG@10 基线；索引重建可复现；
模型指纹变化触发全量重建。

#### 阶段 5：提供方与本地模型（2–3 周）

- `ProviderRegistry`：Ollama（本地）、vLLM/OpenAI 兼容、云 API；分别为嵌入/重排/对话
  注册。
- 参考 AI-Studio `llm_client.py` 的 OpenAI 兼容处理；不要复制其图像领域 schema。
- 目标：`services/core/src/indexa/providers/`。
- 复杂度：中。

#### 阶段 6：服务器版（以后）

- 复用同一个 `services/core` 镜像；增加 PostgreSQL 仓储实现、认证中间件、workspace 管理
  与 Qdrant 服务器模式。
- 只在装配层切换；不改变业务逻辑。
- 复杂度：高（阶段 0 的 `workspace_id` 与端口抽象可降低难度）。

### 6.3 模块级迁移清单

| 模块 | 来源 | 源路径 | 依赖 | 修改 | 目标 | 复杂度 |
|---|---|---|---|---|---|---|
| 进程生命周期 | AI-Studio | `desktop-runtime/src/*.rs`、`launcher/src/{backend,port,single_instance}.rs` | ureq、serde_json、sha2、fs2、windows-sys | 泛化后端/健康契约/路径 | `apps/desktop/src-tauri/crates/runtime` | 低 |
| 本地访问控制 | AI-Studio | `backend/app/core/session.py` | FastAPI/Starlette | 路由前缀、令牌存储、Windows ACL | `services/core/src/indexa/security/` | 低 |
| 监督模式 | AI-Studio | `backend/app/runtime/supervisor.py` | psutil/subprocess | 移除 ComfyUI 特定内容 | 参考 | 中 |
| 任务注册表 | AI-Studio | `backend/app/core/task_registry.py`、`storage/task_store.py` | aiosqlite | 改为 JobQueue 端口 | 参考 | 中 |
| 提供方调用 | AI-Studio | `backend/app/core/llm_client.py`、`provider_broker.py` | httpx | 移除图像 schema | 参考 | 中 |
| 扫描语义 | Omera | `crates/omera-scan/src/scanner.rs` | walkdir、rusqlite | 用 Python 重写 | `services/core/src/indexa/ingest/` | 中 |
| 监视日志 | Omera | `src-tauri/src/watcher.rs` | notify | 重写；持久化到 SQLite | `ingest/watcher.py` | 中高 |
| SQLite 迁移 | Omera | `crates/omera-storage/src/migrations.rs` | rusqlite | 使用 Alembic 或自定义运行器 | `storage/sqlite/` | 中 |
| ONNX 推理 | Omera | `crates/omera-clip/src/{model,preprocess,tokenizer}.rs` | ort、tokenizers | 参考；临床医学知识智能检索与辅助问答系统使用 Python onnxruntime | 参考 | 中 |
| Magic-byte 探测 | MediaArchiving | `probe.rs::sniff` | 无 | 用 Python 重写 | `ingest/probe.py` | 低 |
| 去重策略 | MediaArchiving | `scan.rs::hash_size_collisions` | blake3 | 重写；SQL 分组 | `ingest/dedup.py` | 低中 |
| 混合检索 | OmniGraph | `retrieval/document.ts` | — | **不复制**；净室实现 | `retrieval/hybrid.py` | 高 |
| 索引 generation | OmniGraph | `embedding/store.rs`、`embedding.sql` | — | 不复制；重写状态机 | `retrieval/index_version.py` | 中高 |
| 检索指标 | tcm | `metrics.py` | 无 | 重写（简单算法） | `tests/eval/metrics.py` | 低 |

### 6.4 明确否决的整仓路径

- ❌ 在 OmniGraph 之上重建临床医学知识智能检索与辅助问答系统：技术栈、许可证与领域都
  不匹配，且其 Tauri 侧只是原型。
- ❌ 把 Omera 的 Rust 业务层移入临床医学知识智能检索与辅助问答系统：会迫使检索核心
  用 Rust，并破坏 Python 生态。
- ❌ 采用 BerryAI 的插件框架：在 Tauri + Python sidecar 之上再叠加 Node 运行时，会使
  安装包大小与启动复杂度不可接受。
- ❌ 先做桌面、以后再重写服务器：这正是 OmniGraph 的双实现陷阱。

---

## 7. 提议的临床医学知识智能检索与辅助问答系统 Monorepo 结构

原则：**一个服务、一份业务逻辑、薄桌面外壳、无微服务、无过早抽象。**

```text
indexa/
├── apps/
│   ├── desktop/                        # Tauri 2 + Vue 3 desktop app
│   │   ├── src/                        # Vue 3 UI (library, search, reading, settings)
│   │   ├── src-tauri/
│   │   │   ├── src/                    # window, commands, updates, tray
│   │   │   └── crates/runtime/         # reused AI-Studio process lifecycle
│   │   └── package.json
│   └── web/                            # optional future web client (shared packages/ui)
│
├── services/
│   └── core/                           # the only business logic (FastAPI)
│       ├── src/indexa/
│       │   ├── api/                    # routes: library/search/chat/settings/health
│       │   ├── domain/                 # Document/Chunk/Provenance/Workspace entities
│       │   ├── ports/                  # VectorStore/MetadataRepository/JobQueue/Provider protocols
│       │   ├── storage/
│       │   │   ├── sqlite/             # local repositories + migrations
│       │   │   └── postgres/           # Server Edition (later)
│       │   ├── ingest/                 # scan/probe/parse/chunk/fingerprint/watcher
│       │   ├── retrieval/              # embed/index/hybrid/rerank/versioning
│       │   ├── providers/              # ollama/vllm/openai-compatible/onnx
│       │   ├── jobs/                   # local asyncio queue + worker
│       │   └── security/               # local token/origin; future auth
│       ├── tests/
│       │   ├── unit/
│       │   ├── integration/
│       │   └── eval/                   # retrieval quality baselines (Recall/nDCG/MRR)
│       └── pyproject.toml
│
├── packages/
│   ├── ui/                             # shared Vue components and design tokens
│   ├── contracts/                      # OpenAPI spec + generated TS client
│   └── config/                         # shared tsconfig/eslint/prettier
│
├── deploy/
│   ├── desktop/                        # sidecar packaging (PyInstaller), installers, signing
│   └── server/                         # Dockerfile, compose, reverse-proxy examples
│
├── docs/
│   ├── adr/                            # architecture decision records (including design provenance)
│   ├── architecture.md
│   └── licenses/                       # third-party notices and license policy
│
├── scripts/                            # dev scripts (client generation, license checks)
├── Makefile                            # or justfile: dev/test/build/package
└── README.md
```

### 7.1 说明与反模式

**保留：**
- `services/core` 是唯一业务逻辑；桌面与服务器共享它。
- `apps/desktop/src-tauri` 保持轻薄：只负责窗口、进程、更新与操作系统集成。
- `ports/` 只定义跨边界接口（存储、向量、队列、模型）；不做过早的领域抽象层。

**不要：**
- ❌ 把 `services/ingest` 或 `services/retrieval` 拆成微服务。
- ❌ 建跨语言的 `packages/domain` DTO 层；用 OpenAPI 表达契约。
- ❌ 建庞大的 `crates/` 家园；Rust 留在 `apps/desktop/src-tauri/crates/runtime`（仅当
  性能需要时再加 `crates/scanner`）。
- ❌ 现在就引入消息队列中间件；`jobs/` 从进程内实现开始。

### 7.2 应尽早冻结的契约

1. `GET /health` → `{status, version, capabilities}`
2. `POST /v1/library/roots`、`POST /v1/library/scan`（异步作业）、`GET /v1/jobs/{id}`
3. `POST /v1/search` → `{hits:[{chunk_id, doc_id, title, excerpt, score, channels, locator}], mode, degraded_reason}`
4. `POST /v1/chat`（带引用的 SSE 流）
5. `GET /v1/index/status` → `{state, model_fingerprint, indexed, pending, failed}`

---

## 8. 风险登记（前十项）

严重度与可能性按高/中/低评级；按严重度 × 可能性排序。

| # | 风险 | 类型 | 严重度 | 可能性 | 影响 | 缓解措施 |
|---|---|---|---|---|---|---|
| R1 | **OmniGraph 许可证污染**：EE 目录 + AGPL `memory-indexer`/`llm_adapter` + 无许可证 `safefetch` | 法律/许可 | **严重** | **高** | 产品无法商业化或必须开源；尽职调查失败 | 不复制代码；CI 许可证门禁；ADR 记录净室来源；只做设计阅读 |
| R2 | **桌面/服务器双实现漂移** | 架构 | 高 | 高 | 维护成本翻倍；功能分叉 | 单一 Python 核心；桌面只托管它；`workspace_id` 前置；端口抽象 |
| R3 | **Python sidecar 打包/分发**：体积、启动、杀毒误报、签名/更新 | 工程 | 高 | 中高 | 桌面体验差；安装失败率高 | 只用 ONNX（不用 PyTorch）；PyInstaller 单目录；签名与公证；预热与健康检查 |
| R4 | **文档解析覆盖不足**（PDF 版面、扫描件、Office 变体） | 产品 | 中高 | 高 | 导入失败；核心价值受损 | 建解析金标准集；分阶段支持格式；OCR 以后放在接口后；失败可见可重试 |
| R5 | **没有检索质量基线；凭直觉调优** | 产品/工程 | 中高 | 高 | 无法判断迭代是否有帮助 | 在 M1 建立 50–100 条查询的评测集，含 Recall@10/nDCG@10/MRR；在 CI 中运行 |
| R6 | **本地 Qdrant 复杂性**（嵌入模式限制、并发/进程管理） | 工程 | 中高 | 中高 | 安装包复杂；崩溃恢复困难 | `VectorStore` 端口隔离；MVP 用本地模式或 sidecar；保留 SQLite FTS5 + 暴力回退 |
| R7 | **没有认证/多租户模型；服务器版返工** | 架构/安全 | 高 | 中 | 数据暴露；迁移昂贵 | 每张表都带 `workspace_id`；统一 API 边界作用域；预留认证中间件 |
| R8 | **复用代码的领域耦合**（Omera/AI-Studio） | 维护 | 中 | 高 | 难以跟进上游；隐藏回归 | 只复用基础设施；用适配器隔离；保留 NOTICE；用自己的测试覆盖 |
| R9 | **模型权重许可/分发**（BGE-M3、BGE-Reranker、ONNX 构建） | 法律/许可 | 中 | 中 | 再分发限制；企业合规问题 | 选择时逐一核对权重许可证；记录来源与哈希；提供用户主动下载 |
| R10 | **低估现有仓库成熟度**（OmniGraph 13 次提交、MediaArchiving 6 次、tcm 1 次） | 决策 | 中 | 中高 | 复用的东西无法维护 | 按提交/测试/CI/议题活跃度判断；本报告已标注成熟度 |

其他观察（关注，不属于前十）：
- AI-Studio 的单体 `main.py` 与 Omera 的 `commands.rs` 是复用会一并带来的隐藏债务。
- MediaArchiving 的 `Cargo.toml` 声明 MIT/Apache-2.0 但没有 LICENSE 文件；复用前补上。
- tcm 没有许可证；复制其代码不被允许。

---

## 9. 推荐的首个里程碑（M1）

### 9.1 目标

**交付最小的端到端切片：“导入文件夹 → 解析与分块 → 混合检索 → 带引用的回答”**，验证
架构而不是堆积功能。

建议周期：**6–8 周**（1–2 名全职工程师）。

### 9.2 范围内

1. **桌面外壳与 sidecar**
   - Tauri 2 + Vue 3 外壳。
   - Rust 侧复用 AI-Studio `desktop-runtime` 语义：spawn / health / shutdown / single
     instance / Job Objects。
   - Python sidecar 绑定 `127.0.0.1` 的随机端口并使用每次启动的令牌；前端通过令牌调用。
2. **导入与索引**
   - 选择文件夹 → 扫描 → `(size, mtime)` 增量 → 大小碰撞后用 BLAKE3 去重。
   - 格式：`.md`、`.txt`、`.pdf`（文本型）、`.docx`。
   - 分块：token 感知，保留页码/偏移。
3. **检索**
   - BGE-M3（ONNX）稠密 + 稀疏 → Qdrant（本地模式）。
   - RRF 混合融合；重排开关（默认关闭；启用时使用 BGE-Reranker-v2-M3 ONNX）。
   - 返回 `mode` 与 `degraded_reason`。
4. **UI**
   - 文库视图（文件、索引进度、失败原因）。
   - 搜索视图（结果、高亮片段、来源导航）。
   - 问答视图（流式、逐项引用）。
5. **可观测性与质量**
   - `/health`、`/v1/index/status`、结构化日志。
   - 在 50 条内部查询上建立 Recall@10 / nDCG@10 基线。

### 9.3 范围外

- 多用户、权限、服务器版。
- OCR、图像/音频/视频理解。
- 云同步、WebDAV/S3。
- 插件系统、MCP、agent 工具循环。
- 移动端。

### 9.4 验收标准（可测量）

| 项目 | 标准 |
|---|---|
| 进程生命周期 | 窗口关闭后 5 s 内 sidecar 退出；任务管理器无残留；第二次启动聚焦已有窗口 |
| 增量扫描 | 10k 文件第二次扫描 ≤首次的 10%；新增/删除/重命名/内容变化均正确 |
| 去重 | 同大小 + 不同内容不误报；不同路径的相同内容被检测到 |
| 解析 | 每种格式 20 个样本，成功率 ≥95%；失败原因可见 |
| 检索 | 50 条查询上 Recall@10 ≥0.75（由团队设定基线）；P95 延迟 ≤800 ms（本地，100k chunk） |
| 引用 | 每个回答至少有一条可点击引用指向原始片段 |
| 恢复 | 被中断的索引在重启后继续；删除 Qdrant 后可从 SQLite 完整重建 |

### 9.5 M1 开始前需要确定的关键决策

1. 全文搜索位置：Qdrant 稀疏（推荐）还是 SQLite FTS5。
2. 嵌入推理：ONNX Runtime（推荐）还是 Ollama 托管 BGE-M3。
3. 分块策略：固定 token + 重叠，还是结构优先（标题/段落）。
4. Qdrant 形态：嵌入模式还是独立 sidecar 进程。

---

## 10. 最终结论

### 10.1 临床医学知识智能检索与辅助问答系统是否应为新仓库并进行选择性迁移？

**是。临床医学知识智能检索与辅助问答系统应作为新仓库构建，仅进行模块级、许可证干净的
选择性复用。**

理由（按权重）：

1. **技术栈不匹配：** 没有仓库同时满足 Tauri 2 + Vue 3 + Python/FastAPI + Qdrant/
   BGE-M3。
2. **许可证阻碍：** OmniGraph 是唯一完整的 RAG 实现，但受 EE + AGPL 约束；复用会污染
   产品。
3. **领域不匹配：** Omera 是图像资产管理，AI-Studio 是图像生成，BerryAI 是编码 agent，
   MediaArchiving 是媒体归档 CLI，tcm 是研究脚本。
4. **架构陷阱：** 基于任何现有仓库构建临床医学知识智能检索与辅助问答系统，都会把它绑定
   到该仓库的存储模型、进程模型或 UI 框架，成本高于重写。

### 10.2 应优先复用的模块（按顺序）

**第一批（直接复用代码，Apache-2.0，1–2 周可交付）**

1. **AI-Studio `desktop-runtime` + `launcher`**——托管 Python sidecar 的进程生命周期
   （spawn/健康/关闭/单实例/Windows Job Objects）。
2. **AI-Studio `backend/app/core/session.py`**——每次启动令牌 + origin 允许列表，
   适配为临床医学知识智能检索与辅助问答系统的安全中间件。

**第二批（借鉴设计并重写，2–4 周）**

3. **Omera `omera-scan` + `watcher.rs` + `migrations.rs`**——增量扫描、持久化变更日志、
   仅追加迁移。
4. **MediaArchiving `probe.rs` + `scan.rs`**——magic-byte 探测与“大小碰撞后再哈希”去重。
5. **Omera `omera-clip` / `omera-tagger`**——ONNX 模型加载、预处理与 HuggingFace 下载/
   镜像工程（用 Python onnxruntime 重写）。

**第三批（仅设计参考；不复制）**

6. **OmniGraph `retrieval/document.ts`**——RRF 融合、ACL 过滤、降级模式、每文档上限。
7. **OmniGraph `embedding/store.rs` + `embedding.sql`**——索引 generation、投影状态机、
   租约与 GC。
8. **OmniGraph `rerank.ts`**——重排失败时的回退行为。
9. **tcm `metrics.py`**——Recall@k / nDCG@k / MRR 评测约定。

### 10.3 给决策者的一句话

> 临床医学知识智能检索与辅助问答系统不应继承任何现有仓库的代码库；它应继承
> **AI-Studio 的进程治理**、**Omera 的文件摄取模式**与 **MediaArchiving 的去重策略**，
> 同时把 **OmniGraph 的检索设计**作为对照——并用干净的 Python/Rust 重建检索核心。

---

## 附录 A：证据索引（关键文件）

### OmniGraph

- `LICENSE`（MIT + EE 拆分）、`packages/backend/server/LICENSE`（AFFiNE EE 全文）
- `deny.toml`（AGPL 例外：`llm_adapter`、`memory-indexer`、`path-ext`）
- `packages/backend/server/src/plugins/copilot/retrieval/document.ts`（RRF、ACL、降级）
- `packages/backend/server/src/plugins/copilot/embedding/{native.ts,rerank.ts}`
- `packages/backend/native/src/runtime/sql/embedding.sql`（pgvector 1024 维、投影状态机）
- `packages/backend/native/src/runtime/backend_runtime/embedding/{store,worker,index}.rs`
- `packages/backend/native/src/search_index/mod.rs`（`memory-indexer`）
- `packages/backend/native/src/llm/route/catalog.rs`（路由能力）
- `packages/frontend/apps/tauri/src-tauri/src/{commands.rs,storage.rs}`（351 行原型）
- `packages/backend/server/src/core/{auth,permission}/`

### Omera

- `crates/omera-scan/src/scanner.rs`（`Scanner::scan_folder`、`ScanStats`）
- `crates/omera-scan/src/pipeline.rs`（`compute_file_hash`、`files_have_identical_content`）
- `src-tauri/src/watcher.rs`（`LibraryWatcher`、750 ms 静默期、批 512）
- `crates/omera-storage/src/{migrations.rs,db.rs,engine.rs}`
- `crates/omera-storage/src/db.rs:2758`（`search_similar_files`，暴力余弦）
- `crates/omera-clip/src/model.rs`（`ClipEngine`，ONNX）
- `crates/omera-tagger/src/{tagger.rs,tags.rs}`
- `src-tauri/src/lib.rs::AppState`（取消标志、worker 状态）

### AI-Studio

- `desktop-runtime/src/lib.rs::{spawn_backend,wait_for_backend_ready,shutdown_backend}`
- `launcher/src/{backend.rs,port.rs,single_instance.rs}`
- `backend/app/core/session.py`（令牌 + origin 允许列表）
- `backend/app/runtime/supervisor.py::ComfySupervisor`（PID 身份校验）
- `backend/app/runtime/engine_manager.py`（引擎连接管理）
- `backend/app/core/{task_registry.py,provider_broker.py,llm_client.py,content_identity.py}`
- `backend/app/storage/db.py`（SQLite schema）
- `Dockerfile`、`docker-compose.yml`

### MediaArchiving

- `crates/mediaarchiving_core/src/probe.rs::sniff`
- `crates/mediaarchiving_core/src/scan.rs::{scan,hash_size_collisions}`
- `crates/mediaarchiving_core/src/inventory.rs`（SQLite schema、`size_collisions`）
- `crates/mediaarchiving_core/src/stage2.rs`（“interfaces only”）

### BerryAI

- `README.md`（DeepSeek Harness）
- `packages/llm/llm/README.md`（提供方中立服务）
- `packages/jobs/README.md`
- `apps/desktop/package.json`（Electron）
- `THIRD_PARTY_NOTICES.md`

### tcm-retrieval-bench

- `benchmark/retrievers.py::{BM25,VectorRetriever}`
- `benchmark/metrics.py::{recall_at_k,ndcg_at_k,mrr}`
- `benchmark/build_corpus.py`
- `README.md`（阶段状态、语料来源）

## 附录 B：许可证核实表

| 对象 | 声明 | 实际结论 | 可复用性 |
|---|---|---|---|
| OmniGraph 根 | MIT | 根为 MIT，但 backend/native 是 EE | 仅非 EE 部分；本报告不建议复用 |
| OmniGraph 后端 | AFFiNE EE | 生产需要订阅；禁止再分发 | ❌ |
| `memory-indexer` | 无 crates.io 字段；`deny.toml` 按 AGPL-3.0-or-later 处理 | 高风险 | ❌ |
| `llm_adapter` | AGPL-3.0（GitHub） | 强著佐权 | ❌ |
| `safefetch` | 无许可证 | 默认保留所有权利 | ❌ |
| `doc_extractor` / `affine_doc_loader` | 无 crates.io 字段；源自 AFFiNE | 不明确 | ❌ |
| Omera | Apache-2.0 | 干净 | ✅（保留 NOTICE） |
| AI-Studio | Apache-2.0（GitHub NOASSERTION 是元数据问题） | 干净 | ✅（保留 NOTICE） |
| MediaArchiving | Cargo 声明 MIT OR Apache-2.0 | 仓库无 LICENSE 文件 | ⚠️ 复用前补上文件 |
| BerryAI | MIT | 干净，但含特殊第三方（Claude Agent SDK / MPL-2.0） | ⚠️ 与临床医学知识智能检索与辅助问答系统无关 |
| tcm-retrieval-bench | 无 | 保留所有权利 | ❌ |

---

*本报告是对截至 2026-11-29 的 GitHub HEAD 的静态审计。未运行被审计代码，未覆盖未推送
的本地修改。*
