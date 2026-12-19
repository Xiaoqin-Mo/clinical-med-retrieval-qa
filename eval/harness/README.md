# `indexa-eval`

由 [ADR-011](../../docs/adr/0011-evaluation-baseline.md) 描述的评测工具。它定义指标、
生成合成语料、校验金标准文件并写出基线报告。

```powershell
uv run python -m indexa_eval validate
uv run python -m indexa_eval public --check
uv run python -m indexa_eval agreement --citation-a first.jsonl --citation-b second.jsonl
uv run python -m indexa_eval generate
```

`validate` 按清单摘要检查每个已提交文件，核对每个金标准片段与其文档，并检查切分
是否符合 60/40 分层。它读取 `gold.py` 中 `GOLD_VERSION` 指定的金标准版本——`v2`，
即合成标注加上公开 Markdown 标注
（[ADR-016](../../docs/adr/0016-gold-versioning-public-annotations.md)）。
`public` 根据 `eval/corpus/v1/public/SOURCES.json` 重新生成公开条目。
`agreement` 计算双标注样本的 Cohen's κ，低于 ADR-011 §3.3 目标时失败。
`generate` 使用种子 `20261203` 重写合成切片；它写出 gold `v1`，绝不触碰 `v2`。

评测工具可以导入产品。产品绝不能导入评测工具（ADR-011 §6.2），因此它是工作区成员，
但不是 `indexa` 的依赖。它仅使用标准库，并被排除在桌面 sidecar 之外。
