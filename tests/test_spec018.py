#!/usr/bin/env python3
"""SPEC-018: new projects use the external framework mode by default, and fall back to vendored."""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from project_config import FRAMEWORK_VERSION  # noqa: E402

from project_template.entrypoints import init_cli  # noqa: E402
from project_template.services import scaffold  # noqa: E402
from project_template.services.scaffold import ScaffoldOptions, scaffold_project  # noqa: E402
from test_spec009 import GIT_ENV, TEST_ENV, ExternalCase, make_source, run  # noqa: E402

logger = logging.getLogger(__name__)


class ExternalByDefaultTest(unittest.TestCase):
    """New projects start in external mode when the framework can be found."""

    def setUp(self) -> None:
        """Create a temporary folder, an empty cache and a local template repository."""
        self.tmp = Path(tempfile.mkdtemp(prefix="spec018-"))
        self.cache = self.tmp / "cache"
        self.env = {**TEST_ENV, **GIT_ENV, "AGENTCTL_CACHE": str(self.cache)}

    def tearDown(self) -> None:
        """Delete everything."""
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_cli_defaults_to_external(self) -> None:
        """@spec SPEC-018 S1: without --framework the options ask for external mode."""
        args = init_cli.parse_args(["--target", str(self.tmp / "p")])
        self.assertEqual(init_cli.options_from(args).framework_mode, "external")
        args = init_cli.parse_args(["--target", str(self.tmp / "p"), "--framework", "vendored"])
        self.assertEqual(init_cli.options_from(args).framework_mode, "vendored")
        self.assertEqual(ScaffoldOptions().framework_mode, "vendored")  # direct callers keep the old default

    def test_new_project_starts_external(self) -> None:
        """@spec SPEC-018 S2: the first commit already has no framework copy."""
        source = make_source(self.tmp / "source")
        root = self.tmp / "proj"
        with mock.patch.dict(os.environ, self.env), mock.patch.object(scaffold, "template_source", return_value=str(source)):
            scaffold_project(root, "proj", ScaffoldOptions(stack="python", framework_mode="external"))
        self.assertFalse((root / ".agents" / "bin").exists())
        self.assertFalse((root / ".agents" / "lib").exists())
        self.assertIn('mode = "external"', (root / ".agents" / "project.toml").read_text(encoding="utf-8"))
        self.assertNotIn(".agents/bin/", (root / ".agents" / "framework.lock").read_text(encoding="utf-8"))
        self.assertEqual(run(root, "git", "status", "--porcelain").stdout.strip(), "")
        self.assertEqual(run(root, "git", "ls-files", ".agents/bin").stdout.strip(), "")
        res = run(root, "scripts/agentctl.py", "status", "--brief", env=self.env)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn(f"framework v{FRAMEWORK_VERSION}", res.stdout)

    def test_unreachable_framework_falls_back_to_vendored(self) -> None:
        """@spec SPEC-018 S3: offline or an unpushed version still creates the project, vendored."""
        root = self.tmp / "proj"
        with (mock.patch.dict(os.environ, self.env),
              mock.patch.object(scaffold, "template_source", return_value=str(self.tmp / "missing")),
              mock.patch.object(scaffold, "seed_framework_cache", return_value=False),
              self.assertLogs("project_template.services.scaffold", level="WARNING") as logs):
            scaffold_project(root, "proj", ScaffoldOptions(stack="python", framework_mode="external"))
        self.assertTrue((root / ".agents" / "bin" / "agentctl.py").is_file())
        self.assertIn('mode = "vendored"', (root / ".agents" / "project.toml").read_text(encoding="utf-8"))
        self.assertIn("framework mode external --yes", "\n".join(logs.output))
        self.assertEqual(run(root, "git", "status", "--porcelain").stdout.strip(), "")


class SeedCacheTest(unittest.TestCase):
    """The template's own framework goes into the shared cache only when it equals the tag."""

    def setUp(self) -> None:
        """Build a local template repository tagged with today's version."""
        self.tmp = Path(tempfile.mkdtemp(prefix="spec018-seed-"))
        self.repo = make_source(self.tmp / "tpl")
        self.cache = self.tmp / "cache"

    def tearDown(self) -> None:
        """Delete everything."""
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_identical_to_tag_is_copied(self) -> None:
        """@spec SPEC-018 S4: an unchanged framework seeds the cache without the network."""
        self.assertTrue(scaffold.seed_framework_cache(self.repo, FRAMEWORK_VERSION, self.cache))
        self.assertTrue((self.cache / FRAMEWORK_VERSION / "bin" / "agentctl.py").is_file())
        self.assertFalse(any((self.cache / FRAMEWORK_VERSION).rglob("__pycache__")))

    def test_changed_framework_is_not_copied(self) -> None:
        """@spec SPEC-018 S4: a modified or untracked framework file keeps the cache untouched."""
        (self.repo / ".agents" / "bin" / "agentctl.py").write_text("# changed\n", encoding="utf-8")
        self.assertFalse(scaffold.seed_framework_cache(self.repo, FRAMEWORK_VERSION, self.cache))
        subprocess.run(["git", "checkout", "--", "."], cwd=self.repo, check=True)
        (self.repo / ".agents" / "lib" / "extra.py").write_text("x = 1\n", encoding="utf-8")
        self.assertFalse(scaffold.seed_framework_cache(self.repo, FRAMEWORK_VERSION, self.cache))
        self.assertFalse(scaffold.seed_framework_cache(self.repo, "9.9.9", self.cache))  # no such tag
        self.assertFalse((self.cache / FRAMEWORK_VERSION).exists())


class BinReferenceWarningTest(ExternalCase):
    """Switching to external points out project files that reach into `.agents/bin` or `.agents/lib`."""

    def test_project_code_using_the_framework_folder_is_listed(self) -> None:
        """@spec SPEC-018 S5: a test importing .agents/bin/finish.py is named before the switch."""
        test_file = self.root / "tests" / "test_gate.py"
        test_file.write_text('from pathlib import Path\nROOT = Path(__file__).parents[1]\n'
                             'FINISH = ROOT / ".agents" / "bin" / "finish.py"\n', encoding="utf-8")
        res = self.agentctl("framework", "mode", "external", "--source", str(self.source))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("tests/test_gate.py:3", res.stdout)
        self.assertIn("agentctl framework path", res.stdout)
        clean = self.agentctl("framework", "mode", "external", "--source", str(self.source), "--yes")
        self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)  # only a warning


if __name__ == "__main__":
    unittest.main()
