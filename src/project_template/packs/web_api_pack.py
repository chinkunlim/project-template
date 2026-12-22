"""Tools for projects with both `api` and `web`: acceptance server, browser E2E, snapshots, API types (SPEC-003 R5.5, R5.7).

Purpose:
    - `entrypoints/acceptance.py`: the real app on a free port with a temporary DATA_DIR and
      database, so browser tests and manual acceptance never touch real data;
    - `tests/e2e/browser_csp.py`: loads the page in Chromium and requires 0 CSP violations and
      0 console errors (S14); CI runs it as the parallel `e2e` job (`[commands] e2e`);
    - `entrypoints/ui_snapshots.py`: 3 widths × light/dark screenshots into DATA_DIR/reports;
    - `entrypoints/gen_api_types.py`: JSDoc types for `web/` from the OpenAPI schemas;
    - `entrypoints/http/run_events.py` + `web/runs.js`: run progress over server-sent events (SPEC-014).
    Playwright is used through `uv run --with playwright` (no project dependency); the browser
    is downloaded once with `uv run --with playwright playwright install chromium`.
"""
from __future__ import annotations

import logging
import re
from pathlib import Path

from project_template.packs.run_events_templates import RUN_EVENTS_PY, RUNS_JS

logger = logging.getLogger(__name__)

E2E_COMMAND = 'uv run --with playwright python -m unittest discover -s tests/e2e -t . -p "browser_*.py"'

ACCEPTANCE_PY = '''"""Isolated acceptance server: the real app with a temporary DATA_DIR and database (SPEC-003 R5.7).

Browser tests, UI snapshots and manual acceptance use it, so they never read or change real
data. Run `uv run python -m __PKG__.entrypoints.acceptance` to get a URL; Ctrl+C stops it.
"""

from __future__ import annotations

import contextlib
import logging
import socket
import tempfile
import threading
import time
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import uvicorn
__DB_IMPORTS__
from __PKG__.config.settings import AppConfig
from __PKG__.entrypoints.http.app import create_app

logger = logging.getLogger(__name__)


def free_port() -> int:
    """Ask the system for an unused port on 127.0.0.1.

    Returns:
        Port number.
    """
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@contextlib.contextmanager
def serve() -> Iterator[str]:
    """Run the app in a background thread until the block ends.

    Yields:
        Base URL such as `http://127.0.0.1:53211`.
    """
    with tempfile.TemporaryDirectory() as tmp:
        base = AppConfig(app_env="acceptance", log_to_file=False)
        config = replace(base, data_dir=Path(tmp)__DB_CONFIG__)
        app = create_app(config__DB_ARG__)
        port = free_port()
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        deadline = time.monotonic() + 15
        while not server.started and time.monotonic() < deadline:
            time.sleep(0.05)
        logger.info("acceptance server on port %s", port)
        try:
            yield f"http://127.0.0.1:{port}"
        finally:
            server.should_exit = True
            thread.join(timeout=5)


def main() -> None:
    """Print the URL and serve until Ctrl+C."""
    with serve() as url:
        print(f"驗收伺服器（暫存資料，關掉就消失）：{url}")
        with contextlib.suppress(KeyboardInterrupt):
            while True:
                time.sleep(1)


if __name__ == "__main__":
    main()
'''

E2E_TEST = '''"""Browser end-to-end: the real page has 0 CSP violations and 0 console errors (SPEC-003 R5.4, S14).

Runs in CI's `e2e` job (`[commands] e2e`). Locally, download the browser once:
`uv run --with playwright playwright install chromium`, then run `[commands] e2e`.

@spec SPEC-003 S14
"""

from __future__ import annotations

import importlib
import unittest
from typing import Any

from __PKG__.entrypoints.acceptance import serve

LISTEN = (
    "window.__csp = [];"
    "document.addEventListener('securitypolicyviolation',"
    " e => window.__csp.push(e.violatedDirective + ' ' + e.blockedURI));"
)


def playwright() -> Any:
    """Load Playwright's sync API, or None when it is not installed.

    Returns:
        The `sync_playwright` function or None.
    """
    try:
        return importlib.import_module("playwright.sync_api").sync_playwright
    except ImportError:
        return None


class BrowserCspTest(unittest.TestCase):
    """The page under the strict Content-Security-Policy."""

    def test_page_has_no_csp_violations_or_console_errors(self) -> None:
        """Load the page, use it, and check headers, CSP violations and console errors."""
        start = playwright()
        if start is None:
            self.skipTest("沒有 playwright：用 [commands] e2e 執行（uv run --with playwright）")
        errors: list[str] = []
        with serve() as url, start() as pw:
            try:
                browser = pw.chromium.launch()
            except Exception as exc:  # noqa: BLE001 - browser not downloaded yet
                self.skipTest(f"沒有 Chromium：uv run --with playwright playwright install chromium（{exc}）")
            page = browser.new_page()
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.add_init_script(LISTEN)
            response = page.goto(url + "/")
            page.get_by_role("button", name="重新載入").click()
            page.wait_for_timeout(300)
            violations = page.evaluate("window.__csp")
            csp = response.headers.get("content-security-policy", "") if response else ""
            browser.close()
        self.assertIn("script-src 'self'", csp)
        self.assertIn("style-src 'self'", csp)
        self.assertEqual(violations, [])
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
'''

SNAPSHOTS_PY = '''"""UI snapshots: 3 widths × light/dark of the real page, saved under DATA_DIR/reports (SPEC-003 R5.7).

Usage: `uv run --with playwright python -m __PKG__.entrypoints.ui_snapshots` (download the browser
once with `uv run --with playwright playwright install chromium`). Compare the pictures before a
release or after changing the layout.
"""

from __future__ import annotations

import importlib
import logging
from datetime import datetime, timezone

from __PKG__.config.settings import load_config
from __PKG__.entrypoints.acceptance import serve

logger = logging.getLogger(__name__)
WIDTHS = (375, 768, 1440)
SCHEMES = ("light", "dark")


def main() -> int:
    """Take the screenshots.

    Returns:
        0 on success, 1 when Playwright is missing.
    """
    try:
        sync_playwright = importlib.import_module("playwright.sync_api").sync_playwright
    except ImportError:
        logger.warning("playwright is not installed")
        print("❌ 用 uv run --with playwright python -m __PKG__.entrypoints.ui_snapshots 執行")
        return 1
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    folder = load_config().reports_dir / "snapshots" / stamp
    folder.mkdir(parents=True, exist_ok=True)
    with serve() as url, sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in WIDTHS:
            for scheme in SCHEMES:
                page = browser.new_page(viewport={"width": width, "height": 900}, color_scheme=scheme)
                page.goto(url + "/")
                page.screenshot(path=str(folder / f"{width}-{scheme}.png"), full_page=True)
                page.close()
        browser.close()
    logger.info("snapshots written to %s", folder)
    print(f"✅ {len(WIDTHS) * len(SCHEMES)} 張截圖：{folder}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

API_TYPES_PY = '''"""Generate `web/api_types.js`: JSDoc types for the front end from the OpenAPI schemas (SPEC-003 R5.5).

Usage: `uv run python -m __PKG__.entrypoints.gen_api_types` (add `--check` to fail when the file is
out of date). Scripts import nothing from it; with `// @ts-check` the editor uses the types in
`@param {import("./api_types.js").GreetingOut}` comments.
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import Any
__DB_IMPORTS__
from __PKG__.config.settings import AppConfig
from __PKG__.entrypoints.http.app import create_app

logger = logging.getLogger(__name__)
TARGET = Path(__file__).resolve().parents[3] / "web" / "api_types.js"
SIMPLE = {
    "string": "string",
    "integer": "number",
    "number": "number",
    "boolean": "boolean",
    "object": "Object",
}


def js_type(schema: dict[str, Any]) -> str:
    """JSDoc type of one JSON-schema node.

    Args:
        schema: Schema node.

    Returns:
        Type text such as `string`, `Array<GreetingOut>` or `string|null`.
    """
    if "$ref" in schema:
        return str(schema["$ref"]).rsplit("/", 1)[-1]
    if "anyOf" in schema:
        return "|".join(js_type(s) if s.get("type") != "null" else "null" for s in schema["anyOf"])
    if schema.get("type") == "array":
        return f"Array<{js_type(schema.get('items', {}))}>"
    return SIMPLE.get(str(schema.get("type", "")), "any")


def render(openapi: dict[str, Any]) -> str:
    """The whole `api_types.js` text.

    Args:
        openapi: OpenAPI document.

    Returns:
        JavaScript module with one `@typedef` per schema.
    """
    lines = [
        "// @ts-check",
        "/**",
        " * @file JSDoc types generated from the API's OpenAPI schemas. Do not edit:",
        " * run `uv run python -m __PKG__.entrypoints.gen_api_types`.",
        " */",
        "",
    ]
    for name, schema in sorted(openapi.get("components", {}).get("schemas", {}).items()):
        required = set(schema.get("required", []))
        lines += ["/**", f" * @typedef {{Object}} {name}"]
        for prop, sub in schema.get("properties", {}).items():
            label = prop if prop in required else f"[{prop}]"
            lines.append(f" * @property {{{js_type(sub)}}} {label}")
        lines += [" */", ""]
    return "\\n".join(lines + ["export {};", ""])


def main(argv: list[str] | None = None) -> int:
    """Write (or check) `web/api_types.js`.

    Args:
        argv: Arguments; `sys.argv[1:]` when omitted.

    Returns:
        1 when `--check` finds the file out of date, else 0.
    """
    parser = argparse.ArgumentParser(description="從 OpenAPI 產生 web/api_types.js")
    parser.add_argument("--check", action="store_true", help="只比對，過時就回傳 1")
    args = parser.parse_args(argv)
    app = create_app(AppConfig(app_env="test")__DB_ARG__)
    text = render(app.openapi())
    current = TARGET.read_text(encoding="utf-8") if TARGET.is_file() else ""
    if args.check:
        print("✅ api_types.js 是最新的" if current == text else "❌ api_types.js 過時：執行 gen_api_types")
        return 0 if current == text else 1
    TARGET.write_text(text, encoding="utf-8")
    logger.info("wrote %s", TARGET)
    print(f"✅ 已寫入 {TARGET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def _write(path: Path, content: str) -> None:
    """Write a UTF-8 file, creating parent folders.

    Args:
        path: Destination.
        content: Text.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def scaffold_web_api_tools(target_dir: Path, pkg: str, with_db: bool) -> None:
    """Write the acceptance server, browser E2E test, snapshot and type tools.

    Args:
        target_dir: Project root.
        pkg: Package name.
        with_db: The app needs a database (a temporary SQLite file is created for it).
    """
    entry = target_dir / "src" / pkg / "entrypoints"
    db_imports = (f"\nfrom {pkg}.adapters.db.base import Base\nfrom {pkg}.adapters.db.session import create_db_engine, "
                  "make_session_factory") if with_db else ""
    acceptance = ACCEPTANCE_PY.replace("__DB_IMPORTS__", db_imports)
    if with_db:
        acceptance = acceptance.replace("__DB_CONFIG__", ', database_url=f"sqlite:///{Path(tmp) / \'app.db\'}"').replace(
            "        app = create_app(config__DB_ARG__)",
            "        engine = create_db_engine(config.database_url)\n        Base.metadata.create_all(engine)\n"
            "        app = create_app(config, make_session_factory(engine))")
    acceptance = acceptance.replace("__DB_CONFIG__", "").replace("__DB_ARG__", "")
    types_arg = ', make_session_factory(create_db_engine("sqlite://"))' if with_db else ""
    types_imports = f"\nfrom {pkg}.adapters.db.session import create_db_engine, make_session_factory" if with_db else ""
    files = {
        entry / "acceptance.py": acceptance,
        entry / "ui_snapshots.py": SNAPSHOTS_PY,
        entry / "gen_api_types.py": API_TYPES_PY.replace("__DB_IMPORTS__", types_imports).replace("__DB_ARG__", types_arg),
        target_dir / "tests" / "e2e" / "__init__.py": '"""Browser end-to-end tests (run with [commands] e2e, not with the unit tests)."""\n',
        target_dir / "tests" / "e2e" / "browser_csp.py": E2E_TEST,
        entry / "http" / "run_events.py": RUN_EVENTS_PY,
        target_dir / "web" / "runs.js": RUNS_JS,
    }
    for path, text in files.items():
        _write(path, text.replace("__PKG__", pkg))
    _add_run_events_router(entry / "http" / "app.py", pkg)
    index = target_dir / "web" / "index.html"
    if with_db and index.is_file():  # preferences live on the server (SPEC-003 R5.2)
        index.write_text(index.read_text(encoding="utf-8").replace('data-prefs="local"', 'data-prefs="server"'), encoding="utf-8")
    logger.debug("web+api tools written for %s", pkg)


def _add_run_events_router(app_py: Path, pkg: str) -> None:
    """Import and include the run progress router in the generated `create_app()` (SPEC-014 R1).

    Args:
        app_py: The project's `entrypoints/http/app.py`.
        pkg: Package name.
    """
    text = app_py.read_text(encoding="utf-8")
    platform = f"from {pkg}.entrypoints.http.platform import install_platform\n"
    text = text.replace(platform, platform + f"from {pkg}.entrypoints.http.run_events import build_run_events_router\n", 1)
    text = re.sub(r"(    app\.include_router\(build_greeting_router\([^\n]*\)\)\n)",
                  r"\1    app.include_router(build_run_events_router(config))  # run progress over SSE (SPEC-014)\n", text, count=1)
    app_py.write_text(text, encoding="utf-8")
