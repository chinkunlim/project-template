"""API platform for `--with api` projects: errors, security, composition, resources (SPEC-003 R5.1, R5.6, R5.8).

Purpose:
    Writes the modules from `api_platform_templates` into a new project, a test that checks them,
    and `.claude/launch.json` (so Claude Code's preview can start the server). `create_app()`,
    the MCP server and the HTTP server entrypoint call into these modules (see `api_pack`).
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

from project_template.packs.api_http_templates import HTTP_ERRORS, HTTP_SECURITY
from project_template.packs.api_platform_templates import (
    COMPOSITION,
    DOMAIN_ERRORS,
    HTTP_PLATFORM,
    MCP_CONFIRM,
    RESOURCES,
)

logger = logging.getLogger(__name__)

PLATFORM_TEST = '''"""Tests for the API platform: error format, security headers, limits, access modes, HEAD, tool OpenAPI.

@spec SPEC-003 S14
"""

from __future__ import annotations

import unittest
from dataclasses import replace

from fastapi.testclient import TestClient__THIRD_IMPORT__

__FACTORY_IMPORT__from __PKG__.config.settings import AppConfig
from __PKG__.domain.errors import NotFound
from __PKG__.entrypoints.http.app import create_app


def client(config: AppConfig | None = None) -> TestClient:
    """A test client for an app with routes that raise errors.

    Args:
        config: Settings; a test config when omitted.

    Returns:
        Client that does not re-raise server errors (so 500 responses can be checked).
    """
    app = create_app(config or AppConfig(app_env="test")__FACTORY_ARG__)

    @app.get("/boom-missing")
    def missing() -> None:
        """Raise an expected error."""
        raise NotFound("找不到這筆資料", "確認編號")

    @app.get("/boom-secret")
    def secret() -> None:
        """Raise an unexpected error whose message must not leak."""
        raise RuntimeError("password=hunter2")

    for _ in range(2):  # put the two test routes before the web page's catch-all mount
        app.router.routes.insert(0, app.router.routes.pop())
    return TestClient(app, base_url="http://127.0.0.1:8000", raise_server_exceptions=False)


class PlatformTest(unittest.TestCase):
    """Shared HTTP behaviour installed by `install_platform()`."""

    def test_expected_error_format(self) -> None:
        """An `AppError` keeps its status and uses `{detail, code, hint}`."""
        res = client().get("/boom-missing")
        self.assertEqual(res.status_code, 404)
        self.assertEqual(res.json(), {"detail": "找不到這筆資料", "code": "not_found", "hint": "確認編號"})

    def test_unexpected_error_does_not_leak(self) -> None:
        """500 answers a generic message, never the exception text."""
        res = client().get("/boom-secret")
        self.assertEqual(res.status_code, 500)
        self.assertEqual(res.json()["code"], "internal_error")
        self.assertNotIn("hunter2", res.text)

    def test_validation_error_format(self) -> None:
        """A bad body is 422 with the shared keys."""
        res = client().post("/greetings", json={})
        self.assertEqual(res.status_code, 422)
        self.assertEqual(set(res.json()), {"detail", "code", "hint"})

    def test_security_headers(self) -> None:
        """Every response carries the strict CSP."""
        csp = client().get("/health").headers["content-security-policy"]
        self.assertIn("script-src 'self'", csp)
        self.assertIn("style-src 'self'", csp)

    def test_request_size_limit(self) -> None:
        """A body over MAX_REQUEST_BYTES gets 413."""
        small = replace(AppConfig(app_env="test"), max_request_bytes=10)
        res = client(small).post("/greetings", json={"user_name": "x" * 50})
        self.assertEqual(res.status_code, 413)

    def test_head_is_registered(self) -> None:
        """HEAD answers wherever GET does."""
        self.assertEqual(client().head("/health").status_code, 200)

    def test_token_mode_for_other_devices(self) -> None:
        """Remote requests need the token or a session; the login sets the session."""
        config = replace(AppConfig(app_env="test"), access_mode="token", access_token="t0ken-for-tests")
        c = client(config)
        self.assertEqual(c.get("/greetings/none").json().get("code"), "login_required")
        bearer = {"Authorization": "Bearer t0ken-for-tests"}
        self.assertEqual(c.get("/health", headers=bearer).status_code, 200)
        self.assertEqual(c.post("/auth/login", json={"token": "wrong"}).status_code, 403)
        self.assertEqual(c.post("/auth/login", json={"token": "t0ken-for-tests"}).status_code, 200)
        self.assertNotEqual(c.get("/openapi.tools.json").json().get("code"), "login_required")

    def test_tools_openapi_is_slim(self) -> None:
        """The tool OpenAPI lists operations but leaves out health and auth."""
        paths = client().get("/openapi.tools.json").json()["paths"]
        self.assertTrue(paths)
        self.assertNotIn("/health", paths)
        self.assertNotIn("/auth/login", paths)


if __name__ == "__main__":
    unittest.main()
'''

MEMORY_ENGINE = '''


def memory_engine() -> Engine:
    """An in-memory SQLite engine with the tables created.

    Returns:
        SQLAlchemy engine.
    """
    engine = create_db_engine("sqlite://")
    Base.metadata.create_all(engine)
    return engine


'''

SETTINGS_DOCS = (
    "\n        access_mode: Who may call from other devices: `open`, `token` or `login` (SPEC-003 R5.6)."
    "\n        access_token: Secret for `token` / `login` modes (from `.env` only)."
    "\n        max_request_bytes: Largest accepted request body."
    "\n        session_hours: How long a device stays signed in."
)
SETTINGS_FIELDS = (
    '\n    access_mode: str = "open"\n    access_token: str = ""'
    "\n    max_request_bytes: int = 10_000_000\n    session_hours: int = 720"
)
SETTINGS_LOADS = (
    '\n        access_mode=os.environ.get("ACCESS_MODE", "open").strip().lower(),'
    '\n        access_token=os.environ.get("ACCESS_TOKEN", "").strip(),'
    '\n        max_request_bytes=int(os.environ.get("MAX_REQUEST_BYTES", "10000000")),'
    '\n        session_hours=int(os.environ.get("SESSION_HOURS", "720")),'
)
ENV_LINES = [
    "# Who may call from another device (phone, tablet via Tailscale): open | token | login",
    "ACCESS_MODE=open",
    "# Secret for token / login modes (a long random string; never commit it)",
    "ACCESS_TOKEN=",
    "# Largest accepted request body in bytes, and how long a device stays signed in",
    "MAX_REQUEST_BYTES=10000000",
    "SESSION_HOURS=720",
]


def _write(path: Path, content: str) -> None:
    """Write a UTF-8 file, creating parent folders.

    Args:
        path: Destination.
        content: Text.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def composition_module(pkg: str, with_db: bool) -> str:
    """Render `entrypoints/composition.py`.

    Args:
        pkg: Package name.
        with_db: Add the database session factory to the container.

    Returns:
        Python source.
    """
    imports = [f"from {pkg}.config.settings import AppConfig, load_config"]
    if with_db:
        imports = ["from sqlalchemy.orm import Session, sessionmaker", "",
                   f"from {pkg}.adapters.db.session import create_db_engine, make_session_factory", *imports]
    return (COMPOSITION.replace("__IMPORTS__", "\n".join(imports))
            .replace("__FACTORY_DOC__", "\n        session_factory: Database session factory." if with_db else "")
            .replace("__FACTORY_FIELD__", "\n    session_factory: sessionmaker[Session] | None = None" if with_db else "")
            .replace("__FACTORY_ARG__", ", make_session_factory(create_db_engine(cfg.database_url))" if with_db else ""))


def platform_test(pkg: str, with_db: bool) -> str:
    """Render `tests/test_platform.py`.

    Args:
        pkg: Package name.
        with_db: Pass an in-memory database to `create_app`.

    Returns:
        Python source.
    """
    if not with_db:
        plain = PLATFORM_TEST.replace("__FACTORY_IMPORT__", "").replace("__FACTORY_ARG__", "").replace("__THIRD_IMPORT__", "")
        return plain.replace("__PKG__", pkg)
    factory_import = f"from {pkg}.adapters.db.base import Base\nfrom {pkg}.adapters.db.session import create_db_engine, make_session_factory\n"
    source = PLATFORM_TEST.replace("__FACTORY_IMPORT__", factory_import).replace("__FACTORY_ARG__", ", make_session_factory(memory_engine())")
    source = source.replace("__THIRD_IMPORT__", "\nfrom sqlalchemy import Engine")
    return source.replace("\n\n\ndef client(", MEMORY_ENGINE + "def client(", 1).replace("__PKG__", pkg)


def launch_json(dist: str, port: int) -> str:
    """`.claude/launch.json` so Claude Code's preview can start the web server (SPEC-003 R5.8).

    Args:
        dist: Command name (`<dist>-server` starts the server).
        port: HTTP port.

    Returns:
        JSON text.
    """
    config = {"version": "0.0.1", "configurations": [
        {"name": dist, "runtimeExecutable": "uv", "runtimeArgs": ["run", f"{dist}-server"], "port": port}]}
    return json.dumps(config, indent=2) + "\n"


def scaffold_api_platform(target_dir: Path, pkg: str, names: dict[str, str], with_db: bool) -> None:
    """Write the platform modules, their test and the preview launch config.

    Args:
        target_dir: Project root.
        pkg: Package name.
        names: `dist` (command name) and `port`.
        with_db: Whether the project has a database.
    """
    base = target_dir / "src" / pkg
    files = {
        base / "domain" / "errors.py": DOMAIN_ERRORS,
        base / "entrypoints" / "http" / "errors.py": HTTP_ERRORS,
        base / "entrypoints" / "http" / "security.py": HTTP_SECURITY,
        base / "entrypoints" / "http" / "platform.py": HTTP_PLATFORM,
        base / "entrypoints" / "resources.py": RESOURCES,
        base / "entrypoints" / "mcp_confirm.py": MCP_CONFIRM,
    }
    for path, text in files.items():
        _write(path, text.replace("__PKG__", pkg))
    _write(base / "entrypoints" / "composition.py", composition_module(pkg, with_db))
    _write(target_dir / "tests" / "test_platform.py", platform_test(pkg, with_db))
    _write(target_dir / ".claude" / "launch.json", launch_json(names["dist"], int(names.get("port") or 8000)))
    logger.debug("api platform written for %s", pkg)
