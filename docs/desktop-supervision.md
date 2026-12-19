# 桌面监督

- **状态：** 已于 2026-12-03 在 `main` 上实现
- **决策：** [ADR-001](adr/0001-single-core-architecture.md)（单核心，Rust 仅限于外壳）、
  [ADR-015](adr/0015-local-service-boundary.md)（HTTP 边界与启动令牌）
- **证据：** 打包与启动见 [S10](../spikes/s10-packaging/README.md)，监督见
  `src-tauri/supervisor/tests/supervision.rs`
- **关卡：** G3 工程基础

外壳启动 Python 核心、等待它就绪、保持其存活，并确保它随外壳一起结束。本文档是两个
进程之间的契约；`docs/api-v1.md` 描述套接字打开之后发生什么。

## 启动契约

按顺序发生五件事。每一件都可单独测试，且都有对应测试。

| 步骤 | 外壳做什么 | 核心做什么 |
|---|---|---|
| 1 | 使用操作系统 CSPRNG 生成 256 位令牌，base64url 编码（43 个字符） | — |
| 2 | 通过**环境变量**传入令牌、数据库路径、主机与端口 `0`，启动冻结的 sidecar | 读取 `INDEXA_API_TOKEN`、`INDEXA_DB_PATH`、`INDEXA_API_HOST`、`INDEXA_API_PORT` |
| 3 | 读取 stdout 的一行 | 迁移并审计数据库、绑定套接字、打印 `INDEXA_API_READY port=<n>` |
| 4 | 携带令牌发送 `GET /v1/health` | 应答 `{"status": "ok", "version": …, "schema_version": …}` |
| 5 | 保持子进程的 stdin 打开 | 当该 stdin 关闭时退出 |

令牌绝不出现于 `argv`：机器上的每个进程都能读取命令行。`indexa-fake-core` 如果在
`argv` 中发现令牌就拒绝启动，因此回归会让测试套件失败，而不是通过评审。

发现只使用 stdout 和别无其他：没有端口文件、没有锁文件、没有固定端口。核心绑定端口
`0`，操作系统选择端口，该行报告选择的结果。

## 停止

两种刻意冗余的机制：

1. **优雅停止。** 外壳关闭子进程的 stdin。核心只在设置 `INDEXA_SHUTDOWN_ON_STDIN=1`
   时监视文件结束——外壳总是设置它——因为手动启动且 stdin 为 `/dev/null` 的进程不能
   立刻退出。随后核心完成在途请求并停止。
2. **强制保证。** 在 Windows 上，子进程位于带 `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` 的
   Job 对象中。当外壳的句柄关闭——正常退出、panic、崩溃、强制注销——操作系统杀死
   Job 中的一切。这条路径完全不需要外壳配合。

如果优雅路径在 `shutdown_grace`（5 秒）内没有应答，外壳直接杀死进程。Job 对象是外壳
无法运行任何代码时的最后防线。

在其他平台上 Job 对象是空操作，清理依赖 stdin 握手。服务器版在容器监督器下运行核心，
由容器监督器承担同样的责任。

## 重启策略

外壳会重启意外退出的核心，最多 `max_restarts` 次（默认三次），延迟分别为 250 ms、
1 s 与 4 s。之后停止并报告 `Failed` 及原因。

连续三次无法启动的核心，第四次也不会成功，而重启循环会把失败藏在加载动画后面。渲染器
显示原因并提供重试，重试会重新开始计数。

## 外壳的命令

渲染器从不持有令牌（ADR-015 决策 6）。它询问外壳：

| 命令 | 返回 |
|---|---|
| `core_state` | `{"state": "running", "port": …, "restarts": …}`、`{"state": "stopped"}` 或 `{"state": "failed", "reason": …}` |
| `core_health` | 核心的 `/v1/health` 文档 |
| `core_get(path)` | 来自核心的一份 JSON 文档 |

`core_get` 只接受以 `/v1/` 开头、不含协议方案、不含空白、不含 `..` 段的路径。渲染器
无法借助这个代理访问核心以后可能提供的任何其他内容。

## 对 ADR-001 未决问题的回答

ADR-001 留下四个问题；其中两个属于本项工作。

**模型校验（问题 2）：由核心在加载时校验。** 模型文件是核心的输入。外壳检查它们存在
并移交目录；它不解析模型元数据，也不持有期望哈希，因为第二个关于模型是什么的事实来源
会与第一个漂移。核心在其加载的索引 generation 上记录模型标识，这已经是 ADR-008 的
规则。

**重启责任（问题 3）：外壳负责，三次，然后停止。** 见上述策略。

另外两个仍然开放：冻结的 sidecar 是否为唯一发布形态（开发者构建可以通过
`INDEXA_CORE_EXE` 指向虚拟环境），以及服务器版如何打包同一份代码。

## 目录布局

```text
src-tauri/
  Cargo.toml          workspace root and the shell crate
  src/main.rs         Tauri setup, commands, exit hook
  tauri.conf.json     product metadata and window configuration
  supervisor/         indexa-supervisor: launch, readiness, health, restart, job object
    src/bin/fake_core.rs   a stand-in core used by the tests
ui/index.html         placeholder frontend; the real interface is G4 work
```

监督 crate 不依赖 Tauri，因此其测试不需要 webview，并可在任何平台上运行。

## 运行它

```powershell
cd src-tauri
cargo test --workspace
```

要针对开发核心而不是冻结 sidecar 运行外壳：

```powershell
$env:INDEXA_CORE_EXE = "D:\dev\indexa\.venv\Scripts\python.exe"
$env:INDEXA_CORE_ARGS = "-m indexa.api"
cargo run
```

环境变量、就绪行、令牌与 stdin 握手在两种情况下完全相同，因此开发运行的也是发布时
相同的进程，只是少了 PyInstaller。

## 尚未包含的内容

- 真实界面。`ui/index.html` 是占位；垂直切片（G4）引入 Vue 渲染器。
- 把冻结 sidecar 打包进安装包并签名（G5）。
- 日志捕获。核心继承外壳的 stderr；滚动本地日志属于产品工作。
- 崩溃报告。监督器向窗口报告失败；它不持久化诊断包。
- Windows 服务或托盘模式。二者都不在 MVP-0 范围内。
