# ADR-004: 文件标识链

- **状态：** 已接受（2026-12-01 批准）
- **日期：** 2026-12-01
- **议题：** [#2](https://github.com/BerryUIKI/Indexa/issues/2)
- **相关：** ADR-002（元数据隔离）、ADR-005（链接存储历史）、ADR-006（引用锚点）

## 背景

ADR-002 要求每一行都携带 `kb_id`，每个引用都使用复合外键。在该边界内，
临床医学知识智能检索与辅助问答系统必须回答三个不同的问题，且不能混淆它们：

1. **这是哪个逻辑来源？**（标识）
2. **它现在在哪里，之前又在哪里？**（位置）
3. **这条引用指向哪份内容和哪次解析？**（版本）

路径是观测值，不是标识：文件可以被重命名、移动，或出现在新的盘符下。内容哈希标识
的是字节，不是来源：两个副本共享内容，但属于不同来源。解析器升级会改变提取出的文本，
而不改变字节。嵌入模型变更会重建索引，而以上两者都不改变。

交接文档中提出的四个 ID（`Source ID`、fingerprint、path、`Document Version ID`）
无法表达这些区分。

## 决策

采用以下标识链。

```text
Source（逻辑来源）
  ├── SourceLocation（路径 + 卷 + 原生文件 ID 历史）
  ├── Document（逻辑文档；一个来源可以产出多个文档）
  └── ContentVersion（不可变的字节标识）
        └── Extraction（不可变解析：文本、页码映射、表格）
              └── Chunk（IndexGeneration 内的检索单元）
```

| 实体 | 职责 | 不可变？ |
|---|---|---|
| `Source` | 已导入文件、URL 或连接器对象的稳定逻辑标识 | 否（状态与名称可变） |
| `SourceLocation` | 随时间变化的路径与原生标识观测 | 否（历史行仅追加） |
| `Document` | 用户打开和引用的逻辑文档 | 否 |
| `ContentVersion` | 来源字节的一个内容哈希 | 是 |
| `Extraction` | 特定解析器与配置对某个 `ContentVersion` 的一次解析 | 是 |
| `IndexGeneration` | 嵌入模型、维度与分块器版本 | 是 |
| `Chunk` | 某个 generation 内从 `Extraction` 派生的检索单元 | 是 |

规则：

1. `Source.id` 是注册时生成的 UUID，永不改变。
2. `SourceLocation` 记录 `path`、`volume_id`、`file_id`、`first_seen_at`、
   `last_seen_at`、`is_current` 与 `missing_since`。每个 Source 只有一行是当前行。
3. 字节变化时创建 `ContentVersion`。它存储 `hash_algo`、`content_hash`、
   `size_bytes`、`captured_at`、`origin`（`managed` / `linked` / `snapshot`），
   以及存储字节时的 blob 引用。
4. `Document` 是面向用户的逻辑文档。大多数文件只产生一个 Document；归档包或邮件等
   容器可能产生多个。每个 Document 拥有自己的引用。
5. 解析 `ContentVersion` 时创建 `Extraction`。它存储解析器名称、解析器版本、配置哈希、
   文本、文本哈希、页码映射与表格。它永不更新。
6. 嵌入模型、维度或分块器变化时创建 `IndexGeneration`。重建索引会创建新的 generation；
   它不会创建新的 `ContentVersion` 或 `Extraction`。
7. `Chunk` 行属于一个 generation 与一个 extraction。它们存储字符偏移、文本哈希、页码与
   章节路径。chunk 绝不是引用锚点（ADR-006）。
8. 重新解析会为同一个 `ContentVersion` 创建新的 `Extraction`。它不会创建新的用户可见
   文档版本。
9. 用户可见的“文档版本”映射到一个 `ContentVersion`。当当前 `Extraction` 与旧引用所用
   的不同，UI 还可以额外显示“已重新处理”。

## 重命名与移动检测

原生文件标识是主要信号；内容哈希是回退手段；路径只是线索。

| 平台 | 机制 | 稳定性 |
|---|---|---|
| Windows（NTFS/ReFS） | `GetFileInformationByHandleEx(FileIdInfo)`——卷序列号与 128 位文件 ID | 卷内稳定 |
| macOS（APFS/HFS+） | `stat` `st_dev + st_ino` | 卷内稳定 |
| Linux | `stat` `st_dev + st_ino` | 卷内稳定 |
| SMB / 网络共享 | 取决于服务器，可能不稳定 | 低；回退到内容哈希 |
| 云端占位文件 | 内容尚未水合时可能只有元数据 | 延迟到水合后再哈希 |

解析算法：

1. 携带新旧路径的 watcher 事件记录一次位置移动（置信度最高）。
2. 同一知识库内匹配的 `file_id` 表明是同一个 Source 发生了移动。
3. 否则按 `content_hash` 匹配一个丢失的 Source。恰好存在一个候选时，匹配视为移动。
4. 如果多个丢失的 Source 共享同一哈希，移动存在歧义；询问用户。
5. `size + mtime` 绝不触发自动合并。它最多生成一个疑似重复建议。

必须处理的边缘情况：

- **复制 + 删除：** 文件 ID 变化而哈希不变；仅当不存在其他副本时才视为移动。
- **硬链接：** 一个文件 ID、多个路径；一个 Source 拥有多个当前位置。
- **符号链接与 junction：** 默认不跟随；记录链接目标。
- **大小写与 Unicode：** 使用 NFC 规范化后的键比较；显示原始字符串。
- **盘符变化：** 存储卷 GUID 与相对路径，而不是只存 `X:\...`。
- **离线或未挂载：** 保留 Source 与 Location，将状态设为 `offline`，绝不删除。
- **哈希过程中文件变化：** 前后各做一次 stat；若大小或 mtime 变化则重试。

## 状态机

```text
discovered → probing → registered → hashing → parsing → extracting → indexing → active
                                                                         │
   ┌─────────────────────────────────────────────────────────────────────┘
   ▼
active ──(content changed)──> superseded (old ContentVersion retained)
   │
   ├──(file missing, grace period)──> missing ──(reappears / identity resolved)──> active
   ├──(drive offline)───────────────> offline ──(remounted)──────────────────────> active
   └──(user confirms deletion)──────> tombstoned (metadata retained; index may be purged)
```

## 后果

### 正面

- 重命名与移动不再割裂历史。
- 内容变化、解析器升级与索引重建可以分别表示。
- 即使在重新索引之后，引用仍能指向稳定的 `Extraction`。
- 受管存储与链接存储共享同一个模型。

### 负面

- 实体比交接文档中的四个 ID 更多；查询需要连接更多表。
- 原生文件标识因平台而异，必须逐平台测试。
- 会产生多个 Document 的容器需要产品层面的显示与删除规则。

## 验证

1. 在卷内重命名文件；Source ID 与版本历史得到保留。
2. 跨卷移动文件；内容哈希回退能够识别它，或请求确认。
3. 修改文件内容；创建新的 `ContentVersion` 与 `Extraction`，并保留旧的。
4. 升级解析器；创建新的 `Extraction`，不创建新的 `ContentVersion`。
5. 更换嵌入模型；创建新的 `IndexGeneration`，不创建新的 `Extraction`。
6. 删除链接文件；Source 变为 `missing`，其历史与引用仍可解析。
7. 插入 `kb_id` 不同的子行；复合外键拒绝它（ADR-002）。

## 未决问题

1. Spike S2 必须确认 Windows、macOS、Linux、SMB 与 OneDrive 占位文件上的原生文件 ID
   行为。
2. 对于归档包和邮件，每个条目应是一个 Document，还是容器本身是一个带附件的 Document？
   MVP 可以限制为每个 Source 一个 Document，之后再扩展。
3. 从变为 `missing` 到对用户可见的宽限期是多久？
4. 多个硬链接路径应显示为一个带多个位置的 Source，还是多个独立 Source？

## 批准

由产品负责人在议题 #2 中于 2026-12-01 接受。本决策具有约束力；修改它需要新的取代 ADR。
