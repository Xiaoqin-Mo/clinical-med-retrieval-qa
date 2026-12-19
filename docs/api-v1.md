# API v1

- **状态：** 已于 2026-12-03 在 `main` 上实现
- **契约：** [`openapi/indexa-v1.json`](../openapi/indexa-v1.json)
- **决策：** [ADR-015](adr/0015-local-service-boundary.md)
- **关卡：** G3 工程基础

Python 核心在回环套接字上提供 JSON API。Tauri 外壳调用它；渲染器从不直接调用。同一批
路由之后将由评测工具调用，再以后由服务器版调用。

## 运行

进程只从环境变量读取配置，别无其他：

| 变量 | 必需 | 含义 |
|---|---|---|
| `INDEXA_API_TOKEN` | 是 | 本次启动的 bearer 令牌。至少 32 个字符。 |
| `INDEXA_DB_PATH` | 是 | SQLite 文件路径。不存在时创建并迁移。 |
| `INDEXA_API_HOST` | 否 | 回环主机。默认 `127.0.0.1`。 |
| `INDEXA_API_PORT` | 否 | 端口。默认 `0`，表示由操作系统分配。 |
| `INDEXA_SHUTDOWN_ON_STDIN` | 否 | 为 `1` 时，stdin 关闭后立即干净退出。外壳会设置它；手动启动的进程不应设置。 |

```powershell
$env:INDEXA_API_TOKEN = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
$env:INDEXA_DB_PATH = "$PWD\indexa.db"
uv run python -m indexa.api
```

在数据库完成迁移与审计、准备好提供服务后，它会打印一行：

```text
INDEXA_API_READY port=51234
```

## 调用

每个请求都需要 bearer 令牌，健康检查也不例外：

```powershell
curl.exe -H "Authorization: Bearer $env:INDEXA_API_TOKEN" "http://127.0.0.1:51234/v1/health"
```

守卫按以下顺序因任一原因拒绝请求：

| 条件 | 状态码 | `type` |
|---|---|---|
| 对端不是回环地址 | 403 | `urn:indexa:problem:non-local-caller` |
| `Host` 不是 `127.0.0.1`、`localhost` 或 `::1` | 403 | `urn:indexa:problem:unexpected-host` |
| 请求携带 `Origin` | 403 | `urn:indexa:problem:browser-origin` |
| 令牌缺失或错误 | 401 | `urn:indexa:problem:unauthorized` |

`Origin` 规则不是装饰：它正是令牌能留在渲染器之外的原因。见 ADR-015。

## 错误

每个错误——包括框架本来会自行渲染的校验失败——都是 RFC 9457 problem 文档：

```json
{
  "type": "urn:indexa:problem:knowledge-base-not-found",
  "title": "Knowledge Base not found",
  "status": 404,
  "detail": "No Knowledge Base with that id exists in this installation.",
  "instance": "/v1/knowledge-bases/nope"
}
```

基于 `type` 分支。`instance` 回显调用方发送的路径；`detail` 绝不指名调用方尚未指名的
任何东西，因此缺失行与作用域之外的行不可区分（ADR-002 不变量 I8）。

## 路由

| 方法 | 路径 | 返回 |
|---|---|---|
| GET | `/v1/health` | `status`、应用 `version`、`schema_version` |
| GET | `/v1/knowledge-bases` | 知识库分页列表 |
| GET | `/v1/knowledge-bases/{kb_id}` | 单个知识库 |
| GET | `/v1/knowledge-bases/{kb_id}/sources` | Source 分页列表，可选 `state` 过滤 |
| GET | `/v1/knowledge-bases/{kb_id}/sources/{source_id}` | 单个 Source 及其当前位置 |
| GET | `/v1/knowledge-bases/{kb_id}/documents` | Document 分页列表，可选 `source_id` 过滤 |
| GET | `/v1/knowledge-bases/{kb_id}/documents/{document_id}` | 单个 Document |
| GET | `/v1/knowledge-bases/{kb_id}/evidence/{evidence_span_id}` | 解析到文本的锚点 |
| POST | `/v1/knowledge-bases/{kb_id}/imports` | 导入或重扫文件/文件夹；返回 `ImportReport` |

列表端点接受 `limit`（1–200，默认 50）与 `offset`，返回
`{"items", "total", "limit", "offset"}`。

时间戳为 UTC 的 RFC 3339 格式。数据库存储纪元毫秒；这是存储细节。

## 解析引用

`GET /v1/knowledge-bases/{kb_id}/evidence/{evidence_span_id}` 是 ADR-006 与 CIT-1 关卡
背后的原语。它返回切出的引文、哈希算法，以及引文是否仍然匹配：

```json
{
  "evidence_span_id": "…",
  "status": "ok",
  "invalid_reason": null,
  "quote": "the exact text the anchor names",
  "quote_hash": "…",
  "hash_algo": "sha256",
  "char_start": 120,
  "char_end": 152,
  "extraction_id": "…",
  "content_version_id": "…",
  "document_id": "…",
  "source_id": "…",
  "offset_encoding_version": "unicode-code-point-v1",
  "page_start": null,
  "page_end": null,
  "section_path": null
}
```

偏移是 Unicode 码点，不是字节，也不是 UTF-16 码元。被篡改的 extraction 返回
`status: "invalid"`、`invalid_reason: "quote-hash-mismatch"` 以及锚点现在指向的切片——
绝不重定向到更新的文本。落到 extraction 之外的 span 返回
`invalid_reason: "span-out-of-range"` 与 `quote: null`。

## 导入与重扫

`POST /v1/knowledge-bases/{kb_id}/imports` 是标识链的写入路径（ADR-004、ADR-005）：

```json
{
  "path": "C:\\Users\\me\\Documents\\notes",
  "storage_mode": "managed",
  "keep_snapshot": false
}
```

`path` 必须是常规文件或目录的绝对路径；链接与 junction 被拒绝，树内发现的链接、junction
与特殊文件会被跳过并计数，绝不跟随。`storage_mode`（`managed` 或 `linked`）与
`keep_snapshot`（仅链接模式）应用于该调用创建的 Source；已有 Source 保持创建时的模式。

再次对同一文件夹调用该端点就是手动重扫。大小与修改时间都与当前观测匹配的文件视为未
变化，不会重新哈希；任何差异都会哈希。变化的文件获得新的 `ContentVersion` 并保留旧的；
重命名或移动保留 Source ID 并把旧位置关闭为历史；消失的文件关闭其位置并将 Source 设为
`missing`，同时保留其版本。同一知识库内的相同文件重用已存储字节（`content_blobs`，每个
知识库每个哈希一份副本）；任何哈希查询都绝不跨越知识库。

```json
{
  "path": "C:\\Users\\me\\Documents\\notes",
  "storage_mode": "managed",
  "scanned": 12,
  "created": 10,
  "moved": 1,
  "updated": 1,
  "unchanged": 0,
  "deduplicated": 2,
  "missing": 0,
  "skipped": 1,
  "failed": 0,
  "errors": [],
  "warnings": []
}
```

`errors` 与 `warnings` 列出 `{"path", "reason"}` 条目——例如 `unreadable`、
`file-changed-during-hash`、`symlink`、`ambiguous-move`——使失败的文件可见，而不是
让导入致命失败。缺失或属于其他知识库的知识库在检查路径之前就返回相同的 404；不可用的
路径返回 400，`type` 为 `urn:indexa:problem:invalid-import-path`。

新 Source 初始状态为 `registered`；解析与索引是下一个里程碑（议题 #15、#16）。受管
字节与链接快照位于数据库旁的 `blobs/<kb_id>/<hash[:2]>/<hash>`（快照以 `.gz` 结尾）。

## 修改契约

文档从应用生成并提交。修改路由后：

```powershell
uv run python tools/export_openapi.py
uv run pytest tests/test_openapi.py
```

当已提交文件与代码不一致时测试失败，因此契约变更不可能没有 diff。

在 `/v1` 内规则仅为增量：新路由、可选查询参数、新响应字段。删除字段、改变类型或改变
操作含义需要 `/v2`。

## 尚未包含的内容

- 导入/重扫之外的写入路由：创建与删除知识库、管理 Source 将随各自的议题到来。
- 搜索与回答端点。它们需要 G4 的检索流水线。
- 按 principal 的授权。桌面只有一个 principal（ADR-012）；令牌不携带任何作用域。

## 参考资料

- [ADR-015：本地服务边界与 HTTP API v1](adr/0015-local-service-boundary.md)
- [ADR-002：知识库元数据隔离](adr/0002-kb-metadata-isolation.md)
- [ADR-006：引用锚点与版本管理](adr/0006-citation-anchors.md)
- [Schema v1](schema-v1.md)
