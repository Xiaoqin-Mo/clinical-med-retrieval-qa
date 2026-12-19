# 第三方声明

临床医学知识智能检索与辅助问答系统基于 Apache License, Version 2.0 授权
（见 [LICENSE](LICENSE)）。

本文件记录复制到本仓库或基于其改编的第三方组件。它不覆盖构建时解析的依赖；那些
依赖由包管理器跟踪，并在 CI 中检查。

## 复用的源码

_暂无。_

## 评测语料

评测语料的公开切片（ADR-011）包含第三方文档。其来源、许可证与精确哈希记录在
[`eval/corpus/v1/public/SOURCES.json`](eval/corpus/v1/public/SOURCES.json)。本仓库的
Apache-2.0 许可证不会对这些文档重新授权。

| 来源 | 文件 | 许可证 |
|---|---|---|
| [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.pdf)，IETF | `rfc9110-http-semantics.pdf` | IETF Trust Legal Provisions (BCP 78)：允许未经修改的复制 |
| [NIST IR 7298r3](https://nvlpubs.nist.gov/nistpubs/ir/2019/NIST.IR.7298r3.pdf)、[SP 800-61r3](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r3.pdf)、[SP 800-207](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-207.pdf)、[SP 800-63B-4](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-63B-4.pdf) | 四个 PDF | 美国公有领域（17 U.S.C. §105）；NIST 希望获得署名 |
| [CDC *Morbidity and Mortality Weekly Report*](https://www.cdc.gov/mmwr/)，第 73–74 卷 | 十个 PDF | 美国公有领域（17 U.S.C. §105） |
| [rust-lang-cn/book-cn](https://github.com/rust-lang-cn/book-cn)，*The Rust Programming Language* 中文译本 | 五章 Markdown | Apache License 2.0；仅将首个标题从 `##` 提升为 `#`，其余未改 |

## 记录复用的源码

- 上游项目与仓库 URL
- 源文件路径以及提交或版本
- 上游许可证
- 包含改编代码的本地文件
- 修改内容摘要
