#!/usr/bin/env python3
"""ISSUE-073: CI measures the framework (.agents, child processes included) and the minimums only go up."""

from __future__ import annotations

import logging
import sys
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))

from project_config import load_config  # noqa: E402

logger = logging.getLogger(__name__)
FLOORS = {"coverage_min": 69, ".agents/": 62, "src/": 79}  # 2026-12-25; raise with the config, never lower


class FrameworkCoverageTest(unittest.TestCase):
    """The template's CI and coverage settings."""

    def test_ci_measures_the_framework_with_child_processes(self) -> None:
        """CI runs coverage on src and .agents and combines the child-process data before the gate."""
        ci = (TEMPLATE_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("--source=src,.agents", ci)
        self.assertIn("coverage combine", ci)
        self.assertIn("macos-latest", ci)
        pyproject = (TEMPLATE_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('patch = ["subprocess"]', pyproject)

    def test_coverage_data_stays_out_of_the_working_tree(self) -> None:
        """ISSUE-074: child processes' `.coverage.*` files go outside the checkout, and git ignores them."""
        ci = (TEMPLATE_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("COVERAGE_FILE: ${{ runner.temp }}/", ci)
        ignore = (TEMPLATE_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn(".coverage.*", ignore)

    def test_minimums_do_not_go_down(self) -> None:
        """coverage_min and the per-folder minimums stay at or above the recorded floors."""
        testing = load_config(TEMPLATE_ROOT)["testing"]
        self.assertGreaterEqual(int(testing["coverage_min"]), FLOORS["coverage_min"])
        modules = testing.get("coverage_modules", {})
        for prefix in (".agents/", "src/"):
            self.assertGreaterEqual(int(modules.get(prefix, 0)), FLOORS[prefix], prefix)


if __name__ == "__main__":
    unittest.main()
