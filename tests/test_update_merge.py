#!/usr/bin/env python3
"""ADR-012 option C: framework files a project edited are merged three-way on update."""

from __future__ import annotations

import logging
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import update_framework  # noqa: E402

logger = logging.getLogger(__name__)
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
BASE = "line one\nline two\nline three\nline four\n"


def git(cwd: Path, *args: str) -> str:
    """Run git in a folder.

    Args:
        cwd: Folder.
        *args: Git arguments.

    Returns:
        Standard output.
    """
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True,
                          env={**os.environ, **GIT_ENV}).stdout.strip()


class MergeTest(unittest.TestCase):
    """Merging the project's edits with the template's changes."""

    def test_separate_changes_merge(self) -> None:
        """The project changed line one, the template line four: both survive."""
        merged = update_framework.merge_text(BASE.replace("line one", "project one"), BASE, BASE.replace("line four", "template four"))
        self.assertEqual(merged, "project one\nline two\nline three\ntemplate four\n")

    def test_same_line_is_a_conflict(self) -> None:
        """Both sides changed line two: no merge (the caller keeps *.template)."""
        self.assertIsNone(update_framework.merge_text(BASE.replace("line two", "mine"), BASE, BASE.replace("line two", "theirs")))

    def test_update_merges_with_the_installed_template_version(self) -> None:
        """The base comes from the template commit in framework.lock; a clean merge replaces the file, a clash keeps *.template."""
        with tempfile.TemporaryDirectory() as tmp:
            template, project = Path(tmp) / "template", Path(tmp) / "project"
            (template / ".agents" / "bin").mkdir(parents=True)
            git(template, "init", "-q")
            for name in ("a.py", "b.py"):
                (template / ".agents" / "bin" / name).write_text(BASE, encoding="utf-8")
            git(template, "add", "-A")
            git(template, "commit", "-qm", "v1")
            installed = git(template, "rev-parse", "--short", "HEAD")
            (template / ".agents" / "bin" / "a.py").write_text(BASE.replace("line four", "template four"), encoding="utf-8")
            (template / ".agents" / "bin" / "b.py").write_text(BASE.replace("line two", "theirs"), encoding="utf-8")
            git(template, "commit", "-qam", "v2")
            (project / ".agents" / "bin").mkdir(parents=True)
            (project / ".agents" / "bin" / "a.py").write_text(BASE.replace("line one", "project one"), encoding="utf-8")
            (project / ".agents" / "bin" / "b.py").write_text(BASE.replace("line two", "mine"), encoding="utf-8")
            mapping = {f".agents/bin/{n}": template / ".agents" / "bin" / n for n in ("a.py", "b.py")}
            with mock.patch.object(update_framework, "ROOT", project):
                merged, still = update_framework.merge_conflicts(list(mapping), mapping, template, installed + "+dirty")
            self.assertEqual(merged, [".agents/bin/a.py"])
            self.assertEqual(still, [".agents/bin/b.py"])
            self.assertEqual((project / ".agents" / "bin" / "a.py").read_text(encoding="utf-8"), "project one\nline two\nline three\ntemplate four\n")
            self.assertIn("mine", (project / ".agents" / "bin" / "b.py").read_text(encoding="utf-8"))

    def test_no_base_means_no_merge(self) -> None:
        """Without a readable template commit the file is left for a person (old behaviour)."""
        self.assertIsNone(update_framework.template_base(TEMPLATE_ROOT, "unversioned", "README.md"))


if __name__ == "__main__":
    unittest.main()
