# 为临床医学知识智能检索与辅助问答系统做贡献

## 语言

项目文档与界面文案**优先使用中文**：

- 文档、设计说明与 README
- 界面文案、代码注释与提交说明
- 议题报告、讨论与评审意见
- 架构决策记录（ADR）

代码标识符、API 字段、环境变量、文件名与协议值保持 ASCII / 英文，以便工具链与
跨语言贡献者使用。即使改动很小，也请保持一致。

## 主干开发

临床医学知识智能检索与辅助问答系统采用主干开发。

- **`main` 是唯一长期分支，且必须保持可发布。**
- 直接把小而完整的变更提交到 `main`。当变更需要隔离时，使用短期分支，并在一到
  两天内合并。
- 不创建长期的 `develop`、`release` 或按功能划分的分支。
- 不落地半成品行为。未完成的工作放在功能开关之后，或不合并。
- 保持 `main` 常绿。变更落地前 CI 必须通过；若被破坏，立即向前修复或回滚。
- 合并前先 rebase。不要把长期分支合并回 `main`。
- 从 `main` 上的标签发布。

## 提交信息

使用 [Conventional Commits](https://www.conventionalcommits.org/)，祈使语气：

```text
feat(ingest): detect file moves by native file id
fix(retrieval): apply knowledge base scope to vector queries
docs(adr): record citation anchor decision
refactor(storage): extract sqlite repository
test(isolation): add cross-kb canary suite
chore(deps): update qdrant client
```

主题保持在 72 个字符以内。正文解释**为什么**，而不是做了什么。

## Pull Request

- 每个 pull request 聚焦一个变更；拆分无关工作。
- 描述问题、方案以及用于验证的证据。
- 当变更实现某项架构决策时，引用对应的 ADR。
- 对短期分支执行 squash merge，让 `main` 保持线性、可读的历史。

## 架构决策记录

架构决策以编号 Markdown 文件记录在 `docs/adr/` 中：

```text
docs/adr/0001-single-core-architecture.md
docs/adr/0002-knowledge-base-isolation.md
```

每条 ADR 说明背景、决策、考虑过的替代方案与后果。被取代的 ADR 会保留并标记为已
取代，而不是删除。

## 代码质量

- 格式化工具与 linter 在 CI 中强制执行；不要绕过它们合并。
- 新行为需要测试。缺陷修复要包含回归测试。
- 公开接口与数据模型需有中文文档。
- 安全敏感变更（隔离、认证、文件处理、模型提供方）需要显式评审说明，描述所考虑
  的威胁。

## 许可证

参与贡献即表示你同意你的贡献按 Apache License, Version 2.0 授权
（见 [LICENSE](LICENSE)）。
