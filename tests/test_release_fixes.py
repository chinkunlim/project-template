#!/usr/bin/env python3
"""Regression tests for the v3.7.0 release problems found by CI (ISSUE-003, ISSUE-009)."""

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
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import project_config  # noqa: E402
import readme_facts  # noqa: E402
import release_tag  # noqa: E402

logger = logging.getLogger(__name__)


class Case(unittest.TestCase):
    """A temporary folder per test."""

    def setUp(self) -> None:
        """Create the folder."""
        self.tmp = Path(tempfile.mkdtemp(prefix="release-fix-"))

    def tearDown(self) -> None:
        """Delete it."""
        shutil.rmtree(self.tmp, ignore_errors=True)


class FrameworkVersionTest(Case):
    """ISSUE-003: a template release must bump FRAMEWORK_VERSION together with pyproject.toml."""

    def test_python_version_constants_are_read_and_written(self) -> None:
        """`FRAMEWORK_VERSION = "x"` and `__version__ = "x"` are version files like any other."""
        for name in ("FRAMEWORK_VERSION", "__version__"):
            path = self.tmp / f"{name}.py"
            path.write_text(f'"""Doc."""\n\nOTHER = "1.0.0"\n{name} = "9.8.0"\n', encoding="utf-8")
            self.assertEqual(project_config._read_version_from(path), "9.8.0")
            project_config._write_version_to(path, "9.8.1")
            text = path.read_text(encoding="utf-8")
            self.assertIn(f'{name} = "9.8.1"', text)
            self.assertIn('OTHER = "1.0.0"', text)

    def test_template_release_bumps_framework_version(self) -> None:
        """The template lists project_config.py among its version files, and all versions agree."""
        config = project_config.load_config(TEMPLATE_ROOT)
        names = [p.relative_to(TEMPLATE_ROOT).as_posix() for p in project_config.version_files(TEMPLATE_ROOT, config)]
        self.assertIn(".agents/lib/project_config.py", names)
        versions = {project_config._read_version_from(TEMPLATE_ROOT / n) for n in names}
        self.assertEqual(versions, {project_config.FRAMEWORK_VERSION})


class ReadmeFactsTest(Case):
    """ISSUE-009: README numbers must not count files only this computer has."""

    def test_ignored_files_are_not_counted(self) -> None:
        """A test file in a git-ignored cache folder is not counted."""
        subprocess.run(["git", "init", "-q"], cwd=self.tmp, check=True)
        (self.tmp / ".gitignore").write_text(".cache/\n", encoding="utf-8")
        for folder in ("tests", ".cache"):
            (self.tmp / folder).mkdir()
            (self.tmp / folder / "test_x.py").write_text("def test_a():\n    pass\n", encoding="utf-8")
        self.assertEqual(readme_facts.count_tests(self.tmp), 1)


class SessionHookTest(Case):
    """ISSUE-010: `agentctl sync` must not add the SessionStart hook again on every run."""

    def test_sync_keeps_one_hook_and_removes_duplicates(self) -> None:
        """Repeated syncs keep exactly one hook; existing duplicates are cleaned up."""
        import json

        import sync_agent_adapters

        settings = self.tmp / ".claude" / "settings.json"
        settings.parent.mkdir()
        entry = {"matcher": "startup", "hooks": [{"type": "command", "command": sync_agent_adapters.BRIEF_COMMAND}]}
        settings.write_text(json.dumps({"hooks": {"SessionStart": [entry, entry, entry]}}), encoding="utf-8")
        for _ in range(3):
            sync_agent_adapters.write_session_hook(self.tmp)
        starts = json.loads(settings.read_text(encoding="utf-8"))["hooks"]["SessionStart"]
        self.assertEqual(len(starts), 1)


class GitleaksIgnoreTest(Case):
    """New projects get a `.gitleaksignore` that explains the format and ignores nothing (v3.9.0 CI)."""

    def test_new_project_has_an_empty_ignore_file(self) -> None:
        """The file exists (same layout as the template) and has comments only."""
        sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
        from project_template.services.scaffold import scaffold_project

        target = self.tmp / "gl"
        scaffold_project(target, "gl", stack="python")
        lines = (target / ".gitleaksignore").read_text(encoding="utf-8").splitlines()
        self.assertTrue(lines)
        self.assertTrue(all(not ln.strip() or ln.startswith("#") for ln in lines), "no exception by default")


class RoadmapTableTest(Case):
    """ISSUE-017: new R-NN rows go into the requirements table, not after the last table in the file."""

    def test_rows_land_in_the_requirements_table(self) -> None:
        """A ROADMAP with both tables gets the new row in the first (6-column) one."""
        import roadmap

        path = self.tmp / "ROADMAP.md"
        shutil.copy(TEMPLATE_ROOT / ".agents" / "lib" / "scale_templates" / "ROADMAP.md", path)
        roadmap.append(path, [("改進", "first item")], "test")
        text = path.read_text(encoding="utf-8")
        self.assertLess(text.index("first item"), text.index("## 待辦"))
        self.assertEqual([r["title"] for r in roadmap.items(path)], ["first item"])
        roadmap.append(path, [("改進", "second item")], "test")
        text = path.read_text(encoding="utf-8")
        self.assertLess(text.index("first item"), text.index("second item"))
        self.assertLess(text.index("second item"), text.index("## 待辦"))


class ReleaseLatestTest(Case):
    """ISSUE-019: creating a Release for an older version must not take the Latest label."""

    def test_only_the_highest_version_is_marked_latest(self) -> None:
        """Older versions get --latest=false; the highest gets --latest; numbers compare as numbers."""
        tags = ["v3.8.0", "v3.8.1", "v3.9.0", "v3.9.1", "v3.10.0-rc1", "notes"]
        self.assertEqual(release_tag.latest_flag("v3.9.0", tags), "--latest=false")
        self.assertEqual(release_tag.latest_flag("v3.8.1", tags), "--latest=false")
        self.assertEqual(release_tag.latest_flag("v3.9.1", tags), "--latest")
        self.assertEqual(release_tag.latest_flag("v3.10.0", [*tags, "v3.10.0"]), "--latest")
        self.assertEqual(release_tag.latest_flag("v1.0.0", []), "--latest")


if __name__ == "__main__":
    unittest.main()
