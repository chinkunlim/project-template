#!/usr/bin/env python3
"""ISSUE-068: skipped tests and checks are not reported as passed (no `.venv` yet in a new project)."""

from __future__ import annotations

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

from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)


class SkippedIsNotPassedTest(unittest.TestCase):
    """A freshly generated Python project before `setup --install`."""

    @classmethod
    def setUpClass(cls) -> None:
        """Generate the project (no .venv)."""
        cls.base = Path(tempfile.mkdtemp(prefix="issue068-"))
        cls.root = cls.base / "app"
        scaffold_project(cls.root, "app", init_git_repo=False)
        cls.env = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT")}

    @classmethod
    def tearDownClass(cls) -> None:
        """Remove the project."""
        shutil.rmtree(cls.base, True)

    def agentctl(self, *args: str) -> subprocess.CompletedProcess:
        """Run the project's agentctl.

        Args:
            *args: agentctl arguments.

        Returns:
            The finished process.
        """
        return subprocess.run([sys.executable, "scripts/agentctl.py", *args], cwd=self.root, env=self.env,
                              capture_output=True, text=True, check=False)

    def test_tests_that_cannot_run_fail(self) -> None:
        """`agentctl test` with a test command but no .venv: not passed, says how to fix."""
        self.assertFalse((self.root / ".venv").exists())
        res = self.agentctl("test")
        self.assertNotEqual(res.returncode, 0, res.stdout)
        self.assertNotIn("測試通過", res.stdout)
        self.assertIn("setup --install", res.stdout + res.stderr)
        data = json.loads(self.agentctl("test", "--json").stdout)
        self.assertFalse(data["ok"])

    def test_check_does_not_say_all_passed_when_it_skipped(self) -> None:
        """`agentctl check` lists the skipped gates instead of "全部通過"."""
        res = self.agentctl("check")
        self.assertNotIn("全部通過", res.stdout)
        self.assertIn("略過", res.stdout)
        self.assertIn("lint", res.stdout)


if __name__ == "__main__":
    unittest.main()
