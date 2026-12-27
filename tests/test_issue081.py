#!/usr/bin/env python3
"""ISSUE-081: the eighth review — the newer `git config set|unset` form and `--file` slipped past the remote
check, and writing `.git/config` or `~/.gitconfig` directly with a shell command did not ask."""

from __future__ import annotations

import logging
import sys
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))

from bash_guard import judge  # noqa: E402

logger = logging.getLogger(__name__)


class RemoteConfigFormsTest(unittest.TestCase):
    """Every way of writing a remote URL with `git config` asks; reading it passes."""

    def test_new_and_file_forms_ask(self) -> None:
        """`git config set|unset` (git 2.46) and `--file` / `-f` name the key after other words."""
        for command in ("git config set remote.origin.url https://e/x.git", "git config unset remote.origin.url",
                        "git config --file .git/config remote.origin.url x", "git config -f .git/config remote.origin.url x",
                        "git config set --global url.https://e/.insteadOf https://github.com/",
                        "git config --file=.git/config remote.origin.pushurl x"):
            self.assertEqual(judge(command).decision, "ask", command)

    def test_reads_pass(self) -> None:
        """Reading a remote URL in any form passes."""
        for command in ("git config get remote.origin.url", "git config --file .git/config remote.origin.url",
                        "git config list", "git config set user.name me", "git config --get-regexp remote"):
            self.assertEqual(judge(command).decision, "pass", command)


class HooksPathUnsetTest(unittest.TestCase):
    """The newer `git config unset core.hooksPath` is blocked like `--unset` (ISSUE-066)."""

    def test_unset_blocked(self) -> None:
        """Unsetting hooksPath in either form turns the framework hooks off."""
        for command in ("git config unset core.hooksPath", "git config unset --local core.hooksPath",
                        "git config --unset core.hooksPath"):
            self.assertEqual(judge(command).decision, "block", command)

    def test_editor_asks(self) -> None:
        """`git config --edit` can rewrite the whole file through GIT_EDITOR."""
        for command in ("git config -e", "GIT_EDITOR=true git config --edit", "git config edit"):
            self.assertEqual(judge(command).decision, "ask", command)


class GitConfigFileTest(unittest.TestCase):
    """Shell writes to git's config files ask; reads pass (RULE-CORE-010: hooks and push destination)."""

    def test_writes_ask(self) -> None:
        """Appending to or editing `.git/config` or `~/.gitconfig` can turn hooks off or redirect pushes."""
        for command in ("echo '[core] hooksPath = /tmp/h' >> .git/config", "sed -i '' s/github/evil/ .git/config",
                        "cp /tmp/x .git/config", "tee -a ~/.gitconfig < /tmp/x"):
            self.assertEqual(judge(command).decision, "ask", command)

    def test_reads_pass(self) -> None:
        """Reading them passes."""
        for command in ("cat .git/config", "grep url .git/config", "cat ~/.gitconfig"):
            self.assertEqual(judge(command).decision, "pass", command)


if __name__ == "__main__":
    unittest.main()
