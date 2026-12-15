"""Templates for the HTTP error format and security middleware of `--with api` projects (SPEC-003 R5.1, R5.4, R5.6).

Purpose:
    One error format `{detail, code, hint}`, strict CSP and other security headers, request limits,
    empty-Host refusal and access modes. `__PKG__` is replaced with the package name.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

HTTP_ERRORS = '''"""One error format for every HTTP response: `{"detail", "code", "hint"}` (SPEC-003 R5.1).

Expected errors (`domain.errors.AppError`) keep their status and message. Validation errors become
422 with the first problem as the hint. Anything unexpected becomes 500 with a generic message:
the real exception is logged (with the run id) and never sent to the client.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from __PKG__.domain.errors import AppError

logger = logging.getLogger(__name__)
INTERNAL_HINT = "請稍後再試；詳細原因記在 DATA_DIR/logs/errors.log"


def error_response(status: int, detail: str, code: str, hint: str = "") -> JSONResponse:
    """Build a response in the shared error format.

    Args:
        status: HTTP status code.
        detail: What went wrong.
        code: Stable error code.
        hint: What to do next.

    Returns:
        JSON response `{"detail", "code", "hint"}`.
    """
    return JSONResponse(status_code=status, content={"detail": detail, "code": code, "hint": hint})


async def app_error(_request: Request, exc: AppError) -> JSONResponse:
    """Expected error: keep its status, message and hint.

    Args:
        _request: The request (unused).
        exc: The error.

    Returns:
        Error response.
    """
    logger.info("app error %s: %s", exc.code, exc.detail)
    return error_response(exc.status, exc.detail, exc.code, exc.hint)


async def invalid(_request: Request, exc: RequestValidationError) -> JSONResponse:
    """Request body or parameters failed validation.

    Args:
        _request: The request (unused).
        exc: The validation error.

    Returns:
        422 response whose hint names the first problem.
    """
    first = exc.errors()[0] if exc.errors() else {}
    where = ".".join(str(p) for p in first.get("loc", ()))
    hint = f"{where}: {first.get('msg', '')}".strip(": ")
    return error_response(422, "輸入的資料格式不正確", "invalid_input", hint)


async def http_error(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Errors raised by routing (404, 405) or by `HTTPException`.

    Args:
        _request: The request (unused).
        exc: The HTTP exception.

    Returns:
        Error response with code `http_<status>`.
    """
    return error_response(exc.status_code, str(exc.detail), f"http_{exc.status_code}")


async def unexpected(_request: Request, exc: Exception) -> JSONResponse:
    """Unexpected error: log it, answer without its message.

    Args:
        _request: The request (unused).
        exc: The exception.

    Returns:
        500 response with a generic message.
    """
    logger.exception("unexpected error: %s", type(exc).__name__)
    return error_response(500, "伺服器內部錯誤", "internal_error", INTERNAL_HINT)


def install_error_handlers(app: FastAPI) -> None:
    """Register the handlers that turn exceptions into the shared error format.

    Args:
        app: The FastAPI application.
    """
    app.exception_handler(AppError)(app_error)
    app.exception_handler(RequestValidationError)(invalid)
    app.exception_handler(StarletteHTTPException)(http_error)
    app.exception_handler(Exception)(unexpected)
'''

HTTP_SECURITY = '''"""Security middleware: response headers, request limits and access modes (SPEC-003 R5.4, R5.6).

- Every response gets a strict Content-Security-Policy (`script-src 'self'`, `style-src 'self'`):
  the web page may only run its own files, so no inline scripts, inline styles or `on*=` handlers.
- Requests larger than `MAX_REQUEST_BYTES` get 413; a request without a Host header gets 400.
- `ACCESS_MODE` decides who may call the API from another device (requests from this computer
  always pass): `open` (anyone the local-only guard lets in), `token` (`Authorization: Bearer
  <ACCESS_TOKEN>` or a session), `login` (a session from `POST /auth/login`). Sessions are
  HMAC-signed cookies that expire after `SESSION_HOURS`, so a phone or tablet stays signed in.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from collections.abc import Awaitable, Callable

from fastapi import APIRouter, FastAPI, Request, Response
from pydantic import BaseModel

from __PKG__.config.settings import AppConfig
from __PKG__.domain.errors import PermissionDenied
from __PKG__.entrypoints.http.errors import error_response

logger = logging.getLogger(__name__)

CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
    "font-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)
SECURITY_HEADERS = {
    "Content-Security-Policy": CSP,
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    # Local peripherals are off unless a feature needs one (SPEC-003 R5.5); open a single item with an ADR
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), usb=(), serial=(), bluetooth=()",
}
LOCAL_CLIENTS = {"127.0.0.1", "::1", "localhost"}
OPEN_PATHS = {"/health", "/auth/login", "/auth/logout"}
COOKIE = "session"
LOGIN_HINT = "在這台裝置輸入存取碼登入（POST /auth/login）"
Next = Callable[[Request], Awaitable[Response]]


class LoginIn(BaseModel):
    """Body of `POST /auth/login`.

    Attributes:
        token: The access token from the server's `.env`.
    """

    token: str


def add_security_headers(app: FastAPI) -> None:
    """Add CSP and the other security headers to every response.

    Args:
        app: The FastAPI application.
    """

    @app.middleware("http")
    async def security_headers(request: Request, call_next: Next) -> Response:
        """Set the headers after the route has answered.

        Args:
            request: Incoming request.
            call_next: The rest of the stack.

        Returns:
            The response with security headers.
        """
        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        return response


def add_request_limits(app: FastAPI, config: AppConfig) -> None:
    """Refuse requests without a Host header (400) or larger than `max_request_bytes` (413).

    Args:
        app: The FastAPI application.
        config: Settings with `max_request_bytes`.
    """

    @app.middleware("http")
    async def request_limits(request: Request, call_next: Next) -> Response:
        """Check the Host header and the body size before the route runs.

        Args:
            request: Incoming request.
            call_next: The rest of the stack.

        Returns:
            An error response, or the route's response.
        """
        if not request.headers.get("host", "").strip():
            return error_response(400, "缺少 Host 標頭", "missing_host")
        length = request.headers.get("content-length", "")
        if length.isdigit():
            size = int(length)
        else:
            size = len(await request.body()) if request.method in ("POST", "PUT", "PATCH") else 0
        if size > config.max_request_bytes:
            logger.warning("request too large: %s bytes", size)
            limit = f"上限 {config.max_request_bytes} bytes（MAX_REQUEST_BYTES）"
            return error_response(413, "上傳的資料太大", "too_large", limit)
        return await call_next(request)


def sign(config: AppConfig, expires: int) -> str:
    """Create a session value that expires at `expires` (Unix time).

    Args:
        config: Settings with `access_token` (the signing key).
        expires: Expiry time.

    Returns:
        `<expires>.<hmac>`.
    """
    key, message = config.access_token.encode(), str(expires).encode()
    mac = hmac.new(key, message, hashlib.sha256).hexdigest()
    return f"{expires}.{mac}"


def session_valid(config: AppConfig, value: str) -> bool:
    """Check a session cookie.

    Args:
        config: Settings with `access_token`.
        value: Cookie value.

    Returns:
        True when the signature matches and it has not expired.
    """
    expires, _, _mac = value.partition(".")
    if not expires.isdigit() or int(expires) <= time.time():
        return False
    return hmac.compare_digest(sign(config, int(expires)), value)


def allowed(request: Request, config: AppConfig) -> bool:
    """Whether the access mode lets this request through.

    Args:
        request: Incoming request.
        config: Settings with `access_mode` and `access_token`.

    Returns:
        True when allowed.
    """
    client = request.client.host if request.client else ""
    if config.access_mode == "open" or client in LOCAL_CLIENTS or request.url.path in OPEN_PATHS:
        return True
    if session_valid(config, request.cookies.get(COOKIE, "")):
        return True
    bearer = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    return config.access_mode == "token" and bool(bearer) and hmac.compare_digest(bearer, config.access_token)


def add_access_control(app: FastAPI, config: AppConfig) -> None:
    """Enforce `ACCESS_MODE` for requests from other devices.

    Args:
        app: The FastAPI application.
        config: Settings.

    Raises:
        ValueError: When the mode is unknown, or `token`/`login` is chosen without `ACCESS_TOKEN`.
    """
    if config.access_mode not in ("open", "token", "login"):
        raise ValueError(f"ACCESS_MODE 只能是 open、token 或 login，不是 {config.access_mode!r}")
    if config.access_mode != "open" and not config.access_token:
        raise ValueError("ACCESS_MODE 是 token 或 login 時，.env 必須設定 ACCESS_TOKEN")

    @app.middleware("http")
    async def access_control(request: Request, call_next: Next) -> Response:
        """Let the request through or answer 401.

        Args:
            request: Incoming request.
            call_next: The rest of the stack.

        Returns:
            401 with code `login_required`, or the route's response.
        """
        if allowed(request, config):
            return await call_next(request)
        logger.info("access refused path=%s mode=%s", request.url.path, config.access_mode)
        return error_response(401, "需要先登入", "login_required", LOGIN_HINT)


def login_route(config: AppConfig) -> Callable[[LoginIn, Response], dict[str, str]]:
    """Build `POST /auth/login`.

    Args:
        config: Settings with `access_token` and `session_hours`.

    Returns:
        The route function.
    """

    def login(body: LoginIn, response: Response) -> dict[str, str]:
        """Exchange the access token for a session cookie.

        Args:
            body: The token typed on the device.
            response: Response that receives the cookie.

        Returns:
            `{"status": "ok"}`.

        Raises:
            PermissionDenied: When the token is wrong or access is open.
        """
        if not config.access_token or not hmac.compare_digest(body.token, config.access_token):
            raise PermissionDenied("存取碼不正確", "確認 .env 的 ACCESS_TOKEN")
        seconds = config.session_hours * 3600
        cookie = sign(config, int(time.time()) + seconds)
        response.set_cookie(COOKIE, cookie, max_age=seconds, httponly=True, samesite="strict")
        return {"status": "ok"}

    return login


def logout(response: Response) -> dict[str, str]:
    """Remove the session cookie (`POST /auth/logout`).

    Args:
        response: Response that clears the cookie.

    Returns:
        `{"status": "ok"}`.
    """
    response.delete_cookie(COOKIE)
    return {"status": "ok"}


def auth_router(config: AppConfig) -> APIRouter:
    """`POST /auth/login` and `POST /auth/logout` for remote devices.

    Args:
        config: Settings with `access_token` and `session_hours`.

    Returns:
        Router (not part of the tool OpenAPI).
    """
    router = APIRouter(prefix="/auth", include_in_schema=False)
    router.add_api_route("/login", login_route(config), methods=["POST"])
    router.add_api_route("/logout", logout, methods=["POST"])
    return router
'''
