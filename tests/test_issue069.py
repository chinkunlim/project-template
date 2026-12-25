#!/usr/bin/env python3
"""ISSUE-069: every agentctl command has a help phrase, exact phrases come first, template-only rows stay home."""

from __future__ import annotations

import logging
import re
import subprocess
import sys
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import agentctl  # noqa: E402
import docs_tool  # noqa: E402

logger = logging.getLogger(__name__)
INTERNAL = {"guard", "help"}  # the hook entry point and help itself


def first_row(words: str) -> str:
    """The first row `agentctl help <words>` prints.

    Args:
        words: What the user said.

    Returns:
        The first line of output.
    """
    out = subprocess.run([sys.executable, str(TEMPLATE_ROOT / "scripts" / "agentctl.py"), "help", words],
                         capture_output=True, text=True, cwd=TEMPLATE_ROOT, check=False).stdout
    return out.splitlines()[0] if out else ""


class HelpCoverageTest(unittest.TestCase):
    """The help table keeps up with the commands."""

    def test_every_command_has_a_phrase(self) -> None:
        """Each forwarded, local and state command appears in some row's command text."""
        keys = sorted(set(agentctl.FORWARDED) | agentctl.LOCAL_COMMANDS | agentctl.STATE_NOUNS)
        text = " ".join(command for _said, command in docs_tool.INTENTS)
        missing = [k for k in keys if k not in INTERNAL
                   and not re.search(rf"(agentctl\.py|{re.escape(docs_tool.A)}) {re.escape(k)}\b", text)]
        self.assertEqual(missing, [])

    def test_common_words_find_the_right_row_first(self) -> None:
        """What the user says most often lands on the matching row first."""
        expected = {"推送": "commit --push", "建立新專案": "init_project.py", "遷移": "migrate_project.py",
                    "移動秘密": "secrets move", "回退更新": "--revert", "取消工作": "cancel", "專案健康": "健康"}
        for words, needle in expected.items():
            self.assertIn(needle, first_row(words), words)

    def test_template_rows_are_hidden_in_projects(self) -> None:
        """Rows marked （母版） are only shown where the template's own code exists."""
        rows = docs_tool.visible_rows(docs_tool.INTENTS, Path("/nonexistent-project"))
        self.assertFalse([said for said, _cmd in rows if "（母版）" in said])
        self.assertTrue([said for said, _cmd in docs_tool.visible_rows(docs_tool.INTENTS, TEMPLATE_ROOT) if "（母版）" in said])


if __name__ == "__main__":
    unittest.main()
