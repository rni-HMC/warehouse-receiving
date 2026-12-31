from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.mcp_server import create_mcp_app, create_mcp_server
from app.routers import admin, bins, ping, products, receipts, webhook, workers


def create_app() -> FastAPI:
    """Application factory. Creates a fresh FastAPI app with its own MCP server
    so the Streamable HTTP session manager can be started/stopped cleanly per
    test/process."""
    mcp = create_mcp_server()
    mcp_app = create_mcp_app(mcp)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # The MCP sub-application's lifespan is not executed when mounted, so the
        # parent FastAPI app must drive the MCP session manager.
        async with mcp.session_manager.run():
            yield

    app = FastAPI(
        title="Warehouse Receiving",
        description="Phone-first warehouse receiving flow for Erply",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(ping.router)
    app.include_router(webhook.router)
    app.include_router(workers.router)
    app.include_router(receipts.router)
    app.include_router(bins.router)
    app.include_router(products.router)
    app.include_router(admin.router)

    # MCP Streamable HTTP endpoint at /mcp/.
    app.mount("/mcp", mcp_app)

    @app.get("/health", operation_id="healthCheck")
    def health():
        return {"status": "ok"}

    return app


# Module-level app for simple imports (e.g. test_health.py). Tests should prefer
# the `create_app()` factory so each TestClient gets a fresh MCP session manager.
app = create_app()
