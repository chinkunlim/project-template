#!/usr/bin/env python3
"""ISSUE-060: `agentctl help` finds the user's everyday phrases and says so when nothing matches."""

from __future__ import annotations

import logging
import subprocess
import sys
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
logger = logging.getLogger(__name__)


def help_for(words: str) -> str:
    """Run `agentctl help <words>` in the template.

    Args:
        words: What the user said.

    Returns:
        Standard output.
    """
    return subprocess.run([sys.executable, "scripts/agentctl.py", "help", *([words] if words else [])], cwd=TEMPLATE_ROOT,
                          capture_output=True, text=True, check=False).stdout


class HelpPhraseTest(unittest.TestCase):
    """Common phrases map to the right commands."""

    def test_release_and_update(self) -> None:
        """「發版並更新」 points at release ship and update_all, not at status or task create."""
        out = help_for("發版並更新")
        self.assertIn("release ship", out)
        self.assertIn("update_all.py", out)
        self.assertNotIn("status --brief", out)

    def test_update_every_project(self) -> None:
        """「更新各專案」 points at update_all."""
        self.assertIn("update_all.py", help_for("更新各專案"))

    def test_push_phrase(self) -> None:
        """「推送」 points at the push commands."""
        self.assertIn("--push", help_for("推送"))

    def test_no_match_says_so(self) -> None:
        """Words that match nothing say so and show only a few close rows, not the whole table."""
        out = help_for("烤一個蛋糕")
        self.assertIn("沒有符合", out)
        self.assertLessEqual(len([ln for ln in out.splitlines() if ln.startswith("「")]), 5)


class CommonIntentsTest(unittest.TestCase):
    """`agentctl help` with no words starts with the daily intents."""

    def test_common_list_comes_first(self) -> None:
        """The first block lists the six daily intents before the full table."""
        out = help_for("")
        head = out.split("全部說法")[0]
        for phrase in ("開工", "commit", "推送", "發版並更新", "收工"):
            self.assertIn(phrase, head)


if __name__ == "__main__":
    unittest.main()
