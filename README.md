# 临床医学知识智能检索与辅助问答系统

**本地优先的高品质 AI 知识工作台。**

临床医学知识智能检索与辅助问答系统为你的自有文档建立索引，通过混合检索在文档间查找证据，并给出带引用的回答——优先在你的本机运行，同时规划了自托管服务器版本。

> **状态：工程基础（G3 已完成）。** 所有实现前的决策均已记录并接受。当前代码包括数据模型——schema v1、迁移、schema 审计、知识库隔离金丝雀测试——本地 HTTP API、监督 Python 核心的 Tauri 外壳，以及带 50 篇文档语料（合成与公开切片）的评测工具。功能开发从 G4 开始。

## 文档

- [仓库审计 — 2026-11-29](docs/indexa-repo-audit-2026-11-29.md)：
  对 OmniGraph、Omera、AI-Studio、MediaArchiving、BerryAI 与
  tcm-retrieval-bench 的复用评估。
- [架构评审 — 2026-11-29](docs/architecture-review-2026-11-29.md)：
  对产品架构方向的可行性评审，深入评审知识库隔离、文件标识与版本管理，
  以及 Claim–Evidence 模型。
- [工程流程](docs/engineering-process.md)：G0–G5 关卡、决策记录、质量预算和
  发布/回滚规则。
- [架构决策](docs/adr/README.md)：已接受的 ADR 及其状态。
- [Schema v1](docs/schema-v1.md)：数据模型、每条约束强制保证的内容，以及仍然
  延后的内容。
- [API v1](docs/api-v1.md)：外壳如何启动核心、认证与错误封装以及各路由。
  契约本身位于 [`openapi/indexa-v1.json`](openapi/indexa-v1.json)。
- [桌面监督](docs/desktop-supervision.md)：Tauri 外壳与 Python 核心之间的启动
  契约，以及重启和清理保证。
- [评测](docs/eval/annotation-guide.md)：CIT-2/3/4 标注规范、
  [基线策略](docs/eval/baselines/README.md)、
  [G4 之后的实验计划](docs/eval/experiment-plan.md)及其
  [议题草案](docs/eval/experiment-issues.md)、
  [公开切片来源](docs/eval/public-slice.md)和
  [私有切片流程](docs/eval/private-slice.md)。
- [MVP 范围](docs/mvp-scope.md)：MVP-0/1/2 边界、退出标准与延后能力；
  [G4 议题草案](docs/g4-issues.md)把垂直切片拆解为具体议题。
- [参与贡献](CONTRIBUTING.md)：中文优先的文档、主干开发和提交约定。

## 开发

需要 Python 3.12 和 [uv](https://docs.astral.sh/uv/)。

```powershell
uv sync --locked
uv run pytest
```

测试套件包括 schema 审计、知识库隔离金丝雀测试、SQL 边界检查、API 请求守卫、
OpenAPI 漂移检查以及评测指标夹具。CI 运行相同的命令。

评测工具位于 `eval/harness`，作为工作区成员存在。它只使用标准库，且永远不会被
产品导入（ADR-011 §6.2）：

```powershell
uv run python -m indexa_eval validate
uv run python -m indexa_eval fingerprint
```

`validate` 按清单摘要检查每个已提交文件，并核对每个金标准片段与其文档和引文哈希。
已提交语料包含 30 篇合成文档和 20 篇公开文档；在私有切片补齐清单之前，`score`
拒绝发布基线。

要运行本地 API，或在修改路由后重新生成已提交的契约：

```powershell
$env:INDEXA_API_TOKEN = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
$env:INDEXA_DB_PATH = "$PWD\indexa.db"
uv run python -m indexa.api
```

```powershell
uv run python tools/export_openapi.py
```

参见 [API v1](docs/api-v1.md)。

桌面外壳使用 Rust，需要 Rust 工具链（1.85 或更高）：

```powershell
cd src-tauri
cargo test --workspace
```

外壳与核心之间的启动契约见[桌面监督](docs/desktop-supervision.md)。

## 许可证

本项目基于 [Apache License, Version 2.0](LICENSE) 授权。署名信息见 [NOTICE](NOTICE)。

复制到本仓库或基于其改编的第三方组件记录在
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 作者

由 [BerryUIKI](https://berryuiki.com/) 创建。项目概览与研究笔记：
[berryuiki.com/en/research/indexa/](https://berryuiki.com/en/research/indexa/)。
