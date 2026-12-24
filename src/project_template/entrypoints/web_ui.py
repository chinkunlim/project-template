"""Local web page, JSON API and MCP server for the template (FastAPI; template-only tool).

Purpose:
    Everything the template does, without typing commands: create a project (name, location,
    data folder, stack, add-ons, skills …), migrate an old project, list projects and run doctor /
    check / setup on them, collect template feedback, and preview / apply the framework update.
    The same actions are available to AI tools in three ways (one implementation,
    `services/template_service.py`):
      - the page at http://127.0.0.1:8766 and its JSON API (OpenAPI at `/openapi.json`: Open WebUI
        can add it as an OpenAPI tool server; `entrypoints/openwebui_tool.py` also works);
      - MCP over Streamable HTTP at `/mcp` (Open WebUI native MCP, HTTP MCP clients);
      - MCP over stdio: `python3 scripts/template_mcp.py` (Claude Code, Antigravity, OpenCode, …).

Safety (same model as the projects' API, literature-fetch ADR-008):
    - Binds 127.0.0.1. Host must be 127.0.0.1 / localhost (`--allow-host host.docker.internal` for
      Open WebUI in Docker). Changes from a web page must come from this page or an allowed origin
      (none by default, ADR-020: Open WebUI needs `--allow-origin http://127.0.0.1:8080` or
      `TEMPLATE_UI_ALLOW_ORIGINS`, which also gets CORS).
    - Changing endpoints and MCP tools need `confirm: true`; one job at a time; no push, no delete.
    - Every response carries the same strict CSP and security headers as the `--with web` template
      (SPEC-006); only `/docs` (Swagger UI from FastAPI's CDN) gets a relaxed CSP (ADR-009).

Dependencies:
    Runs with FastAPI + MCP. When they are missing it re-runs itself through `uv run --with ...`
    (a uv-managed cache, nothing installed on the host), so the command stays `python3 scripts/web_ui.py`.

Usage:
    python3 scripts/web_ui.py
    python3 scripts/web_ui.py --port 8770 --no-browser --allow-host host.docker.internal
"""
from __future__ import annotations

import argparse
import contextlib
import logging
import sys
import threading
import webbrowser
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from mcp.server.transport_security import TransportSecuritySettings

from project_template.config.framework import FRAMEWORK_VERSION
from project_template.config.logging_setup import run_command
from project_template.config.settings import env_value
from project_template.entrypoints.linkage_routes import router as linkage_router
from project_template.entrypoints.page_routes import router as page_router
from project_template.entrypoints.template_mcp import build_template_mcp
from project_template.entrypoints.web_launcher_routes import router as web_launcher_router
from project_template.entrypoints.web_routes import ERROR_HANDLERS, operation_id, router

logger = logging.getLogger(__name__)
DEFAULT_PORT = 8766
OPEN_WEBUI = "http://127.0.0.1:8080"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
# Same text as the `--with web` template's CSP (packs/api_http_templates.py); a test keeps them equal (SPEC-006 S2).
HUB_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
    "font-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)
# Swagger UI at /docs only: FastAPI's CDN files, its inline start-up script and favicon (ADR-009).
DOCS_CSP = (
    "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' https://cdn.jsdelivr.net; img-src 'self' data: https://fastapi.tiangolo.com; "
    "connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
)
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), usb=(), serial=(), bluetooth=()",
}
DOCS_PATHS = {"/docs", "/docs/oauth2-redirect"}


def add_guard(app: FastAPI, port: int, extra_hosts: list[str], origins: list[str]) -> None:
    """Accept local requests only; allow CORS for the configured origins (Open WebUI).

    Args:
        app: The application.
        port: Port the app listens on.
        extra_hosts: Extra Host names (e.g. host.docker.internal).
        origins: Web page origins allowed to make changes and use CORS.
    """
    names = ["127.0.0.1", "localhost", *extra_hosts]
    hosts = {*names, *(f"{h}:{port}" for h in names)}
    allowed = {f"http://127.0.0.1:{port}", f"http://localhost:{port}", *origins}

    @app.middleware("http")
    async def local_only(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        """Check Host and Origin.

        Args:
            request: Incoming request.
            call_next: The rest of the app.

        Returns:
            The response, or 403.
        """
        host = (request.headers.get("host") or "").lower()
        origin = request.headers.get("origin")
        if host not in hosts or (request.method not in SAFE_METHODS and origin and origin not in allowed):
            return JSONResponse({"detail": "only local requests from this page are allowed"}, status_code=403)
        return await call_next(request)

    if origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_methods=["*"],
            allow_headers=["*"],
            expose_headers=["Mcp-Session-Id"],
        )


def add_security_headers(app: FastAPI) -> None:
    """Add the CSP and the other security headers to every response (SPEC-006 R1, ADR-009).

    Args:
        app: The application; call this after the other middleware so it also covers their answers.
    """

    @app.middleware("http")
    async def security_headers(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        """Set the headers after the route (or another middleware) has answered.

        Args:
            request: Incoming request.
            call_next: The rest of the app.

        Returns:
            The response with security headers.
        """
        response = await call_next(request)
        csp = DOCS_CSP if request.url.path in DOCS_PATHS else HUB_CSP
        response.headers.setdefault("Content-Security-Policy", csp)
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        return response


def mcp_lifespan(mcp: Any) -> Callable[[FastAPI], AbstractAsyncContextManager[None]]:
    """Build the app lifespan that runs the MCP sessions while the app is up.

    Args:
        mcp: The template MCP server.

    Returns:
        A lifespan function for `FastAPI(lifespan=...)`.
    """

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        """Run the MCP session manager.

        Args:
            _app: The application.

        Yields:
            Control while running.
        """
        async with mcp.session_manager.run():
            yield

    return lifespan


def allowed_origins_setting() -> list[str] | None:
    """Origins from `TEMPLATE_UI_ALLOW_ORIGINS` (comma separated): a lasting setting for the hub launcher.

    Returns:
        The origins, or None when the variable is unset.
    """
    found = [origin.strip() for origin in env_value("TEMPLATE_UI_ALLOW_ORIGINS").split(",")]
    return [origin for origin in found if origin] or None


def create_app(port: int = DEFAULT_PORT, extra_hosts: list[str] | None = None, origins: list[str] | None = None) -> FastAPI:
    """Build the web app: page, JSON API, `/mcp`.

    Args:
        port: Port the app listens on (for the Host / Origin checks).
        extra_hosts: Extra Host names accepted.
        origins: Other web pages allowed to make changes and use CORS (default: none, ADR-020).

    Returns:
        The FastAPI application.
    """
    extra_hosts = extra_hosts or []
    origins = origins or []  # ADR-020: no other web page may write by default; Open WebUI needs --allow-origin
    mcp = build_template_mcp()
    names = ["127.0.0.1", "localhost", *extra_hosts]
    security = TransportSecuritySettings(
        allowed_hosts=[*names, *(f"{h}:*" for h in names)],
        allowed_origins=[f"http://127.0.0.1:{port}", f"http://localhost:{port}", *origins],  # this page + given ones
    )
    mcp_routes = mcp.streamable_http_app(streamable_http_path="/mcp", transport_security=security).routes

    app = FastAPI(
        title="Project template",
        version=FRAMEWORK_VERSION,
        lifespan=mcp_lifespan(mcp),
        generate_unique_id_function=operation_id,
        description="Create, migrate and maintain projects. AI agents can also use MCP at /mcp.",
    )
    add_guard(app, port, extra_hosts, origins)
    add_security_headers(app)
    for error, handler in ERROR_HANDLERS.items():
        app.add_exception_handler(error, handler)
    app.include_router(page_router)
    app.include_router(router)
    app.include_router(web_launcher_router)
    app.include_router(linkage_router)
    app.router.routes.extend(mcp_routes)
    return app


def main(argv: list[str] | None = None) -> int:
    """Start the local server and open the page.

    Args:
        argv: Command-line arguments; defaults to `sys.argv[1:]`.

    Returns:
        Process exit code.
    """
    return run_command("web_ui", _serve, argv)


ORIGIN_HELP = f"允許另一個網頁從瀏覽器呼叫寫入 API 與 MCP（預設不開放；Open WebUI：--allow-origin {OPEN_WEBUI}，ADR-020）"
CLOSED_HINT = (f"🔒 其他網頁不能呼叫寫入 API；要讓 Open WebUI 使用，啟動時加 --allow-origin {OPEN_WEBUI}"
               "，或設定 TEMPLATE_UI_ALLOW_ORIGINS（ADR-020）")


def _parser() -> argparse.ArgumentParser:
    """The command-line options of the hub server.

    Returns:
        The parser.
    """
    parser = argparse.ArgumentParser(description="母版的本機網頁、JSON API 與 MCP（只綁 127.0.0.1）")
    parser.add_argument("--port", type=int, default=int(env_value("TEMPLATE_UI_PORT") or DEFAULT_PORT))
    parser.add_argument("--allow-host", action="append", default=[], help="額外允許的 Host（Open WebUI 在 Docker：host.docker.internal）")
    parser.add_argument("--allow-origin", action="append", default=None, help=ORIGIN_HELP)
    parser.add_argument("--no-browser", action="store_true", help="不自動打開瀏覽器")
    return parser


def _serve(argv: list[str] | None) -> int:
    """Parse the options and run the server until Ctrl+C (logging is already set up).

    Args:
        argv: Command-line arguments; None = `sys.argv[1:]`.

    Returns:
        Process exit code.
    """
    import uvicorn

    parser = _parser()
    args = parser.parse_args(argv)
    args.allow_origin = args.allow_origin or allowed_origins_setting()
    url = f"http://127.0.0.1:{args.port}"
    print(f"🌐 母版網頁：{url}　MCP：{url}/mcp　API 文件：{url}/docs（Ctrl+C 結束）", file=sys.stderr)
    if not args.allow_origin:
        print(CLOSED_HINT, file=sys.stderr)
    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    logger.info("serving %s allow_host=%s allow_origin=%s", url, args.allow_host, args.allow_origin)
    uvicorn.run(create_app(args.port, args.allow_host, args.allow_origin), host="127.0.0.1", port=args.port, log_level="warning")
    return 0

