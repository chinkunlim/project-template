#!/usr/bin/env python3
"""SPEC-006: the template hub page runs under the same strict CSP as the `--with web` template."""

from __future__ import annotations

import logging
import re
import sys
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))

from tests.test_web_launcher import _asgi_call  # noqa: E402

logger = logging.getLogger(__name__)
WEB = TEMPLATE_ROOT / "src" / "project_template" / "entrypoints" / "web"
HEADERS = ("content-security-policy", "x-content-type-options", "referrer-policy", "x-frame-options", "permissions-policy")
# Inline code and styles that `script-src 'self'; style-src 'self'` would block, plus banned dialogs and eval.
FORBIDDEN = [
    (re.compile(r"<script(?![^>]*\bsrc=)[^>]*>"), "內嵌 <script>"),
    (re.compile(r"<style\b"), "<style> 標籤"),
    (re.compile(r"""\sstyle\s*=\s*["']"""), "style= 屬性"),
    (re.compile(r"""\son[a-z]+\s*=\s*["']"""), "on<事件>= 屬性"),
    (re.compile(r"(?<![\w.$])(confirm|alert|prompt)\s*\("), "confirm/alert/prompt"),
    (re.compile(r"\beval\s*\(|new\s+Function\s*\("), "eval / new Function"),
]


def inline_violations(name: str, text: str) -> list[str]:
    """List the lines a strict CSP would block or that use banned dialogs.

    Args:
        name: File name shown in each message.
        text: File content.

    Returns:
        Messages like `index.html:12 style= 屬性`; empty when the file is clean.
    """
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        found += [f"{name}:{number} {label}" for pattern, label in FORBIDDEN if pattern.search(line)]
    return found


def page_scripts() -> str:
    """All page modules joined (app.js imports the others).

    Returns:
        The text of every `web/*.js`.
    """
    return "\n".join(path.read_text(encoding="utf-8") for path in sorted(WEB.glob("*.js")))


def hub_app() -> object:
    """Build the hub app.

    Returns:
        The FastAPI application.
    """
    from project_template.entrypoints.web_ui import create_app

    return create_app()


class SecurityHeadersTest(unittest.TestCase):
    """R1, R1.1: every hub response carries the security headers; /docs alone is relaxed (ADR-009)."""

    def test_every_response_has_the_headers(self) -> None:
        """S1: page, JSON API, static file and a missing path all carry the five headers.

        @spec SPEC-006 S1
        """
        app = hub_app()
        for path in ("/", "/api/info", "/app.js", "/no-such-path"):
            _, headers, _ = _asgi_call(app, "GET", path)
            for name in HEADERS:
                self.assertIn(name, headers, f"{path} 缺少 {name}")
            csp = headers["content-security-policy"]
            self.assertIn("script-src 'self';", csp, path)
            self.assertIn("style-src 'self';", csp, path)

    def test_docs_page_is_relaxed_only_for_fastapi_assets(self) -> None:
        """ADR-009: /docs allows the Swagger UI CDN and its inline start-up script; nothing else does."""
        app = hub_app()
        status, headers, body = _asgi_call(app, "GET", "/docs")
        self.assertEqual(status, 200)
        csp = headers["content-security-policy"]
        for url in re.findall(r"https://cdn\.jsdelivr\.net/npm/swagger-ui-dist[^\"']+", body.decode("utf-8")):
            self.assertIn("https://cdn.jsdelivr.net", csp, url)
        self.assertIn("'unsafe-inline'", csp)
        _, page_headers, _ = _asgi_call(app, "GET", "/")
        self.assertNotIn("unsafe-inline", page_headers["content-security-policy"])
        self.assertNotIn("jsdelivr", page_headers["content-security-policy"])

    def test_csp_matches_the_web_template(self) -> None:
        """S2: the hub CSP is the same text as the `--with web` template's `CSP` constant.

        @spec SPEC-006 S2
        """
        from project_template.entrypoints.web_ui import HUB_CSP

        source = (TEMPLATE_ROOT / "src" / "project_template" / "packs" / "api_http_templates.py").read_text(encoding="utf-8")
        match = re.search(r"^CSP = \(\n(.*?)\n\)", source, re.M | re.S)
        self.assertIsNotNone(match)
        template_csp = "".join(re.findall(r'"([^"]*)"', match.group(1)))
        self.assertEqual(HUB_CSP, template_csp)

    def test_mcp_and_openapi_still_work(self) -> None:
        """S6: /openapi.json is served; the existing hub tests cover the API and MCP routes.

        @spec SPEC-006 S6
        """
        status, headers, body = _asgi_call(hub_app(), "GET", "/openapi.json")
        self.assertEqual(status, 200, body[:200])
        self.assertIn("content-security-policy", headers)


class PageFilesTest(unittest.TestCase):
    """R2–R5: the page is split into files and has no inline code, styles or native dialogs."""

    def test_page_loads_split_files(self) -> None:
        """S3: index.html loads /app.js as a module and /app.css; page files are revalidated, other names 404.

        Covers the routes `GET /{name}.js` and `GET /{name}.css` (entrypoints/page_routes.py).

        @spec SPEC-006 S3
        """
        app = hub_app()
        _, _, body = _asgi_call(app, "GET", "/")
        html = body.decode("utf-8")
        self.assertIn('<script type="module" src="/app.js"></script>', html)
        self.assertIn('<link rel="stylesheet" href="/app.css">', html)
        for path, kind in (("/app.js", "text/javascript"), ("/core.js", "text/javascript"), ("/app.css", "text/css")):
            status, headers, _ = _asgi_call(app, "GET", path)
            self.assertEqual(status, 200, path)
            self.assertEqual(headers.get("cache-control"), "no-cache", path)
            self.assertTrue(headers.get("content-type", "").startswith(kind), headers.get("content-type"))
        for path in ("/no-such-module.js", "/Core.js", "/..%2Fweb_ui.js"):
            status, _, _ = _asgi_call(app, "GET", path)
            self.assertEqual(status, 404, path)

    def test_no_inline_code_or_styles(self) -> None:
        """S4: none of the page files has inline scripts, styles, handlers or eval; a planted line fails.

        @spec SPEC-006 S4
        """
        found = []
        names = ["index.html", "app.css", *sorted(p.name for p in WEB.glob("*.js"))]
        self.assertIn("app.js", names)
        for name in names:
            found += inline_violations(name, (WEB / name).read_text(encoding="utf-8"))
        self.assertEqual(found, [])
        self.assertEqual(inline_violations("x.html", 'ok\n<p style="color:red">'), ["x.html:2 style= 屬性"])
        self.assertEqual(inline_violations("x.js", "if (!confirm('go?')) return;"), ["x.js:1 confirm/alert/prompt"])

    def test_confirmation_uses_a_page_dialog(self) -> None:
        """S5: no native confirm/alert/prompt; index.html has the confirm <dialog> and app.js defines ask().

        @spec SPEC-006 S5
        """
        script = page_scripts()
        self.assertIsNone(re.search(r"(?<![\w.$])(confirm|alert|prompt)\s*\(", script))
        self.assertRegex(script, r"function ask\(")
        self.assertIn('<dialog id="ask"', (WEB / "index.html").read_text(encoding="utf-8"))


    def test_every_dialog_can_be_closed(self) -> None:
        """S7 (automated part): every <dialog> has a close button wired in app.js; Esc on ask() answers false.

        The browser run (CSP violations 0, console errors 0 across all tabs and dialogs) is recorded in TASK-014.

        @spec SPEC-006 S7
        """
        html = (WEB / "index.html").read_text(encoding="utf-8")
        script = page_scripts()
        closers = {"browser": "b-cancel", "ask": "ask-no", "web-log-dialog": "wl-close"}
        self.assertEqual(sorted(re.findall(r'<dialog id="([^"]+)"', html)), sorted(closers))
        for dialog, button in closers.items():
            self.assertIn(f'id="{button}"', html, dialog)
            self.assertIn(f'$("{button}").onclick', script, dialog)
        self.assertRegex(script, r"oncancel = \(event\) => \{ event\.preventDefault\(\); finish\(false\); \}")

if __name__ == "__main__":
    unittest.main()
