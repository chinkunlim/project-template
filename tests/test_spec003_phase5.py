#!/usr/bin/env python3
"""Acceptance tests for SPEC-003 phase 5 (web and API modules: R5.1–R5.9, S14, S21, S41).

The checks that need the generated project's own dependencies (FastAPI app, SQLAlchemy, uv) run
only with `TEMPLATE_UV_TESTS=1`; everything else is offline and uses the standard library.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "skills" / "frontend-design" / "scripts"))

import frontend_tool  # noqa: E402
import taste_auditor  # noqa: E402

from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)
ENV = {"TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1",
       "GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@example.com"}
CACHE = Path(tempfile.mkdtemp(prefix="spec003p5-"))


def full_project() -> Path:
    """An `api + web + db` project, scaffolded once for the module.

    Returns:
        Project root.
    """
    root = CACHE / "fullapp"
    if not root.is_dir():
        for key, value in ENV.items():
            os.environ.setdefault(key, value)
        scaffold_project(root, "fullapp", stack="python", addons=["api", "web", "db"])
    return root


def copy_project(name: str) -> Path:
    """Copy the shared project without its `.git` (background git jobs may be writing there) and commit it.

    Args:
        name: Folder name of the copy.

    Returns:
        The copy's root.
    """
    root = CACHE / name
    shutil.copytree(full_project(), root, ignore=shutil.ignore_patterns(".git"), dirs_exist_ok=True)
    for cmd in (["git", "init", "-q"], ["git", "add", "-A"], ["git", "commit", "-q", "--no-verify", "-m", "chore: copy"]):
        subprocess.run(cmd, cwd=root, capture_output=True, check=False, env={**os.environ, **ENV})
    return root


def run(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run a command with the test environment.

    Args:
        cwd: Working directory.
        *args: Command; a leading `.py` script or `-m` runs with this Python.

    Returns:
        Completed process.
    """
    cmd = [sys.executable, *args] if args[0].endswith(".py") or args[0] == "-m" else list(args)
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False, env={**os.environ, **ENV})


def load_module(path: Path, name: str):  # noqa: ANN201 - returns a module object
    """Import one generated module by path (for stdlib-only modules).

    Args:
        path: Python file.
        name: Module name to register.

    Returns:
        The module.
    """
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class GeneratedFilesTest(unittest.TestCase):
    """R5.1–R5.8: what an `api + web + db` project receives."""

    def test_platform_modules_exist_and_parse(self) -> None:
        """Composition root, error format, security, resources, data platform, scheduler: all valid Python."""
        root = full_project()
        pkg = root / "src" / "fullapp"
        expected = [
            "entrypoints/composition.py", "entrypoints/resources.py", "entrypoints/mcp_confirm.py",
            "entrypoints/http/errors.py", "entrypoints/http/security.py", "entrypoints/http/platform.py",
            "entrypoints/http/data_platform.py", "entrypoints/scheduler.py", "entrypoints/data_cli.py",
            "entrypoints/acceptance.py", "entrypoints/ui_snapshots.py", "entrypoints/gen_api_types.py",
            "domain/errors.py", "adapters/db/types.py", "adapters/db/jobs.py", "adapters/db/backup.py",
            "adapters/db/transfer.py", "adapters/db/retention.py", "adapters/db/preferences.py",
        ]
        for rel in expected:
            ast.parse((pkg / rel).read_text(encoding="utf-8"), filename=rel)
        for path in [*root.glob("src/**/*.py"), *root.glob("tests/**/*.py"), *root.glob("alembic/**/*.py")]:
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))

    def test_strict_csp_and_peripherals_off(self) -> None:
        """S14 / R5.4: the response headers allow only the page's own scripts and styles; peripherals are off.

        @spec SPEC-003 S14
        """
        text = (full_project() / "src" / "fullapp" / "entrypoints" / "http" / "security.py").read_text(encoding="utf-8")
        self.assertIn("script-src 'self'", text)
        self.assertIn("style-src 'self'", text)
        self.assertIn("camera=()", text)

    def test_web_rules_pass_and_catch_violations(self) -> None:
        """R5.4, R5.7: the generated page passes its CSP and picker rules; an inline handler fails them."""
        root = copy_project("webrules")
        ok = run(root, "-m", "unittest", "tests.test_web_rules", "tests.test_path_pickers")
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        index = root / "web" / "index.html"
        index.write_text(index.read_text(encoding="utf-8").replace("<main id=\"main\">", '<main id="main" onclick="x()">'),
                         encoding="utf-8")
        (root / "web" / "path.html").write_text('<input type="text" name="output_path">', encoding="utf-8")
        bad = run(root, "-m", "unittest", "tests.test_web_rules", "tests.test_path_pickers")
        self.assertNotEqual(bad.returncode, 0)

    def test_browser_e2e_wired_into_ci(self) -> None:
        """S14 / R5.7: the browser test exists, `[commands] e2e` runs it, CI installs Chromium for it."""
        root = full_project()
        self.assertIn("0 CSP violations", (root / "tests" / "e2e" / "browser_csp.py").read_text(encoding="utf-8"))
        self.assertIn('e2e = "uv run --with playwright', (root / ".agents" / "project.toml").read_text(encoding="utf-8"))
        ci = (root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("\n  e2e:\n", ci)
        self.assertIn("playwright install --with-deps chromium", ci)

    def test_settings_env_and_launch_config(self) -> None:
        """R5.6, R5.2, R5.8: access mode, limits, retention and backups are settings; preview can start the server."""
        root = full_project()
        env = (root / ".env.example").read_text(encoding="utf-8")
        for key in ("ACCESS_MODE=open", "ACCESS_TOKEN=", "MAX_REQUEST_BYTES=", "RETENTION_DAYS=0", "BACKUP_OFFSITE_DIR="):
            self.assertIn(key, env)
        launch = json.loads((root / ".claude" / "launch.json").read_text(encoding="utf-8"))
        self.assertEqual(launch["configurations"][0]["runtimeArgs"], ["run", "fullapp-server"])
        self.assertTrue((root / ".vscode" / "mcp.json").is_file())
        self.assertIn('data-prefs="server"', (root / "web" / "index.html").read_text(encoding="utf-8"))

    def test_backup_refuses_synced_folders_and_drills(self) -> None:
        """R5.2: backups use the SQLite backup API, pass a drill, and never go to iCloud."""
        backup = load_module(full_project() / "src" / "fullapp" / "adapters" / "db" / "backup.py", "gen_backup")
        db = CACHE / "drill" / "app.db"
        db.parent.mkdir(parents=True, exist_ok=True)
        import sqlite3

        with sqlite3.connect(db) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS t (x INTEGER)")
            conn.execute("INSERT INTO t VALUES (1)")
        copy = backup.backup(f"sqlite:///{db}", CACHE / "drill" / "backups")
        self.assertEqual(backup.drill(copy)["t"], 1)
        with self.assertRaises(ValueError):
            backup.refuse_synced_folder(Path.home() / "Library" / "Mobile Documents" / "com~apple~CloudDocs" / "b")


class ResourceGeneratorTest(unittest.TestCase):
    """S41 / R8.19: `agentctl resource new` creates every layer and registers it."""

    def test_s41_resource_through_every_layer(self) -> None:
        """S41: service, HTTP routes, MCP tools with confirm, web calls and tests appear and are registered.

        @spec SPEC-003 S41
        """
        root = copy_project("resource")
        dry = run(root, "scripts/agentctl.py", "resource", "new", "notes", "--dry-run")
        self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
        self.assertFalse((root / "src" / "fullapp" / "services" / "notes.py").exists())
        res = run(root, "scripts/agentctl.py", "resource", "new", "notes")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        pkg = root / "src" / "fullapp"
        for rel in ("domain/notes.py", "adapters/notes_store.py", "services/notes.py", "entrypoints/http/routes_notes.py",
                    "entrypoints/mcp_tools_notes.py"):
            ast.parse((pkg / rel).read_text(encoding="utf-8"))
        self.assertIn("confirm: bool = False", (pkg / "entrypoints" / "mcp_tools_notes.py").read_text(encoding="utf-8"))
        self.assertIn('tags=["tools"]', (pkg / "entrypoints" / "http" / "routes_notes.py").read_text(encoding="utf-8"))
        self.assertTrue((root / "web" / "api_notes.js").read_text(encoding="utf-8").startswith("// @ts-check"))
        self.assertTrue((root / "tests" / "test_notes.py").is_file())
        self.assertIn('RESOURCE_NAMES: list[str] = ["notes"]', (pkg / "entrypoints" / "resources.py").read_text(encoding="utf-8"))
        again = run(root, "scripts/agentctl.py", "resource", "new", "notes")
        self.assertEqual(again.returncode, 1)

    def test_resource_needs_an_api_project(self) -> None:
        """S41: projects without `--with api` are refused."""
        root = CACHE / "plain"
        if not root.is_dir():
            scaffold_project(root, "plain", stack="python")
        res = run(root, "scripts/agentctl.py", "resource", "new", "notes")
        self.assertEqual(res.returncode, 2)

    @unittest.skipUnless(os.environ.get("TEMPLATE_UV_TESTS"), "set TEMPLATE_UV_TESTS=1 (needs network for uv sync)")
    def test_generated_project_passes_its_own_checks(self) -> None:
        """S41, S14: after `resource new`, the project's ruff, mypy, tests and agentctl check pass."""
        root = copy_project("uvrun")
        for cmd in (["uv", "sync", "-q"], [sys.executable, "scripts/agentctl.py", "resource", "new", "notes"],
                    ["uv", "run", "python", "-m", "unittest", "discover", "-s", "tests", "-t", "."],
                    ["uv", "run", "alembic", "upgrade", "head"], [sys.executable, "scripts/agentctl.py", "check"]):
            res = subprocess.run(cmd, cwd=root, capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, f"{cmd}: {res.stdout[-2000:]}{res.stderr[-2000:]}")


class DesignReviewTest(unittest.TestCase):
    """S21 / R5.7, R5.9: design review and the prototype gallery."""

    def test_s21_spacing_and_contrast_are_reported_with_their_rules(self) -> None:
        """S21: `margin: 13px` and 3:1 text are both listed, each with the design rule.

        @spec SPEC-003 S21
        """
        folder = CACHE / "s21"
        folder.mkdir(exist_ok=True)
        (folder / "style.css").write_text(
            ":root { --ink: #949494; --paper: #ffffff; }\n.card { margin: 13px; color: var(--ink); background: var(--paper); }\n",
            encoding="utf-8")
        _score, findings = taste_auditor.audit_directory(folder)
        messages = " ".join(f["message"] for f in findings)
        self.assertIn("13px", messages)
        self.assertIn("8pt", messages)
        self.assertIn("4.5:1", messages)

    def test_generated_page_scores_full_marks(self) -> None:
        """R5.9: the generated page itself has no spacing, contrast or slop findings (dark mode included)."""
        score, findings = taste_auditor.audit_directory(full_project() / "web")
        self.assertEqual((score, findings), (100, []))

    def test_prototype_gallery(self) -> None:
        """R5.7: three prototypes appear side by side in sandboxed frames."""
        folder = CACHE / "mockups"
        folder.mkdir(exist_ok=True)
        for name in ("a", "b", "c"):
            (folder / f"proto-{name}.html").write_text(f"<h1>{name}</h1>", encoding="utf-8")
        page = frontend_tool.render_gallery(folder)
        self.assertEqual(page.count('<iframe sandbox=""'), 3)


def tearDownModule() -> None:
    """Delete the scaffolded projects."""
    shutil.rmtree(CACHE, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
