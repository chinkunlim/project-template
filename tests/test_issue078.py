#!/usr/bin/env python3
"""ISSUE-078: the multi-role review — older projects logged secrets unmasked, saved conversations kept old
masking and no retention, network calls had no time limit, and update notes copied template-only record ids."""

from __future__ import annotations

import importlib
import logging
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))

import conversations  # noqa: E402
import gitrun  # noqa: E402
import log_redaction  # noqa: E402
import netcheck  # noqa: E402
from bash_guard import judge  # noqa: E402

from project_template.services.update_all import drop_foreign_refs  # noqa: E402

logger = logging.getLogger(__name__)

OLD_LOGGING_SETUP = '''"""Logging setup of a project made before log masking."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def setup_logging() -> None:
    """Basic config."""
    logging.basicConfig(level=logging.INFO)
'''
JWT = "eyJhbGciOiJIUzI1NiJ9." + "eyJzdWIiOiIxMjM0NTY3ODkwIn0." + "dozjgNryP4J3jVmNHl0w5N_XgL0n3I9P"


def old_project() -> tuple[Path, str]:
    """A project whose logging setup has no masking.

    Returns:
        `(root, package name)`.
    """
    root = Path(tempfile.mkdtemp(prefix="issue078-"))
    pkg = "old" + root.name.split("-")[-1].lower().replace("_", "")
    config = root / "src" / pkg / "config"
    config.mkdir(parents=True)
    (root / "src" / pkg / "__init__.py").write_text("", encoding="utf-8")
    (config / "__init__.py").write_text("", encoding="utf-8")
    (config / "logging_setup.py").write_text(OLD_LOGGING_SETUP, encoding="utf-8")
    return root, pkg


class LogMaskingTest(unittest.TestCase):
    """Older projects get the rules on update and the hook after the user confirms."""

    def test_place_then_adopt_masks_log_records(self) -> None:
        """`place_rules` adds redaction.py once; `adopt` appends the hook; a logged JWT comes out masked."""
        root, pkg = old_project()
        self.addCleanup(shutil.rmtree, root, True)
        (target,) = log_redaction.targets(root)
        self.assertFalse(target.has_rules or target.hooked)
        self.assertEqual(len(log_redaction.place_rules(root, TEMPLATE_ROOT)), 1)
        self.assertEqual(log_redaction.place_rules(root, TEMPLATE_ROOT), [])  # never overwrites
        (target,) = log_redaction.targets(root)
        self.assertTrue(log_redaction.adopt(target))
        self.assertFalse(log_redaction.adopt(log_redaction.targets(root)[0]))  # once only
        factory = logging.getLogRecordFactory()
        self.addCleanup(logging.setLogRecordFactory, factory)
        sys.path.insert(0, str(root / "src"))
        self.addCleanup(sys.path.remove, str(root / "src"))
        importlib.import_module(f"{pkg}.config.logging_setup")
        record = logging.getLogger("x").makeRecord("x", logging.INFO, "f", 1, "token %s", (JWT,), None)
        self.assertNotIn("dozjgNry", record.getMessage())
        done = subprocess.run([sys.executable, "-m", "ruff", "check", "--line-length", "110", str(target.logging_setup)],
                              capture_output=True, text=True, check=False)
        if "No module named ruff" not in done.stderr:
            self.assertEqual(done.returncode, 0, done.stdout)

    def test_template_and_new_projects_count_as_masked(self) -> None:
        """The template's own logging setup already uses the rules."""
        self.assertTrue(all(target.hooked for target in log_redaction.targets(TEMPLATE_ROOT)))

    def test_guard_asks_before_changing_project_code_or_deleting_records(self) -> None:
        """`redaction adopt --yes` and `conversations prune --yes` ask; their previews pass."""
        ask = ["python3 scripts/agentctl.py redaction adopt --yes",
               "python3 scripts/agentctl.py conversations prune --older-than 90 --yes"]
        passes = ["python3 scripts/agentctl.py redaction adopt", "python3 scripts/agentctl.py redaction",
                  "python3 scripts/agentctl.py conversations prune --older-than 90",
                  "python3 scripts/agentctl.py conversations redact --yes"]
        for command in ask:
            self.assertEqual(judge(command).decision, "ask", command)
        for command in passes:
            self.assertEqual(judge(command).decision, "pass", command)


class ConversationRecordsTest(unittest.TestCase):
    """Saved records are masked again with the current rules and kept 90 days."""

    def test_redact_and_retention(self) -> None:
        """`redact_records` rewrites old masking; `old_records` finds files past the cutoff; 90 is the default."""
        folder = Path(tempfile.mkdtemp(prefix="issue078-conv-"))
        self.addCleanup(shutil.rmtree, folder, True)
        (folder / "2026-01-01-claude-code-transcript.md").write_text("call 0912-" + "345-678", encoding="utf-8")
        (folder / "2026-12-20-claude-code-summary.md").write_text("nothing secret", encoding="utf-8")
        with mock.patch.object(conversations, "FOLDER", folder):
            self.assertEqual(conversations.redact_records(), 1)
            self.assertNotIn("345-678", (folder / "2026-01-01-claude-code-transcript.md").read_text(encoding="utf-8"))
            self.assertEqual([p.name[:10] for p in conversations.old_records("2026-09-27")], ["2026-01-01"])
        self.assertEqual(conversations.keep_days({}), 90)
        self.assertEqual(conversations.keep_days({"conversations": {"keep_days": 30}}), 30)


class NetworkTimeoutTest(unittest.TestCase):
    """Network calls give up instead of hanging."""

    def test_git_and_gh_time_out(self) -> None:
        """A timed-out `git ls-remote` returns ""; a timed-out `gh` is a failed process with exit code 124."""
        boom = subprocess.TimeoutExpired(["x"], 1)
        with mock.patch("subprocess.run", side_effect=boom) as run:
            self.assertEqual(gitrun.out(TEMPLATE_ROOT, "ls-remote", "origin"), "")
            self.assertEqual(run.call_args.kwargs["timeout"], gitrun.NETWORK_TIMEOUT)
            self.assertEqual(netcheck.run_gh(["auth", "status"], TEMPLATE_ROOT).returncode, 124)


class UpdateNotesTest(unittest.TestCase):
    """ROADMAP rows written by update_all cite only records the project has."""

    def test_foreign_record_ids_are_dropped(self) -> None:
        """`ADR-024` from a template message is removed; the project's own ADR stays."""
        root = Path(tempfile.mkdtemp(prefix="issue078-refs-"))
        self.addCleanup(shutil.rmtree, root, True)
        (root / "docs" / "adr").mkdir(parents=True)
        (root / "docs" / "adr" / "003-own.md").write_text("x", encoding="utf-8")
        self.assertEqual(drop_foreign_refs(root, "沒有計畫（SPEC-023、ADR-024）。執行"), "沒有計畫。執行")
        self.assertEqual(drop_foreign_refs(root, "（SPEC-023、ADR-003）"), "（ADR-003）")

    def test_rule_text_mentions_both_guards(self) -> None:
        """RULE-CORE-017 lists the Edit guard too."""
        text = (TEMPLATE_ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("guard:edit", text)


if __name__ == "__main__":
    unittest.main()
