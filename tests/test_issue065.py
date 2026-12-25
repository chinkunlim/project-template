#!/usr/bin/env python3
"""ISSUE-065: commits made by a bot (Dependabot PRs merged on GitHub) are not reported as unattributed."""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import scan_compliance  # noqa: E402

logger = logging.getLogger(__name__)


class BotCommitTest(unittest.TestCase):
    """A repo with one bot commit and one human commit, neither carrying `Agent:`."""

    def commit(self, root: Path, author: str, message: str) -> str:
        """Make an empty commit as `author`.

        Args:
            root: Repository folder.
            author: Author name.
            message: Commit message.

        Returns:
            The short hash.
        """
        env = {**os.environ, "GIT_AUTHOR_NAME": author, "GIT_AUTHOR_EMAIL": "x@users.noreply.github.com",
               "GIT_COMMITTER_NAME": "GitHub", "GIT_COMMITTER_EMAIL": "noreply@github.com"}
        subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", message], cwd=root, env=env, check=True)
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True,
                              check=True).stdout.strip()

    def test_bot_commit_is_left_out(self) -> None:
        """The Dependabot commit is not listed; the human one still is."""
        root = Path(tempfile.mkdtemp(prefix="issue065-"))
        self.addCleanup(shutil.rmtree, root, True)
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        bot = self.commit(root, "dependabot[bot]", "build(deps-dev): bump setuptools (#1)")
        human = self.commit(root, "someone", "fix: typo")
        found = " ".join(scan_compliance.unattributed_commit_issues(root))
        self.assertNotIn(bot, found)
        self.assertIn(human, found)


if __name__ == "__main__":
    unittest.main()
