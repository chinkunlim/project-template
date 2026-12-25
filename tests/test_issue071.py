#!/usr/bin/env python3
"""ISSUE-071: template-only commands are not installed into projects or listed there."""

from __future__ import annotations

import logging
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))

import framework_install  # noqa: E402

from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)


class TemplateOnlyTest(unittest.TestCase):
    """probe_cmd.py stays in the template."""

    def test_not_in_the_file_map(self) -> None:
        """The framework file map leaves template-only scripts out."""
        mapping = framework_install.framework_file_map(TEMPLATE_ROOT, [])
        self.assertNotIn(".agents/bin/probe_cmd.py", mapping)
        self.assertIn(".agents/bin/roles_cmd.py", mapping)

    def test_project_does_not_list_probe(self) -> None:
        """A vendored project has no probe script and `agentctl --help` does not list it."""
        base = Path(tempfile.mkdtemp(prefix="issue071-"))
        self.addCleanup(shutil.rmtree, base, True)
        root = base / "app"
        scaffold_project(root, "app", init_git_repo=False, framework_mode="vendored")
        self.assertFalse((root / ".agents" / "bin" / "probe_cmd.py").exists())
        out = subprocess.run([sys.executable, "scripts/agentctl.py", "--help"], cwd=root, capture_output=True,
                             text=True, check=False).stdout
        self.assertNotIn("probe", out)
        self.assertIn("roles", out)


if __name__ == "__main__":
    unittest.main()
