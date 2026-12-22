#!/usr/bin/env python3
"""Records audit: resolved ISSUEs must name tests that exist, ADRs must point at real files; missing regression tests."""

from __future__ import annotations

import logging
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import records_audit  # noqa: E402

logger = logging.getLogger(__name__)
ISSUE = "# ISSUE-001：x\n\n- **狀態**：🟢 已根治 (Resolved)\n\n## 4. 防回歸\n\n{body}\n\n## 相關文件\n"


class RecordsAuditTest(unittest.TestCase):
    """The two checks `docs check` runs on every record."""

    def setUp(self) -> None:
        """A project with one test file."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "tests").mkdir()
        (self.root / "tests" / "test_x.py").write_text(
            "import unittest\n\n\nclass SyncTest(unittest.TestCase):\n    def test_batched(self):\n        pass\n", encoding="utf-8")

    def tearDown(self) -> None:
        """Delete it."""
        self.tmp.cleanup()

    def test_named_tests_must_exist(self) -> None:
        """A method or class name that exists passes; a missing name or no name at all is a problem."""
        self.assertEqual(records_audit.regression_problem(self.root, ISSUE.format(body="`tests/test_x.py::SyncTest.test_batched`")), "")
        self.assertEqual(records_audit.regression_problem(self.root, ISSUE.format(body="`SyncTest`")), "")
        self.assertIn("test_missing", records_audit.regression_problem(self.root, ISSUE.format(body="`test_missing`")))
        self.assertIn("沒有寫測試名稱", records_audit.regression_problem(self.root, ISSUE.format(body="加入了一個測試案例")))

    def test_js_test_files_count(self) -> None:
        """ISSUE-045: an existing JS/TS test file (`test/x.test.mjs`) names the regression test; a missing one is reported."""
        (self.root / "test").mkdir()
        (self.root / "test" / "pdf.test.mjs").write_text("test('extractDriveFileId keeps the id', () => {});\n", encoding="utf-8")
        self.assertEqual(records_audit.regression_problem(self.root, ISSUE.format(body="- `test/pdf.test.mjs`：`extractDriveFileId`")), "")
        self.assertIn("test/gone.test.ts", records_audit.regression_problem(self.root, ISSUE.format(body="`test/gone.test.ts`")))

    def test_adr_code_paths_must_exist(self) -> None:
        """An ADR row whose 相關程式 names a missing file (or TODO) is reported; paths outside the repo are skipped."""
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        adr = self.root / "docs" / "adr"
        adr.mkdir(parents=True)
        (self.root / "src").mkdir()
        (self.root / "src" / "real.py").write_text("x = 1\n", encoding="utf-8")
        (adr / "DECISIONS.md").write_text(
            "| ADR | 標題 | 狀態 | 日期 | 相關程式 |\n|---|---|---|---|---|\n"
            "| [ADR-001](001-a.md) | A | Accepted | 2026-01-01 | `src/real.py`、`~/.claude/skills/` |\n"
            "| [ADR-002](002-b.md) | B | Accepted | 2026-01-01 | `src/gone.py` |\n"
            "| [ADR-003](003-c.md) | C | Proposed | 2026-01-01 | TODO |\n", encoding="utf-8")
        problems = records_audit.adr_code_problems(self.root)
        self.assertEqual([p[0] for p in problems], ["ADR-002", "ADR-003"])

    def test_code_paths_and_unfilled_issue_rows(self) -> None:
        """Paths in prose become the index's 相關程式; a row still saying TODO is listed."""
        (self.root / "src").mkdir()
        (self.root / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
        self.assertEqual(records_audit.code_paths("see `src/a.py` and src/gone.py", self.root), ["src/a.py"])
        index = self.root / "docs" / "known-issues"
        index.mkdir(parents=True)
        (index / "KNOWN_ISSUES.md").write_text("| [ISSUE-001](001-a.md) | 🟢 | A | x | TODO |\n| [ISSUE-002](002-b.md) | 🟢 | B | y | `src/a.py` |\n",
                                               encoding="utf-8")
        self.assertEqual(records_audit.issue_index_problems(self.root), ["ISSUE-001"])

    def test_template_records_pass(self) -> None:
        """The template's own records have no such problem."""
        self.assertEqual(records_audit.adr_code_problems(TEMPLATE_ROOT), [])
        self.assertEqual(records_audit.issue_index_problems(TEMPLATE_ROOT), [])
        for path in sorted((TEMPLATE_ROOT / "docs" / "known-issues").glob("[0-9]*.md")):
            text = path.read_text(encoding="utf-8")
            if "- **狀態**：🟢 已根治" in text:
                self.assertEqual(records_audit.regression_problem(TEMPLATE_ROOT, text), "", path.name)


class AbsoluteLinkTest(unittest.TestCase):
    """ISSUE-037: links that only work on the computer that wrote them."""

    def test_absolute_link_is_reported_even_when_the_file_exists_here(self) -> None:
        """A file:/// link to an existing local file is still a broken link for everyone else."""
        import docs_check

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "src" / "a.py"
            target.parent.mkdir()
            target.write_text("x = 1\n", encoding="utf-8")
            doc = root / "docs" / "note.md"
            doc.parent.mkdir()
            text = f"[a](file://{target}) and [b](../src/a.py)\n"
            found = docs_check.link_findings(root, doc, text, {})
        self.assertEqual(len(found), 1)
        self.assertIn("本機的絕對路徑", found[0].message)


class MissingRegressionTests(unittest.TestCase):
    """Regression tests that resolved ISSUEs promised but never had."""

    def test_word_ending_in_sk_is_not_an_api_key(self) -> None:
        """ISSUE-005: `Risk-Task-…` is ordinary text for every secret scanner; a real `sk-` key is still caught."""
        import project_config
        import secret_rules

        text = "Risk-Task-Analysis-Report-2026-for-the-board"
        key = "sk-" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4"
        hook = (TEMPLATE_ROOT / ".agents" / "hooks" / "pre-commit").read_text(encoding="utf-8")
        pattern = hook.split("SECRET_PATTERN='", 1)[1].split("'", 1)[0]
        for name, scan in (("project_config", lambda s: any(__import__("re").search(p, s) for p, _ in project_config.SECRET_PATTERNS)),
                           ("pre-commit", lambda s: bool(__import__("re").search(pattern, s)))):
            self.assertFalse(scan(text), name)
            self.assertTrue(scan(f"key = {key}"), name)
        self.assertEqual(secret_rules.credential_findings(text), [])

    def test_moved_scenario_needs_no_test(self) -> None:
        """ISSUE-012: a scenario marked `[移至 SPEC-NNN …]` is not counted as missing a test."""
        import spec_trace

        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "004-demo.md"
            spec.write_text("# SPEC-004：demo\n\n- **狀態**：Implemented\n\n## 5. 驗收標準\n\n"
                            "- **S1（kept）**：\n- **S2（moved）**：[移至 SPEC-005 S1]\n", encoding="utf-8")
            read = spec_trace.read_spec(spec)
        self.assertEqual(read["scenarios"], ["S1"])
        self.assertEqual(read["superseded"], ["S2"])


if __name__ == "__main__":
    unittest.main()
