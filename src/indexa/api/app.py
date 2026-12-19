"""The application factory (ADR-015).

One factory builds both the serving app and the app the OpenAPI document is
generated from, so the checked-in contract cannot be produced by a different code
path than the one that answers requests.

The server exposes no HTML documentation and no schema endpoint: the contract is a
file in this repository, and there is nothing at the API origin that a browser
could load as a page. That is what makes "reject every request carrying Origin"
safe rather than merely strict.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI

from indexa import __version__
from indexa.api import problems
from indexa.api.config import ApiConfig
from indexa.api.routes import documents, evidence, health, imports, knowledge_bases, sources
from indexa.api.security import guard
from indexa.ingestion.blobs import BlobStore
from indexa.storage.database import Database

API_VERSION = "1.0.0"
PREFIX = "/v1"


class _ApiApplication(FastAPI):
    """FastAPI whose document references one problem schema instead of inlining it."""

    def openapi(self) -> dict[str, Any]:
        return problems.hoist_schema(super().openapi())


DESCRIPTION = f"""
临床医学知识智能检索与辅助问答系统 {__version__} 的本地 API。

它由 Tauri 外壳调用，外壳代表渲染器发起请求；渲染器本身从不持有启动令牌，也从不
直接与该套接字通信。

**认证。** 每个请求都需要 `Authorization: Bearer <token>`，其中令牌由外壳在每次启动
时生成，并通过 `INDEXA_API_TOKEN` 传入。

**错误。** 每个错误都是 RFC 9457 problem 文档，以 `application/problem+json` 提供。
请根据 `type` 成员分支，例如 `urn:indexa:problem:knowledge-base-not-found`。

**作用域。** `/v1/knowledge-bases/{{kb_id}}` 下的每个路径只读取该知识库。不存在的 id
与属于其他位置（另一个知识库）的 id 不可区分：两者是相同的 404（ADR-002）。

**版本管理。** 在 `/v1` 内契约只能增量变化。删除字段、改变类型或改变操作含义需要
`/v2`。
"""

TAGS = [
    {"name": "service", "description": "就绪状态与构建信息。"},
    {"name": "knowledge-bases", "description": "本安装实例中的知识库。"},
    {"name": "sources", "description": "知识库已知的文件与位置。"},
    {"name": "documents", "description": "由 Source 产生的文档。"},
    {"name": "imports", "description": "导入文件或文件夹并重新扫描。"},
    {
        "name": "evidence",
        "description": "把引用锚点解析为它所指向的文本。",
    },
]


def create_app(config: ApiConfig, *, on_ready: Callable[[], None] | None = None) -> FastAPI:
    """Build the application.

    ``on_ready`` runs once the database is migrated and audited and the process is
    about to serve. The launcher uses it to announce the bound port.
    """
    database = Database(config.db_path)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        database.prepare()
        if on_ready is not None:
            on_ready()
        yield

    app = _ApiApplication(
        title="临床医学知识智能检索与辅助问答系统 API",
        version=API_VERSION,
        description=DESCRIPTION,
        openapi_tags=TAGS,
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        servers=[
            {
                "url": "http://127.0.0.1:{port}",
                "description": "启动时分配并在 stdout 上报告的本地回环端口。",
                "variables": {"port": {"default": "8765"}},
            }
        ],
        license_info={
            "name": "Apache-2.0",
            "url": "https://www.apache.org/licenses/LICENSE-2.0",
        },
    )
    app.state.config = config
    app.state.database = database
    # Blobs live beside the database: <database directory>/blobs/<kb_id>/...
    app.state.blob_store = BlobStore(config.db_path.parent / "blobs")

    problems.install(app)

    for router in (
        health.router,
        knowledge_bases.router,
        sources.router,
        documents.router,
        evidence.router,
        imports.router,
    ):
        app.include_router(router, prefix=PREFIX, dependencies=[Depends(guard)])

    return app
