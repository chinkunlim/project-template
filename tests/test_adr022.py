#!/usr/bin/env python3
"""ADR-022: conversation summaries stay on this computer; sync stops tracking ones an older version committed."""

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

import sync_agent_adapters  # noqa: E402

logger = logging.getLogger(__name__)


def git(root: Path, *args: str) -> str:
    """Run git in a test repository.

    Args:
        root: Repository.
        *args: git arguments.

    Returns:
        Standard output.
    """
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=root,
                          capture_output=True, text=True, check=False).stdout


class UntrackHistoryTest(unittest.TestCase):
    """An older project has docs/history committed."""

    def test_sync_untracks_history_and_keeps_files(self) -> None:
        """The files leave the index, stay on disk, and .gitignore lists the folder once."""
        root = Path(tempfile.mkdtemp(prefix="adr022-"))
        self.addCleanup(shutil.rmtree, root, True)
        (root / "docs" / "history").mkdir(parents=True)
        (root / "docs" / "history" / "INDEX.md").write_text("# index\n", encoding="utf-8")
        (root / ".gitignore").write_text(".env\n", encoding="utf-8")
        git(root, "init", "-q")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "old layout")
        self.assertEqual(sync_agent_adapters.untrack_history(root), [".gitignore", "docs/history/"])
        self.assertEqual(git(root, "ls-files", "docs/history").strip(), "")
        self.assertTrue((root / "docs" / "history" / "INDEX.md").is_file())
        self.assertEqual((root / ".gitignore").read_text(encoding="utf-8").count("docs/history/"), 1)
        self.assertEqual(sync_agent_adapters.untrack_history(root), [])  # idempotent


if __name__ == "__main__":
    unittest.main()
