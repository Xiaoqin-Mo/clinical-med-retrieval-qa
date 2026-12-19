# ADR-003: 向量索引隔离

- **状态：** 已接受（2026-12-01 批准）
- **日期：** 2026-12-01
- **议题：** [#1](https://github.com/BerryUIKI/Indexa/issues/1)
- **相关：** ADR-002（元数据隔离）、ADR-008（索引一致性）

## 背景

Qdrant 没有行级安全。向量层的知识库隔离可以通过两种方式强制实现：

- **A. 每个知识库一个 Qdrant collection。** 物理分离：针对一个 collection 的查询
  不可能返回另一个 collection 的 point。删除知识库就是删除 collection。跨知识库搜索
  需要显式的多 collection 查询。
- **B. 一个共享 collection，并强制使用 `kb_id` payload 过滤。** collection 更少、
  资源利用率更好，但每个查询都必须携带过滤条件；遗漏一个谓词就是一次越权。

桌面 MVP 只有几十个知识库，而不是几千个，因此 collection 开销可以接受。服务器版可能
达到适合 B 或租户级混合布局的规模。

## 决策

MVP 采用**方案 A**：每个知识库一个 Qdrant collection，置于 `VectorStore` 端口之后。

### 命名与元数据

1. collection 名称不透明：`kb_<uuid>`。绝不使用知识库名称，以避免名称泄露。
2. 每个 point 的 payload 包含 `kb_id`、`generation_id`、`doc_id`、`chunk_id` 与
   `content_hash`。
3. 在 `generation_id` 与 `doc_id` 上创建 payload 索引，用于过滤与对账。

### 访问规则

1. 业务代码从不持有 Qdrant 客户端。所有向量访问都经过接收 `Scope` 的 `VectorStore`
   方法。
2. 端口不提供无作用域搜索：`search(scope, query, filter)`、`upsert(scope, points)`、
   `delete(scope, ids)`、`drop(scope)`。
3. 适配器在写入前断言 `scope.kb_id` 存在，且每个 point 的 payload `kb_id` 与作用域
   匹配。
4. Point ID 是确定性的：`uuid5(generation_id, chunk_id)`，使重试幂等并支持对账。

### 跨知识库访问

1. 默认禁止跨知识库检索。
2. 显式授权的联邦搜索是一个独立服务：它查询每个已授权知识库的 collection，使用与混合
   检索相同的 RRF 策略合并结果，为每个结果标记所属知识库，并写入审计事件。
3. 不存在把多个知识库联合起来的全局 collection 或全局索引。

### 删除与重建

1. 删除知识库会移除 SQLite 中的元数据并发出 outbox 事件；worker 负责删除 collection。
   元数据事务是事实来源。
2. 向量是派生数据，从不作为事实来源备份。重建一个 `IndexGeneration` 会从 SQLite 重新
   创建 point。
3. 删除 collection 失败会由 outbox 重试；它绝不阻塞元数据删除。

### 服务器版

在每个知识库一个 collection 保持默认，直到测量（spike S6）表明 collection 开销显著。
届时可以通过新的 ADR 采用每租户共享 collection 并强制 `kb_id` payload 过滤，复用相同
的网关与测试。`VectorStore` 端口把这种变化限制在适配器内部。

## 理由

- 如果没有共享 collection 可供读取，遗漏过滤条件也不可能造成跨知识库读取。
- 每知识库一个 collection 使删除、导出和单库诊断都很直接。
- 桌面规模（几十个知识库）下开销可以忽略。
- `VectorStore` 端口为服务器版保留了迁移到共享或租户级布局的路径。

## 考虑过的替代方案

**B. 共享 collection 并强制 payload 过滤。** MVP 阶段否决。它在知识库数量很大时资源
效率更高，但依赖每条查询路径都应用过滤条件；Qdrant 不提供 RLS。遗漏一个谓词就是一次
安全事件。

**C. 每租户共享 collection 并使用 `kb_id` 过滤。** 服务器版的折中方案。延后到 S6 提供
collection 开销数据之后再决定。

## 后果

### 正面

- 从结构上防止跨知识库向量读取。
- 删除知识库就是删除 collection；部分失败可从 outbox 恢复。
- 可以按知识库进行快照与诊断。
- 确定性的 point ID 使重试幂等。

### 负面

- collection 数量随知识库数量增长；需要监控。
- 经授权的跨知识库搜索需要显式多 collection 查询与合并逻辑。
- 部分 Qdrant 运维设置按 collection 生效，而非全局生效。

### 重新审视条件

当以下任一情况成立时重新审视：

- 单个租户拥有超过几百个知识库
- S6 测量表明 collection 开销或内存占用显著
- 服务器版需要不同的分片模型

## 验证

1. **无默认作用域：** 不带作用域的搜索失败；不存在查询全部知识库的路径。
2. **Payload 断言：** 写入 payload `kb_id` 与作用域不同的 point 会失败。
3. **金丝雀套件：** 知识库 A 中的金丝雀 chunk 绝不出现在知识库 B 的搜索、导出或诊断中。
4. **删除：** 删除知识库 A 会移除其 collection，并保持知识库 B 完整。
5. **重建：** 删除 collection 并从 SQLite 重建，为活跃 generation 恢复相同的 point 集合。
6. **幂等性：** 重放同一个 outbox 事件不会产生重复 point。

## 未决问题

1. 在 100 与 500 个知识库规模下，Qdrant 本地模式的实测 collection 开销是多少？（Spike S6。）
2. 服务器版应使用每知识库一个 collection，还是每租户一个 collection？（S6 之后以新 ADR 决定。）
3. 已删除 collection 的快照在永久删除前的保留窗口是多久？

## 批准

由产品负责人在议题 #1 中于 2026-12-01 接受。本决策具有约束力；修改它需要新的取代 ADR。
