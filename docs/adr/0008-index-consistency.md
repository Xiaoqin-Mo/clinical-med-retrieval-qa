# ADR-008: SQLite 与 Qdrant 之间的索引一致性

- **状态：** 已接受（2026-12-01 批准）
- **日期：** 2026-12-01
- **议题：** [#4](https://github.com/BerryUIKI/Indexa/issues/4)
- **相关：** ADR-002（元数据隔离）、ADR-003（向量隔离）、ADR-006（引用锚点）

## 背景

SQLite 是文档、版本、extraction、chunk、作业与配置的事实来源。Qdrant 是用于检索的
派生索引。两个存储无法共享事务，因此任何改变可搜索状态的写入，在 SQLite 提交与
Qdrant 写入之间都存在崩溃窗口。

交接文档要求索引在可行时保持幂等、后台处理能经受重启、被中断的导入可恢复。如果没有
显式协议，可能出现以下失败：

- SQLite 提交了新的 chunk，但 Qdrant 从未收到它：搜索悄悄漏掉内容。
- Qdrant 收到了 point，但 SQLite 从未记录它：孤立 point 一直存在到重建。
- 重试以不同 ID 写入同一个 point：出现重复或过期结果。
- 新的索引 generation 在查询仍读取旧 generation 时构建：结果不一致。
- Qdrant 从与 SQLite 不同时间的备份恢复：引用与向量不一致。

## 决策

采用 **SQLite 中的事务性 outbox**、**确定性的 Qdrant point ID** 与**对账（reconciliation）**
作为一致性协议。

### 事实来源

1. SQLite 是可搜索状态的唯一事实来源。
2. Qdrant 是派生的、可重建的；它从不作为事实来源备份。
3. 搜索结果只有在解析到活跃 `IndexGeneration` 中的 SQLite chunk 时才有效。

### Outbox

每个创建、更新或删除可搜索 chunk 的事务同时写入 `index_outbox`。

```sql
CREATE TABLE index_outbox (
  id            INTEGER PRIMARY KEY,
  kb_id         TEXT NOT NULL,
  generation_id TEXT NOT NULL,
  op            TEXT NOT NULL CHECK (op IN ('upsert', 'delete', 'drop_collection')),
  chunk_id      TEXT,
  payload_hash  TEXT,
  state         TEXT NOT NULL CHECK (state IN ('pending', 'leased', 'applied', 'dead')),
  attempts      INTEGER NOT NULL DEFAULT 0,
  available_at  INTEGER NOT NULL,
  lease_owner   TEXT,
  lease_until   INTEGER,
  created_at    INTEGER NOT NULL,
  applied_at    INTEGER
) STRICT;

CREATE INDEX index_outbox_pending
  ON index_outbox (state, available_at, id);
```

规则：

1. outbox 行与元数据或 chunk 变更在**同一个 SQLite 事务**中插入。
2. `kb_id` 是必填的；worker 在应用前校验它（ADR-002）。
3. `op = 'upsert'` 携带 `chunk_id` 与 `payload_hash`；`op = 'delete'` 携带
   `chunk_id`；`op = 'drop_collection'` 携带 `generation_id` 且不带 `chunk_id`。
4. outbox 在被应用前仅追加；不通过编辑它来改变含义。

### 确定性的 point ID

Qdrant point ID 按如下方式计算：

```text
point_id = uuid5(namespace = generation_id, name = chunk_id)
```

结果：

- 重放 `upsert` 写入同一个 point，而不是重复 point。
- 若 point 已不存在，重放 `delete` 是无操作。
- 对账可以直接从 SQLite 计算期望的 point ID，无需读取 Qdrant。

### Worker 协议

1. 在一个简短的 SQLite 写事务中认领一批：
   对 `available_at <= now` 的 pending 行按 `id` 排序执行 `SELECT`，然后将其 `UPDATE`
   为 `leased`，记录 owner 与 `lease_until`。
2. 对每一行应用到 Qdrant：
   - `upsert`：写入带 payload 与向量的 point；payload 包含 `kb_id`、`generation_id`、
     `doc_id`、`chunk_id` 与 `payload_hash`。
   - `delete`：按确定性 point ID 删除。
   - `drop_collection`：若 collection 存在则删除。
3. 成功后，在单独的 SQLite 事务中将该行标记为 `applied` 并写入 `applied_at`。
4. 失败时递增 `attempts`，计算指数退避的 `available_at`，并将行恢复为 `pending`。
   达到配置的重试上限后，将其移至 `dead` 并在索引状态中显示。
5. 租约过期后另一个 worker 可以重新认领该行。由于应用是幂等的，重复工作是安全的。
6. 在 Qdrant 写入之后、标记 `applied` 之前崩溃会导致重放；确定性 ID 使重放无害。

### 对账

对账是安全网，而不是主路径。

1. 在 SQLite 中维护活跃 generation 指针。
2. 在启动时以及定期，将 SQLite 中活跃 generation 的期望 chunk 与 Qdrant 比较：
   - 轻量检查：计数加上排序后 `chunk_id` 的滚动校验和；
   - 完整检查：分页滚动遍历 Qdrant point。
3. 将缺失的 chunk 作为 `upsert` outbox 行入队。
4. 可选的：在宽限期之后删除 SQLite 中已不存在的 point。
5. 对账绝不切换活跃 generation；它只修复当前活跃的 generation。

### 索引 generation

1. 重建会创建新的 `IndexGeneration` 并为它入队所有 chunk。
2. worker 填充新 generation，同时旧 generation 保持活跃。
3. 验证后，在 SQLite 中原子切换活跃指针。
4. 旧 generation 为回滚而保留，仅在保留窗口结束后移除。
5. 查询只读取活跃 generation；outbox 行携带各自的 generation。

### 备份与恢复

1. 只备份 SQLite 与 blob。
2. 恢复时，将所有 generation 标记为脏，并在提供搜索之前运行对账或重建。
3. Qdrant 快照是可选的运维辅助，绝不是恢复用的事实来源。

### 可观测性

按知识库与 generation 暴露：

- outbox 深度、最老的 pending 时长、重试次数、死信数量
- 索引状态（`pending`、`indexing`、`ready`、`degraded`）
- 对账结果（缺失、孤立、已修复）

## 理由

- outbox 使 SQLite 提交成为唯一的决策点；Qdrant 最终收敛。
- 确定性 ID 让重试与崩溃恢复无需协调即可幂等。
- 对账修复由崩溃、手动操作或 Qdrant 丢失造成的漂移。
- generation 允许在不干扰活跃搜索的情况下重建和更换模型。
- 该协议适用于 Qdrant 本地模式与服务器模式，也适用于未来的 PostgreSQL 元数据存储。

## 考虑过的替代方案

**带重试的同步双写。** 请求依次写 SQLite 与 Qdrant。否决：两次写入之间崩溃会丢失
索引更新，而重试无法区分漏写与重复写。

**以 Qdrant 为事实来源。** 否决：向量不包含文档结构、版本、claim 或引用，Qdrant 也
无法充当元数据存储。

**每次启动都重建索引。** 否决：对大文库太慢，而且在可以通过对账修复漂移时并不必要。

**分布式事务或两阶段提交。** 否决：Qdrant 不支持，且对本地优先产品而言运维复杂度
不成比例。

## 后果

### 正面

- 崩溃恢复定义明确且可测试。
- 重试幂等；重复 point 不会累积。
- Qdrant 丢失可从 SQLite 恢复。
- 索引重建按 generation 隔离且可逆。
- outbox 保留单知识库隔离。

### 负面

- 搜索相对于最新的 SQLite 提交是最终一致的；UI 必须显示索引状态。
- outbox 为每次 chunk 变更增加一次写入，并需要清理。
- 对账有成本；必须调度并限制范围。
- 死信行需要用户可见的恢复路径。

## 验证

Spike S7 必须证明：

1. 在 SQLite 提交之后、Qdrant 写入之前杀死进程；重启后该 point 恰好被应用一次。
2. 在 Qdrant 写入之后、标记 `applied` 之前杀死进程；重启后的重放是幂等的。
3. 在批处理中途杀死；已完成的行保持 applied，pending 行继续处理，且不缺失任何 point。
4. 删除 Qdrant 数据目录；从 SQLite 重建并获得相同的 point 集合。
5. 让租约过期，确认另一个 worker 重新认领该行且不产生重复效果。
6. 强制连续失败，确认该行到达 `dead` 且状态可见。
7. 验证活跃 generation 指针绝不暴露尚未构建完成的 generation。

## 不变量

| ID | 不变量 |
|---|---|
| S1 | 可搜索 chunk 在对其做任何 Qdrant 写入之前已在 SQLite 提交 |
| S2 | 每个 outbox 行都携带 `kb_id` 与 `generation_id` |
| S3 | point ID 是确定性的：`uuid5(generation_id, chunk_id)` |
| S4 | 重放任何 outbox 操作都是幂等的 |
| S5 | 查询只读取活跃 generation |
| S6 | 仅凭 SQLite 即可从 Qdrant 丢失中恢复 |
| S7 | 孤立 point 可检测且可修复 |
| S8 | 死信行可见且可操作 |

## 未决问题

1. 批大小、租约时长与退避参数需要从 S7 测量中得出默认值。
2. 对账应在每次启动时运行，还是按计划运行并在非正常关闭后运行？
3. `applied` 之后的 outbox 保留窗口是多久？
4. 死信行应如何在 UI 中呈现和重试？
5. Qdrant 本地模式在进程被杀后能否干净恢复，还是需要重建？（S7。）

## 批准

由产品负责人指示，作为约定的 G2 序列（#4 → S7）的一部分，于 2026-12-01 批准。
