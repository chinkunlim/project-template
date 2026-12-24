#!/usr/bin/env python3
"""ISSUE-061: the docs check notices ADR / ISSUE index rows that were never filled in."""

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

import records_audit  # noqa: E402

logger = logging.getLogger(__name__)
HEADER = "| ADR | 標題 | 狀態 | 日期 | 相關程式 |\n|---|---|---|---|---|\n"


class UnfilledIndexTest(unittest.TestCase):
    """Rows `adr new` / `issue new` left with placeholders are reported."""

    def setUp(self) -> None:
        """A git repo with one real source file."""
        self.root = Path(tempfile.mkdtemp(prefix="issue061-"))
        (self.root / "docs" / "adr").mkdir(parents=True)
        (self.root / "docs" / "known-issues").mkdir(parents=True)
        (self.root / "app.py").write_text("x = 1\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "-A"], cwd=self.root, check=True)

    def tearDown(self) -> None:
        """Delete the repo."""
        shutil.rmtree(self.root, ignore_errors=True)

    def write_adrs(self, rows: str) -> None:
        """Write the ADR index.

        Args:
            rows: Table rows.
        """
        (self.root / "docs" / "adr" / "DECISIONS.md").write_text(HEADER + rows, encoding="utf-8")

    def test_placeholder_title_and_prose_code_cell_are_reported(self) -> None:
        """「未命名紀錄」 and a 相關程式 cell with no path are unfilled; a real path passes."""
        self.write_adrs("| [ADR-001](001-a.md) | 未命名紀錄 | Proposed | 2026-12-24 | `app.py` |\n"
                        "| [ADR-002](002-b.md) | Real title | Proposed | 2026-12-24 | 建議 B，待使用者決定 |\n"
                        "| [ADR-003](003-c.md) | Real title | Accepted | 2026-12-24 | `app.py` |\n")
        problems = dict(records_audit.adr_code_problems(self.root))
        self.assertIn("ADR-002", problems)
        self.assertNotIn("ADR-003", problems)
        self.assertEqual(records_audit.untitled_rows(self.root), ["ADR-001"])

    def test_untitled_issue_row_is_reported(self) -> None:
        """An ISSUE index row still titled 「未命名紀錄」 is reported."""
        (self.root / "docs" / "known-issues" / "KNOWN_ISSUES.md").write_text(
            "| [ISSUE-001](001-x.md) | 🔴 未解決 (Open) | 未命名紀錄 | sym | `app.py` |\n", encoding="utf-8")
        self.assertEqual(records_audit.untitled_rows(self.root), ["ISSUE-001"])


if __name__ == "__main__":
    unittest.main()
