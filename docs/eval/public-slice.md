# 公开切片

二十篇可再分发的真实文档：十篇英文政府与标准出版物，其中五篇是带图表和表格的 PDF，
以及五篇中文技术书籍章节。它们为语料提供真实散文、真实版面和真实中文文本，而带种子的
合成切片做不到这一点。

权威列表是 [`eval/corpus/v1/public/SOURCES.json`](../../eval/corpus/v1/public/SOURCES.json)。
每个条目记录标题、来源 URL、许可证、语言、格式，以及已提交精确字节的 SHA-256。

## 组成

| 来源 | 文档数 | 格式 | 语言 | 许可证 |
|---|---|---|---|---|
| IETF RFC 9110，HTTP Semantics | 1 | PDF | en | IETF Trust Legal Provisions (BCP 78) |
| NIST IR 7298r3 与 SP 800-61r3 / 800-207 / 800-63B-4 | 4 | PDF | en | 美国公有领域（17 U.S.C. §105） |
| CDC *Morbidity and Mortality Weekly Report*，第 73–74 卷 | 10 | PDF | en | 美国公有领域（17 U.S.C. §105） |
| *The Rust Programming Language* 中文译本（rust-lang-cn/book-cn） | 5 | Markdown | zh | Apache License 2.0 |

合计：15 篇 PDF、5 篇 Markdown；15 篇英文、5 篇中文。与合成切片一起，语料现在有 50 篇
文档：25 篇 Markdown、10 篇 TXT、15 篇 PDF。私有切片补齐剩余 10 篇文档，且必须全部为
PDF 才能达到 25 篇 PDF 的目标。

## 为什么选这些来源

- **可再分发。** 每个许可证都允许未经修改的再发布，或带署名的再发布。这里没有受第三方
  著作权保护的商业文档。
- **可提取文本。** 每个 PDF 都用 `pdftotext` 检查过；没有扫描件。最小的有 2,511 个词，
  最大的有 59,338 个词，页数在 4–129 之间。
- **URL 稳定。** `SOURCES.json` 中的来源 URL 无需会话即可解析到同一文档，也没有会改变
  内容的重定向链。
- **形态各异。** RFC 9110 是 114 页密集散文；NIST 出版物有图和编号章节；MMWR 各期有
  表格与带框提示；中文章节是带代码块的 Markdown。

## 做了哪些修改

五篇中文 Markdown 文件原本都以 `##` 章节标题开头，因为该书把章标题放在单独的目录中。
已将首个标题提升为 `#`，使每个文件都是格式良好的文档。公开文件中没有做其他修改；PDF
与下载内容逐字节相同。

该修改记录在每个来源条目的 `licence` 字段中。在 Apache-2.0 下这是允许的；署名保留在
来源 URL 处。

## 保持诚实

`SOURCES.json` 既是记录也是锁文件：

```powershell
uv run python -m indexa_eval public --check
```

如果某个已提交文件的哈希不再与 `SOURCES.json` 或清单中的值一致，命令失败。
`python -m indexa_eval validate` 还会按清单检查每个已提交文件的摘要，因此手工编辑的
文档无法悄悄通过。

当文档被替换或新增来源时，编辑 `SOURCES.json`，运行 `python -m indexa_eval public`，
并把文件和清单一起提交。公开文档变化就是语料变化；如果语料已冻结为 `v1`，那就意味着
`v2`。

## 金标准 span

五篇 Markdown 章节携带金标准 span：25 条 claim 与 10 条查询（gold `v2`，
[ADR-016](../adr/0016-gold-versioning-public-annotations.md)）。每条查询都指名这些章节中
的一个 span，五条聚合查询各自需要两篇章节，因此公开切片现在对中文散文的召回与引用准确率
有贡献。

十五篇 PDF 则没有。金标准 span 是指向文档提取文本的字符范围及其子串哈希，而在
[ADR-009](../adr/0009-parsing-stack.md) 的解析技术栈于 G4 运行之前，PDF 没有已提交的
提取文本。它们的标注将落在 gold `v3`；在那之前它们只作为语料内容和检索干扰项存在。

## 语言配比

加入本切片后，语料为 50 篇文档中 17 篇中文、30 篇英文、3 篇混合：34% / 60% / 6%。
ADR-011 §1.1 的目标是 40% / 50% / 10%。

剩余差距可以完全在私有切片中补齐。十篇私有文档按**7 篇中文、3 篇混合、0 篇英文**分布，
恰好得到 60 篇中的 24 / 30 / 6，即目标。私有切片流程记录了这一建议；负责人可以选择
其他分布，此时偏差及其原因应写入基线报告。
