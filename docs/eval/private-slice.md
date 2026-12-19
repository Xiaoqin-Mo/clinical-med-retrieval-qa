# 私有切片

由产品负责人选定的十篇真实文档，行为像用户自己的硬盘。它们是唯一能暴露语料特有幻觉
的切片：合成文档有干净的 span，公开文档有干净的版面；两者都无法预测某人实际工作的
文件夹（ADR-011 §1.1）。

内容绝不进入仓库。清单只记录每个文件一个加盐 SHA-256 和一个短的盐标识。别无其他。

## 放在哪里

```text
eval/private/              # 被 git 忽略，绝不提交
  <date>/
    report.pdf
    notes.md
    ...
  languages.json           # 文件名 -> "en" | "zh" | "mixed"
```

```powershell
$env:USERPROFILE\indexa-eval\salt.txt    # 仓库之外，绝不提交
```

评测工具拒绝位于仓库内的盐路径。已提交的盐会让摘要可对照文档字典验证，从而破坏意义。

## 生成盐

在负责人机器上执行一次：

```powershell
python -c "import secrets, pathlib; d = pathlib.Path.home() / 'indexa-eval'; d.mkdir(exist_ok=True); (d / 'salt.txt').write_text(secrets.token_hex(32), encoding='utf-8')"
```

把盐备份到负责人存放密钥的地方。没有它，清单无法重新验证；有了它和文档，摘要可以精确
复现。

## 选择文档

- 10 个文件，PDF、Markdown 或纯文本，匹配 MVP-0 解析器（ADR-009）。
- 偏好混合类型：一份长报告、一份短备忘、一个表格密集的 PDF、一个文本扫描或有问题的
  文件、一份双语文档。切片在不均匀时最有用。
- **v1 的语言分布：7 篇中文、3 篇混合、0 篇英文。** 加上已提交的合成与公开切片，60 篇
  文档恰好为 24 篇中文、30 篇英文、6 篇混合——ADR-011 §1.1 的 40/50/10 目标。如果负责人
  的真实文档无法匹配，在基线报告中记录实际配比与原因，而不是悄悄偏离目标。
- 私有切片对 v1 必须全部为 PDF：其他切片提供 25 篇 PDF 中的 15 篇，以及全部 25 篇
  Markdown 与 10 篇 TXT。
- 除负责人自用外不含任何机密：文档只做哈希、不上传，但会被本地流水线读取。

## 描述切片

在文档旁写出语言映射：

```json
{
  "annual-report-2024.pdf": "zh",
  "meeting-notes.md": "en",
  "bilingual-policy.pdf": "mixed"
}
```

然后描述切片：

```powershell
uv run python -m indexa_eval private --dir "$env:USERPROFILE\indexa-eval\private\2026-12-03" --salt-file "$env:USERPROFILE\indexa-eval\salt.txt" --languages eval/private/languages.json
```

命令打印它描述了多少篇文档，并更新 `eval/corpus/v1/MANIFEST.json`，条目形如：

```json
{
  "document_id": "priv-01",
  "slice": "private",
  "format": "pdf",
  "language": "zh",
  "sha256": "<salted digest>",
  "salt_id": "3f9c0a1b2d4e",
  "generated_by": "indexa_eval private"
}
```

注意缺失的内容：没有路径、没有文件名、没有标题、没有大小。文档 ID 按位置分配
（`priv-01` … `priv-10`），仅为那次运行按文件名顺序分配。

该命令：

- 拒绝短于 16 字节的盐；
- 拒绝把路径写入私有文档的清单；
- 当切片不是十篇文档时给出提示；
- 替换早期私有条目，而不是追加重复项。

## 检查副本

把切片移到另一台机器之后，或对清单有任何疑问时：

```powershell
uv run python -m indexa_eval private --dir "$env:USERPROFILE\indexa-eval\private\2026-12-03" --salt-file "$env:USERPROFILE\indexa-eval\salt.txt" --languages eval/private/languages.json --check
```

如果摘要或盐 ID 与清单不匹配，它以非零退出。文件变化就是语料变化：诚实的回应是语料 `v2`，
而不是悄悄编辑清单。

## 报告

报告绝不指名私有文档。`python -m indexa_eval score` 只报告聚合结果，清单也不携带可
泄露的内容。请保持如此：如果报告需要说“那篇扫描版 PDF 解析失败”，就说“有一篇私有
文档解析失败”并注明数量。

## 更新切片

十篇文档足以捕捉严重的幻觉，但不足以模拟真实硬盘（ADR-011 开放问题 3）。替换切片是
语料版本变化：新日期目录、新的加盐摘要以及 `v2` 清单。旧条目随旧清单一起消失；旧内容
的任何部分都未曾存储。
