#!/usr/bin/env python3
"""ADR-023: release preflight suggests the weekly release unless something urgent is queued."""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import release_tag  # noqa: E402

logger = logging.getLogger(__name__)


class CadenceTest(unittest.TestCase):
    """A repo with a release tag and queued changelog fragments."""

    def setUp(self) -> None:
        """Create the repo, tag it, and point release_tag at it."""
        self.root = Path(tempfile.mkdtemp(prefix="adr023-"))
        (self.root / "changelog.d").mkdir()
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@e.x", "GIT_COMMITTER_NAME": "t",
               "GIT_COMMITTER_EMAIL": "t@e.x"}
        for args in (["init", "-q"], ["commit", "-q", "--allow-empty", "-m", "release"], ["tag", "v1.0.0"]):
            subprocess.run(["git", *args], cwd=self.root, env=env, check=True)
        patcher = mock.patch.object(release_tag, "ROOT", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.root, True)

    def fragment(self, text: str) -> None:
        """Queue one changelog fragment.

        Args:
            text: Its content.
        """
        (self.root / "changelog.d" / f"{time.time_ns()}.md").write_text(text, encoding="utf-8")

    def test_small_fixes_soon_after_a_release_get_the_hint(self) -> None:
        """Only ordinary fixes, one day after the release: the hint is shown."""
        self.fragment("### Fixed\n- fix(docs): typo\n")
        with mock.patch.object(release_tag, "git", side_effect=lambda *a: self.git(*a)):
            self.assertIn("ADR-023", release_tag.cadence_note(self.root, now=self.tag_time() + 86400))

    def test_security_or_age_skips_the_hint(self) -> None:
        """A security fragment, or a release older than a week, means no hint."""
        with mock.patch.object(release_tag, "git", side_effect=lambda *a: self.git(*a)):
            self.fragment("### Fixed\n- fix(docs): typo\n")
            self.assertEqual(release_tag.cadence_note(self.root, now=self.tag_time() + 8 * 86400), "")
            self.fragment("### Security\n- guard blocks a bypass\n")
            self.assertEqual(release_tag.cadence_note(self.root, now=self.tag_time() + 86400), "")

    def test_growth_note_counts_code_added_since_the_tag(self) -> None:
        """The weekly review sees how many code lines and files were added since the last release."""
        (self.root / "new_module.py").write_text("a = 1\nb = 2\n", encoding="utf-8")
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@e.x", "GIT_COMMITTER_NAME": "t",
               "GIT_COMMITTER_EMAIL": "t@e.x"}
        for args in (["add", "new_module.py"], ["commit", "-q", "-m", "feat: module"]):
            subprocess.run(["git", *args], cwd=self.root, env=env, check=True)
        with mock.patch.object(release_tag, "git", side_effect=lambda *a: self.git(*a)):
            note = release_tag.growth_note(self.root)
        self.assertIn("v1.0.0", note)
        self.assertIn("+2", note)

    def git(self, *args: str) -> str:
        """git in the test repo.

        Args:
            *args: git arguments.

        Returns:
            Stripped output.
        """
        return subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True, check=False).stdout.strip()

    def tag_time(self) -> int:
        """The tag's commit time.

        Returns:
            Unix timestamp.
        """
        return int(self.git("log", "-1", "--format=%ct", "v1.0.0"))


if __name__ == "__main__":
    unittest.main()
