#!/usr/bin/env python3
"""ISSUE-072: `spec done` only finishes plans whose 任務 / 規格 line names the spec (not plans that mention it)."""

from __future__ import annotations

import logging
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import state_flow  # noqa: E402

logger = logging.getLogger(__name__)

LINKED = "# PLAN-001：A\n\n- **工作規模**：module\n- **任務 / 規格**：TASK-001 / SPEC-023\n- **狀態**：使用者確認\n"
MENTION = "# PLAN-002：Kickoff\n\n<!-- plan-type: kickoff -->\n- **類型**：啟動計畫（SPEC-023、ADR-024）\n- **狀態**：草稿\n"


class LinkedPlansTest(unittest.TestCase):
    """Two plans: one linked to SPEC-023, one that only mentions it."""

    def test_only_the_linked_plan(self) -> None:
        """linked_plans returns 001 only."""
        with tempfile.TemporaryDirectory() as tmp:
            plans = Path(tmp) / "docs" / "plans"
            plans.mkdir(parents=True)
            (plans / "001-a.md").write_text(LINKED, encoding="utf-8")
            (plans / "002-kickoff.md").write_text(MENTION, encoding="utf-8")
            with mock.patch.object(state_flow, "ROOT", Path(tmp)):
                self.assertEqual(state_flow.linked_plans("SPEC-023"), ["001"])


if __name__ == "__main__":
    unittest.main()
