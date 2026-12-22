#!/usr/bin/env python3
"""SPEC-015: api-adapter-scaffold generates a browser login adapter that follows RULE-CODE-090–096 (ROADMAP R-06)."""
from __future__ import annotations

import importlib
import logging
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))

from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)
TEST_ENV = {
    "GIT_AUTHOR_NAME": "Template Test", "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Template Test", "GIT_COMMITTER_EMAIL": "test@example.com",
    "TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1",
}
SCAFFOLD = ".agents/skills/api-adapter-scaffold/scripts/scaffold_adapter.py"


def run(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run a Python script or module in a project.

    Args:
        cwd: Project root.
        *args: Arguments after the interpreter.

    Returns:
        The completed process.
    """
    return subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, text=True, check=False, env={**os.environ, **TEST_ENV})


class BrowserAdapterTest(unittest.TestCase):
    """R1–R8 on one generated project."""

    @classmethod
    def setUpClass(cls) -> None:
        """Scaffold a python project and generate the `portal` browser adapter in it."""
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name) / "web_reader"
        with mock.patch.dict(os.environ, TEST_ENV):
            scaffold_project(cls.root, "web_reader", stack="python")
        cls.made = run(cls.root, SCAFFOLD, "--name", "portal", "--with", "browser")
        sys.path.insert(0, str(cls.root / "src"))
        cls.session = importlib.import_module("web_reader.adapters.browser.portal_session") if cls.made.returncode == 0 else None

    @classmethod
    def tearDownClass(cls) -> None:
        """Remove the project."""
        cls.tmp.cleanup()

    def profile(self, folder: Path):  # noqa: ANN201 - the generated class is only known at run time
        """A profile for `portal.example.com` with one core cookie.

        Args:
            folder: Login folder.

        Returns:
            The generated `ChromeProfile`.
        """
        return self.session.ChromeProfile(folder, 9333, "portal.example.com", ("sid",))

    def test_generates_files_that_pass_their_tests_and_check(self) -> None:
        """@spec SPEC-015 S1: session, selectors and test files; the generated test and the project's check pass."""
        self.assertEqual(self.made.returncode, 0, self.made.stdout + self.made.stderr)
        folder = self.root / "src" / "web_reader" / "adapters" / "browser"
        for name in ("portal_session.py", "portal_selectors.py"):
            self.assertTrue((folder / name).is_file(), name)
        self.assertTrue((self.root / "tests" / "test_portal_session.py").is_file())
        tests = run(self.root, "-m", "unittest", "tests.test_portal_session", "-v")
        self.assertEqual(tests.returncode, 0, tests.stdout + tests.stderr)
        check = run(self.root, "scripts/agentctl.py", "check")
        self.assertEqual(check.returncode, 0, check.stdout[-3000:] + check.stderr[-1000:])

    def test_state_replaced_only_after_verification(self) -> None:
        """@spec SPEC-015 S2: a failed verification keeps the old file and leaves no temp file; a passed one replaces it (600)."""
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "state.json"
            target.write_text("old", encoding="utf-8")
            self.assertFalse(self.session.save_state_verified("new", target, lambda path: False))
            self.assertEqual(target.read_text(encoding="utf-8"), "old")
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ["state.json"])
            self.assertTrue(self.session.save_state_verified("new", target, lambda path: path.read_text(encoding="utf-8") == "new"))
            self.assertEqual(target.read_text(encoding="utf-8"), "new")
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)

    def test_login_status(self) -> None:
        """@spec SPEC-015 S3: ready, expired and missing come from the core cookie, its expiry and its domain."""
        profile = self.profile(Path("unused"))
        cookie = {"name": "sid", "domain": ".portal.example.com", "expires": 2000.0}
        self.assertEqual(self.session.login_status([cookie], profile, now=1000.0), "ready")
        self.assertEqual(self.session.login_status([cookie], profile, now=3000.0), "expired")
        self.assertEqual(self.session.login_status([{**cookie, "domain": "other.com"}], profile, now=1000.0), "missing")
        self.assertEqual(self.session.login_status([], profile, now=1000.0), "missing")

    def test_chrome_command_and_challenge(self) -> None:
        """@spec SPEC-015 S4: own profile folder (700) and debug port, no automation flags; two clean checks in a row pass."""
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "browser" / "portal"
            args = self.session.chrome_command(self.profile(folder), "chrome")
            self.assertEqual(stat.S_IMODE(folder.stat().st_mode), 0o700)
        self.assertIn(f"--user-data-dir={folder}", args)
        self.assertIn("--remote-debugging-port=9333", args)
        self.assertFalse([a for a in args if "automation" in a or "headless" in a], args)
        self.assertFalse(self.session.challenge_cleared([True, False]))
        self.assertTrue(self.session.challenge_cleared([True, False, False]))


class PlainAdapterTest(unittest.TestCase):
    """R1: without --with the scaffold is unchanged."""

    def test_plain_adapter_unchanged(self) -> None:
        """@spec SPEC-015 S5: `--name brave_search` alone still makes the API adapter, fixture and test only."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "plain"
            with mock.patch.dict(os.environ, TEST_ENV):
                scaffold_project(root, "plain", stack="python")
            res = run(root, SCAFFOLD, "--name", "brave_search")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertTrue((root / "src" / "plain" / "adapters" / "search" / "brave_search_adapter.py").is_file())
            self.assertFalse((root / "src" / "plain" / "adapters" / "browser").exists())


if __name__ == "__main__":
    unittest.main()
