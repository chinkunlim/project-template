"""Templates for the API platform modules of `--with api` projects (SPEC-003 R5.1).

Purpose:
    Domain error types, the platform installer (error handlers, security, resources, HEAD, tool
    OpenAPI), the composition root, the resource registry and the MCP confirm helpers. `__PKG__`
    is replaced with the package name; the HTTP error and security modules are in `api_http_templates`.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

DOMAIN_ERRORS = '''"""Expected errors the services raise; the HTTP layer maps each type to a status code (SPEC-003 R5.1).

Raise these from services instead of returning error values. Each carries a short `code` that
clients can switch on and a `hint` that tells the user what to do next. Anything else that escapes
is an unexpected error: the API answers 500 without revealing its message.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base class of expected errors.

    Attributes:
        status: HTTP status code the API answers with.
        code: Stable machine-readable error code.
        detail: What went wrong, for the user.
        hint: What to do next ("" when nothing helps).
    """

    status = 400
    code = "bad_request"

    def __init__(self, detail: str, hint: str = "") -> None:
        """Create the error.

        Args:
            detail: What went wrong, for the user.
            hint: What to do next.
        """
        super().__init__(detail)
        self.detail = detail
        self.hint = hint


class InvalidInput(AppError):
    """The request is understood but its values are not acceptable."""

    status = 422
    code = "invalid_input"


class NotFound(AppError):
    """The requested item does not exist."""

    status = 404
    code = "not_found"


class Conflict(AppError):
    """The request conflicts with the current state (duplicate, stale version, reused key)."""

    status = 409
    code = "conflict"


class PermissionDenied(AppError):
    """The caller may not do this."""

    status = 403
    code = "forbidden"


class ExternalServiceError(AppError):
    """An outside service failed or answered something unusable."""

    status = 502
    code = "external_error"
'''

HTTP_PLATFORM = '''"""Install the shared HTTP behaviour once, for every route (SPEC-003 R5.1, R5.6).

`create_app()` calls `install_platform()` after its own routers: error format, security headers,
request limits, access mode, the resource routers from `entrypoints/resources.py`, HEAD for every
GET route, and `/openapi.tools.json` — a slim OpenAPI with only the tool operations, for Open WebUI.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from fastapi import FastAPI
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from __PKG__.entrypoints.composition import Container
from __PKG__.entrypoints.http.errors import install_error_handlers
from __PKG__.entrypoints.http.security import (
    add_access_control,
    add_request_limits,
    add_security_headers,
    auth_router,
)
from __PKG__.entrypoints.resources import resource_routers

logger = logging.getLogger(__name__)
INTERNAL_PREFIXES = ("/health", "/auth", "/openapi", "/docs", "/redoc", "/preferences", "/mcp")


class HeadAsGet:
    """ASGI middleware: answer HEAD like GET but send no body (FastAPI routes only register GET).

    Attributes:
        app: The wrapped ASGI application.
    """

    def __init__(self, app: ASGIApp) -> None:
        """Wrap an ASGI application.

        Args:
            app: The application.
        """
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Run the request; for HEAD, as GET with the body dropped.

        Args:
            scope: ASGI scope.
            receive: ASGI receive callable.
            send: ASGI send callable.
        """
        if scope["type"] != "http" or scope["method"] != "HEAD":
            await self.app(scope, receive, send)
            return

        async def send_headers_only(message: Message) -> None:
            """Forward the response start and an empty body.

            Args:
                message: ASGI message from the application.
            """
            if message["type"] == "http.response.body":
                message = {**message, "body": b""}
            await send(message)

        await self.app({**scope, "method": "GET"}, receive, send_headers_only)


def tools_openapi(app: FastAPI) -> Callable[[], dict[str, Any]]:
    """Build the handler for `/openapi.tools.json`.

    Operations tagged `tools` are listed; when nothing is tagged, every operation except internal
    ones (health, auth, preferences, docs). Validation-error responses are dropped to keep it short.

    Args:
        app: The FastAPI application.

    Returns:
        Route handler returning the slim OpenAPI document.
    """

    def handler() -> dict[str, Any]:
        """Return the slim OpenAPI document.

        Returns:
            OpenAPI dict.
        """
        spec = dict(app.openapi())
        operations = [(p, m, op) for p, item in spec.get("paths", {}).items() for m, op in item.items()]
        tagged = any("tools" in op.get("tags", []) for _p, _m, op in operations)
        paths: dict[str, dict[str, Any]] = {}
        for path, method, op in operations:
            keep = "tools" in op.get("tags", []) if tagged else not path.startswith(INTERNAL_PREFIXES)
            if keep:
                op = {**op, "responses": {k: v for k, v in op.get("responses", {}).items() if k != "422"}}
                paths.setdefault(path, {})[method] = op
        return {**spec, "paths": paths}

    return handler


def install_platform(app: FastAPI, container: Container) -> None:
    """Add error handling, security, resource routers, HEAD routes and the tool OpenAPI.

    Args:
        app: The FastAPI application (its own routers already included).
        container: Shared objects from the composition root.
    """
    config = container.config
    install_error_handlers(app)
    add_access_control(app, config)
    add_request_limits(app, config)
    add_security_headers(app)
    app.include_router(auth_router(config))
    for build in resource_routers():
        app.include_router(build(container))
    app.add_middleware(HeadAsGet)  # HEAD wherever GET exists (SPEC-003 R5.1)
    app.add_api_route("/openapi.tools.json", tools_openapi(app), methods=["GET"], include_in_schema=False)
    logger.info("platform installed access_mode=%s", config.access_mode)
'''

RESOURCES = '''"""Resource registry: the HTTP routers and MCP tools of every generated resource (SPEC-003 R5.1, R8.19).

`python3 scripts/agentctl.py resource new <name>` adds the name to `RESOURCE_NAMES`; each name has
`entrypoints/http/routes_<name>.py` (`build_router`) and `entrypoints/mcp_tools_<name>.py`
(`register`). The app and the MCP server load them from here, so a new resource appears in the
API, the MCP tools and the web page at the same time.
"""

from __future__ import annotations

import importlib
import logging
from collections.abc import Callable
from typing import Any, cast

from fastapi import APIRouter
from mcp.server import MCPServer

from __PKG__.entrypoints.composition import Container

logger = logging.getLogger(__name__)

RESOURCE_NAMES: list[str] = []  # managed by `agentctl resource new`


def resource_routers() -> list[Callable[[Container], APIRouter]]:
    """The `build_router` function of every resource.

    Returns:
        Router builders, in `RESOURCE_NAMES` order.
    """
    modules = [importlib.import_module(f"__PKG__.entrypoints.http.routes_{name}") for name in RESOURCE_NAMES]
    return [cast(Callable[[Container], APIRouter], module.build_router) for module in modules]


def register_resource_tools(server: MCPServer[Any], container: Container) -> None:
    """Add every resource's MCP tools to `server`.

    Args:
        server: The MCP server.
        container: Shared objects from the composition root.
    """
    for name in RESOURCE_NAMES:
        importlib.import_module(f"__PKG__.entrypoints.mcp_tools_{name}").register(server, container)
    logger.debug("resource tools registered: %s", RESOURCE_NAMES)
'''

MCP_CONFIRM = '''"""One reply format for MCP tools that change data (SPEC-003 R5.1).

A tool that changes or deletes data takes `confirm: bool`. Without it the tool changes nothing and
answers `needs_confirm` with a preview; the agent shows it to the user and calls again with
`confirm=true` only after the user agreed. Both replies have the same keys, so agents and the
Open WebUI tool handle every tool the same way.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def needs_confirm(action: str, preview: dict[str, Any]) -> dict[str, Any]:
    """Reply when a changing tool is called without `confirm=true`.

    Args:
        action: What would happen, e.g. `delete note 3`.
        preview: The data that would change.

    Returns:
        `{"status": "needs_confirm", "action", "preview", "hint"}`.
    """
    logger.info("mcp confirm required: %s", action)
    return {
        "status": "needs_confirm",
        "action": action,
        "preview": preview,
        "hint": "請使用者同意後，用相同參數加上 confirm=true 再呼叫一次",
    }


def done(action: str, result: Any) -> dict[str, Any]:
    """Reply after a confirmed change.

    Args:
        action: What happened.
        result: The changed data.

    Returns:
        `{"status": "done", "action", "result"}`.
    """
    return {"status": "done", "action": action, "result": result}
'''

COMPOSITION = '''\"\"\"Composition root: the one place that builds what every entry point shares (SPEC-003 R5.1).

The HTTP server, the MCP stdio server and every resource module receive a `Container` instead of
building settings or database sessions themselves, so all three entry points use the same objects.
\"\"\"

from __future__ import annotations

import logging
from dataclasses import dataclass

__IMPORTS__

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Container:
    \"\"\"Objects shared by the HTTP API, MCP tools and the web page.

    Attributes:
        config: Application settings.__FACTORY_DOC__
    \"\"\"

    config: AppConfig__FACTORY_FIELD__


def compose(config: AppConfig | None = None) -> Container:
    \"\"\"Build the container from `.env` (or from a given config, e.g. in tests).

    Args:
        config: Settings to use; loaded from `.env` when omitted.

    Returns:
        The container.
    \"\"\"
    cfg = config or load_config()
    logger.info("composed container env=%s", cfg.app_env)
    return Container(cfg__FACTORY_ARG__)
'''
