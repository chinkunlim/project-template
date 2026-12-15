"""Strict-CSP front end for `--with web` projects, and the static tests that keep it that way (SPEC-003 R5.4–R5.7).

Purpose:
    Replaces the starter page with the CSP-safe version (`web_platform_templates`), adds the DOM,
    safety, state, picker and preference modules, marks every script `// @ts-check`, and (for
    Python projects) writes two offline tests: `test_web_rules.py` (no inline script/style/handler,
    no alert/confirm/prompt, no interpolated innerHTML) and `test_path_pickers.py` (path fields
    are chosen with a picker, never typed).
"""
from __future__ import annotations

import logging
from pathlib import Path

from project_template.packs.web_platform_templates import (
    API_JSON_JS,
    APP_JS,
    DOM_JS,
    INDEX_HTML,
    PICKERS_JS,
    PREFS_JS,
    SAFE_JS,
    STATES_JS,
    STYLES_EXTRA,
    WEB_GUIDE,
)

logger = logging.getLogger(__name__)

WEB_RULES_TEST = '''"""Static rules for the web page under a strict CSP (SPEC-003 R5.4, R5.5).

@spec SPEC-003 S14
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

WEB_DIR = Path(__file__).resolve().parents[1] / "web"


def pages() -> dict[str, str]:
    """Every HTML and JS file of the page (vendor files excluded).

    Returns:
        File name -> text.
    """
    files = [*WEB_DIR.glob("*.html"), *WEB_DIR.glob("*.js")]
    return {p.name: strip_comments(p.read_text(encoding="utf-8")) for p in files}


def strip_comments(text: str) -> str:
    """Remove HTML and JS comments, so rules apply to code, not to its documentation.

    Args:
        text: HTML or JavaScript source.

    Returns:
        The source without comments (`// @ts-check` on the first line is kept).
    """
    head = "// @ts-check\\n" if text.startswith("// @ts-check") else ""
    text = re.sub(r"<!--.*?-->|/\\*.*?\\*/", "", text, flags=re.S)
    return head + re.sub(r"(?m)^\\s*//.*$", "", text)


class WebRulesTest(unittest.TestCase):
    """Things a strict Content-Security-Policy would block, caught before the browser does."""

    def test_no_inline_script_style_or_handlers(self) -> None:
        """HTML has no inline <script> body, style attribute or on*= handler."""
        for name, text in pages().items():
            if not name.endswith(".html"):
                continue
            self.assertIsNone(re.search(r"<script(?![^>]*\\bsrc=)[^>]*>\\s*\\S", text), name)
            self.assertIsNone(re.search(r"\\sstyle\\s*=", text), name)
            self.assertIsNone(re.search(r"\\son[a-z]+\\s*=", text), name)
            self.assertIsNone(re.search(r"<style", text), name)

    def test_no_blocking_dialogs(self) -> None:
        """alert(), confirm() and prompt() are not used (use <dialog> or an inline message)."""
        for name, text in pages().items():
            self.assertIsNone(re.search(r"(?<![\\w.])(alert|confirm|prompt)\\(", text), name)

    def test_no_interpolated_inner_html(self) -> None:
        """innerHTML is never built from template strings (use textContent or safe.js)."""
        for name, text in pages().items():
            self.assertIsNone(re.search(r"innerHTML\\s*\\+?=\\s*`[^`]*\\$\\{", text), name)

    def test_scripts_are_type_checked(self) -> None:
        """Every script starts with // @ts-check."""
        for name, text in pages().items():
            if name.endswith(".js"):
                self.assertTrue(text.startswith("// @ts-check"), name)

    def test_every_action_has_a_handler(self) -> None:
        """Each data-on-* action in HTML is a handler name passed to bindActions in some script."""
        html = "".join(t for n, t in pages().items() if n.endswith(".html"))
        js = "".join(t for n, t in pages().items() if n.endswith(".js"))
        bound = set(re.findall(r"bindActions\\(\\{([^}]*)\\}", js, re.S))
        names = {n.strip().split(":")[0] for block in bound for n in block.split(",") if n.strip()}
        for action in re.findall(r'data-on-[a-z]+="([^"]+)"', html):
            self.assertIn(action, names)


if __name__ == "__main__":
    unittest.main()
'''

PATH_PICKERS_TEST = '''"""Path fields are chosen with a picker, never typed (SPEC-003 R5.7).

A typed path breaks on another computer and invites mistakes; `web/pickers.js` opens the system
chooser instead.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

WEB_DIR = Path(__file__).resolve().parents[1] / "web"
PATH_WORDS = re.compile(r"(path|dir|folder|資料夾|路徑)", re.I)


class PathPickersTest(unittest.TestCase):
    """No text input asks for a file or folder path."""

    def test_no_typed_path_fields(self) -> None:
        """Text inputs whose name, id or label mentions a path are not allowed."""
        for page in WEB_DIR.glob("*.html"):
            for tag in re.findall(r"<input[^>]*>", page.read_text(encoding="utf-8")):
                if re.search(r'type="(text|search|url)"', tag) or "type=" not in tag:
                    self.assertIsNone(PATH_WORDS.search(tag), f"{page.name}: {tag}")

    def test_pickers_exist(self) -> None:
        """The picker helpers are available."""
        text = (WEB_DIR / "pickers.js").read_text(encoding="utf-8")
        self.assertIn("export function pickFiles", text)
        self.assertIn("export function pickFolder", text)


if __name__ == "__main__":
    unittest.main()
'''


def _write(path: Path, content: str) -> None:
    """Write a UTF-8 file, creating parent folders.

    Args:
        path: Destination.
        content: Text.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _type_checked(text: str) -> str:
    """Put `// @ts-check` on the first line of a script.

    Args:
        text: JavaScript source.

    Returns:
        The source with the directive first.
    """
    return text if text.startswith("// @ts-check") else "// @ts-check\n" + text


def scaffold_web_platform(target_dir: Path, project_name: str) -> None:
    """Write the strict-CSP page and its helper modules into `web/`.

    Args:
        target_dir: Project root (the starter `web/` already exists).
        project_name: Name shown in the page.
    """
    web = target_dir / "web"
    _write(web / "index.html", INDEX_HTML.replace("__NAME__", project_name).replace("__PREFS__", "local"))
    _write(web / "app.js", APP_JS)
    modules = {"dom.js": DOM_JS, "safe.js": SAFE_JS, "states.js": STATES_JS, "pickers.js": PICKERS_JS, "prefs.js": PREFS_JS}
    for name, text in modules.items():
        _write(web / name, text)
    client = web / "api_client.js"
    _write(client, _type_checked(client.read_text(encoding="utf-8")).rstrip("\n") + "\n" + API_JSON_JS)
    log = web / "logger.js"
    _write(log, _type_checked(log.read_text(encoding="utf-8")))
    styles = web / "styles.css"
    _write(styles, styles.read_text(encoding="utf-8").rstrip("\n") + "\n" + STYLES_EXTRA)
    _write(web / "WEB.md", WEB_GUIDE)
    logger.debug("strict-CSP web page written for %s", project_name)


def web_rule_tests() -> dict[str, str]:
    """The offline web tests for Python projects.

    Returns:
        Repo path -> test source.
    """
    return {"tests/test_web_rules.py": WEB_RULES_TEST, "tests/test_path_pickers.py": PATH_PICKERS_TEST}
