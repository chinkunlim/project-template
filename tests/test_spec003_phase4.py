#!/usr/bin/env python3
"""Acceptance tests for SPEC-003 phase 4 (document linkage, spec tracing, plans, habit consolidation).

Each test names the SPEC-003 requirement (R4.x) or scenario (Sx) it covers. Scaffolded projects
come from the shared cache in `test_spec003_phase3`.
"""

from __future__ import annotations

import hashlib
import json
import logging
import shlex
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_spec003_phase3 import TEMPLATE_ROOT, agentctl, commit_all, project, run

sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import docs_lint  # noqa: E402
import habits  # noqa: E402
import spec_trace  # noqa: E402

from project_template.services import feedback_consolidate  # noqa: E402

logger = logging.getLogger(__name__)
TRACKER = ".agents/skills/adr-issue-tracker/scripts/tracker_cli.py"


class Case(unittest.TestCase):
    """A temporary folder per test."""

    def setUp(self) -> None:
        """Create the temporary folder."""
        self.tmp = Path(tempfile.mkdtemp(prefix="spec003p4-"))

    def tearDown(self) -> None:
        """Delete the temporary folder."""
        shutil.rmtree(self.tmp, ignore_errors=True)

    def add(self, repo: Path, kind: str, slug: str, extra: str = "") -> Path:
        """Create an ADR or ISSUE with the tracker (index row included) and append text.

        Args:
            repo: Project root.
            kind: `adr` or `issue`.
            slug: File slug.
            extra: Text appended to the record.

        Returns:
            The record file.
        """
        res = run(repo, TRACKER, f"--add-{kind}", slug, "--title", slug, "--prevention", "tests/test_x.py::test_x")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        folder = repo / "docs" / ("adr" if kind == "adr" else "known-issues")
        path = next(folder.glob(f"*-{slug}.md"))
        if extra:
            path.write_text(path.read_text(encoding="utf-8") + f"\n{extra}\n", encoding="utf-8")
        return path


class SpecTraceTest(Case):
    """R4.1, R4.2: S13."""

    def write_spec(self, repo: Path, s2_line: str) -> None:
        """Write an Implemented spec with two scenarios and a test that covers only S1.

        Args:
            repo: Project root.
            s2_line: The S2 scenario line.
        """
        (repo / "docs" / "specs" / "900-demo.md").write_text(
            "# SPEC-900：demo\n\n- **狀態**：Implemented\n\n## 5. 驗收標準\n\n- **S1（ok）**：\n  - **Given** a\n"
            f"{s2_line}\n  - **Given** b\n", encoding="utf-8")
        (repo / "tests" / "test_demo.py").write_text('"""Demo.\n\n@spec SPEC-900 S1\n"""\n', encoding="utf-8")

    def test_s13_untested_scenario_fails_module_project(self) -> None:
        """S13: S2 without a test fails at module scale; superseded S2 passes.

        @spec SPEC-003 S13
        """
        repo = project("module", self.tmp)
        self.write_spec(repo, "- **S2（edge）**：")
        res = run(repo, ".agents/bin/spec_trace.py")
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn("缺：S2", res.stdout)
        self.assertIn("spec trace", agentctl(repo, "check").stdout)
        self.write_spec(repo, "- **S2（edge）**：[Superseded by ADR-001]")
        self.assertEqual(run(repo, ".agents/bin/spec_trace.py").returncode, 0)

    def test_s42_failing_scenarios_only(self) -> None:
        """S42: with one of three scenarios failing, only it is listed, with its output and the docs show command.

        @spec SPEC-003 S42
        """
        repo = project("module", self.tmp)
        (repo / "docs" / "specs" / "006-three.md").write_text(
            "# SPEC-006\n\n- **狀態**：Approved\n\n- **S1（a）**：\n- **S2（b）**：\n- **S3（c）**：\n", encoding="utf-8")
        body = "".join(f'    def test_s{n}(self):\n        """S{n}.\n\n        @spec SPEC-006 S{n}\n        """\n'
                       f"        self.assertEqual({n}, {n if n < 3 else 0})\n\n" for n in (1, 2, 3))
        (repo / "tests" / "test_three.py").write_text(f'"""Three."""\nimport unittest\n\n\nclass T(unittest.TestCase):\n{body}',
                                                     encoding="utf-8")
        toml = repo / ".agents" / "project.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace("uv run python -m unittest", f"{shlex.quote(sys.executable)} -m unittest", 1),
                        encoding="utf-8")
        res = run(repo, ".agents/bin/spec_trace.py", "--failing")
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("❌ SPEC-006 S3：test_s3", res.stdout)
        self.assertIn("agentctl.py docs show SPEC-006 S3", res.stdout)
        self.assertNotIn("SPEC-006 S1", res.stdout)
        self.assertIn("AssertionError", res.stdout)

    def test_feature_project_only_reports(self) -> None:
        """R4.1: at feature scale a gap is a suggestion."""
        repo = project("feature", self.tmp)
        self.write_spec(repo, "- **S2（edge）**：")
        res = run(repo, ".agents/bin/spec_trace.py")
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertIn("feature 級只提醒", res.stdout)

    def test_tag_ranges(self) -> None:
        """R4.1: `@spec SPEC-001 S1 S3-S5` covers S1, S3, S4 and S5."""
        self.assertEqual(spec_trace.expand(" S1 S3-S5"), {"S1", "S3", "S4", "S5"})

    def test_new_spec_template_has_numbering(self) -> None:
        """R4.2: the spec template has R/S numbering, an Out of scope section and the @spec hint."""
        text = (project("feature", self.tmp) / "docs" / "specs" / "_TEMPLATE.md").read_text(encoding="utf-8")
        for needle in ("- **R1**", "### 不做 (Out of scope)", "- **S1（", "@spec SPEC-NNN S1"):
            self.assertIn(needle, text)


class DocsCheckTest(Case):
    """R4.4: S11, S12, S17 (document part)."""

    def test_s11_broken_reference_blocks_closeout(self) -> None:
        """S11: an ADR naming a missing ISSUE-099 must be fixed, and closeout refuses to run.

        @spec SPEC-003 S11
        """
        repo = project("system", self.tmp)
        self.add(repo, "adr", "cache", "起因是 ISSUE-099。範例寫在程式碼裡不算：`ISSUE-098`。")
        res = agentctl(repo, "docs", "check")
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn("ISSUE-099", res.stdout)
        self.assertNotIn("ISSUE-098", res.stdout)
        commits = run(repo, "git", "rev-list", "--count", "HEAD").stdout
        closeout = agentctl(repo, "closeout", "--agent", "test-agent", "--no-push")
        self.assertEqual(closeout.returncode, 1)
        self.assertIn("文件聯動", closeout.stdout + closeout.stderr)
        self.assertEqual(run(repo, "git", "rev-list", "--count", "HEAD").stdout, commits)

    def test_s12_missing_backlink_by_scale(self) -> None:
        """S12: a missing back-link is a suggestion at module scale and must be fixed at system scale.

        @spec SPEC-003 S12
        """
        for scale, code in (("module", 0), ("system", 1)):
            repo = project(scale, self.tmp / scale)
            self.add(repo, "issue", "lock")
            self.add(repo, "adr", "wal", "起因是 ISSUE-001。")
            res = agentctl(repo, "docs", "check")
            self.assertEqual(res.returncode, code, res.stdout)
            self.assertIn("缺反向連結", res.stdout)

    def test_s17_old_documents_are_suggestions_new_ones_must_fix(self) -> None:
        """S17: after raising the scale, old gaps are suggestions; a new ADR's missing back-link must be fixed.

        @spec SPEC-003 S17
        """
        repo = project("module", self.tmp)
        self.add(repo, "issue", "lock")
        self.add(repo, "adr", "old", "起因是 ISSUE-001。")
        commit_all(repo, "docs: old records")
        self.assertEqual(agentctl(repo, "scale", "set", "system", "--yes").returncode, 0)
        commit_all(repo, "chore: scale system")
        old = agentctl(repo, "docs", "check")
        self.assertEqual(old.returncode, 0, old.stdout)
        self.assertIn("基準前的文件", old.stdout)
        self.add(repo, "adr", "new", "也和 ISSUE-001 有關。")
        new = agentctl(repo, "docs", "check")
        self.assertEqual(new.returncode, 1, new.stdout)
        self.assertIn("ADR-002 提到 ISSUE-001", new.stdout)

    def test_number_conflict_and_resolved_without_test(self) -> None:
        """R4.4: two files with one number, and a resolved issue without a regression test, must be fixed."""
        repo = project("feature", self.tmp)
        self.add(repo, "issue", "one")
        (repo / "docs" / "known-issues" / "001-dup.md").write_text("# ISSUE-001\n\n- **狀態**：🟢 已根治\n\n## 4. 防回歸\n\nTODO\n",
                                                                     encoding="utf-8")
        res = agentctl(repo, "docs", "check")
        self.assertEqual(res.returncode, 1)
        self.assertIn("編號衝突", res.stdout)
        self.assertIn("狀態矛盾", res.stdout)


class TrackerAndPlanTest(Case):
    """R4.3, R4.5, R4.7."""

    def test_roadmap_and_supersedes(self) -> None:
        """R4.5: --roadmap opens an R-NN; --supersedes marks the old ADR and links both ways."""
        repo = project("system", self.tmp)
        self.add(repo, "adr", "first")
        road = repo / "docs" / "ROADMAP.md"
        road.write_text(road.read_text(encoding="utf-8").replace(
            "|---|---|---|---|---|---|", "|---|---|---|---|---|---|\n| R-01 | 決策 | 依 ADR-001 實作 | 進行中 | x | |", 1), encoding="utf-8")
        res = run(repo, TRACKER, "--add-adr", "second", "--title", "second", "--roadmap", "--supersedes", "ADR-001")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("ROADMAP 新增 R-02", res.stdout)
        self.assertIn("受影響的 ROADMAP 項目", res.stdout)
        old = next((repo / "docs" / "adr").glob("001-*.md")).read_text(encoding="utf-8")
        self.assertIn("Superseded by ADR-002", old)
        self.assertIn("Superseded by ADR-002", (repo / "docs" / "adr" / "DECISIONS.md").read_text(encoding="utf-8"))
        self.assertIn("取代 [ADR-001]", next((repo / "docs" / "adr").glob("002-*.md")).read_text(encoding="utf-8"))
        self.assertEqual(agentctl(repo, "docs", "check").returncode, 0)
        self.assertIn("ROADMAP：進行中 R-01", agentctl(repo, "status", "--brief").stdout)

    def test_supersedes_missing_adr_creates_nothing(self) -> None:
        """R4.5: replacing an ADR that does not exist is refused before anything is written."""
        repo = project("feature", self.tmp)
        res = run(repo, TRACKER, "--add-adr", "x", "--supersedes", "ADR-009")
        self.assertEqual(res.returncode, 1)
        self.assertEqual(list((repo / "docs" / "adr").glob("0*.md")), [])

    def test_plan_roles_follow_scope(self) -> None:
        """R4.7: module plans have the 3 baseline roles, system plans the 9 baseline roles (ADR-006's 11, merged
        into the review-role catalog by ADR-024), feature work gets none; the project also has its kickoff plan."""
        repo = project("system", self.tmp)
        self.assertTrue((repo / "docs" / "plans" / "_PLAN_TEMPLATE.md").is_file())
        for scope, roles in (("module", 3), ("system", 9)):
            res = agentctl(repo, "plan", f"Plan {scope}", "--scope", scope, "--task", "TASK-001")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            text = next((repo / "docs" / "plans").glob(f"*-plan-{scope}.md")).read_text(encoding="utf-8")
            self.assertEqual(text.count("- **不做什麼**："), roles)
            self.assertIn("mindmap", text)
            self.assertIn("角色衝突（由使用者決定）", text)
        agentctl(repo, "plan", "Small", "--scope", "feature")
        self.assertEqual(len(list((repo / "docs" / "plans").glob("0*.md"))), 3)  # 001-kickoff.md + the two plans


class HabitsTest(Case):
    """R4.9: S50, S51, S52."""

    def test_s50_habits_go_to_their_places_with_source(self) -> None:
        """S50: a project habit goes to PROJECT_RULES, a general one to TEMPLATE_FEEDBACK, both with the source.

        @spec SPEC-003 S50
        """
        repo = project("feature", self.tmp)
        source = "對話 2026-12-15 / .agents/conversations/x-summary.md"
        raw = ["project:這個專案的報表都放 reports/", "template:以後每個專案推送前都要先列出 commit"]
        report = habits.apply_habits(repo, raw, source)
        self.assertEqual(len(report.written), 2)
        rules = (repo / "docs" / "standards" / "PROJECT_RULES.md").read_text(encoding="utf-8")
        self.assertIn("這個專案的報表都放 reports/（出處：" + source, rules)
        feedback = (repo / "docs" / "TEMPLATE_FEEDBACK.md").read_text(encoding="utf-8")
        self.assertIn("**[TF-001]** 以後每個專案推送前都要先列出 commit | " + source + " | 待決定 |", feedback)
        again = habits.apply_habits(repo, raw, source)
        self.assertEqual((len(again.written), len(again.skipped)), (0, 2))

    def test_habit_close_to_a_rule_goes_to_the_user(self) -> None:
        """R4.9 step 2: text that overlaps a numbered rule is not written; the user decides."""
        repo = project("feature", self.tmp)
        report = habits.apply_habits(repo, ["project:本機服務只綁 127.0.0.1"], "x")
        self.assertEqual(report.written, [])
        self.assertIn("RULE-CORE-009", report.to_user[0][1])

    def test_invalid_habit_stops_closeout_early(self) -> None:
        """R4.9: a habit without a category is refused before closeout changes anything."""
        repo = project("feature", self.tmp)
        res = agentctl(repo, "closeout", "--agent", "t", "--no-push", "--habit", "沒有類別")
        self.assertEqual(res.returncode, 2)
        self.assertIn("類別", res.stderr)

    def test_s51_skill_is_only_a_draft(self) -> None:
        """S51: a procedure becomes a draft; skills, catalog and the always-loaded size do not change.

        @spec SPEC-003 S51
        """
        repo = project("feature", self.tmp)
        catalog = (repo / ".agents" / "skills" / "catalog.json").read_text(encoding="utf-8")
        before = json.loads(agentctl(repo, "context", "report", "--json").stdout)["always_loaded_chars"]
        habits.apply_habits(repo, ["skill:weekly-report:每週五把本週 commit 整理成報告"], "x")
        self.assertTrue((repo / ".agents" / "skill-drafts" / "weekly-report" / "SKILL.md").is_file())
        self.assertFalse((repo / ".agents" / "skills" / "weekly-report").exists())
        self.assertFalse((Path.home() / ".claude" / "skills" / "weekly-report").exists())
        self.assertEqual((repo / ".agents" / "skills" / "catalog.json").read_text(encoding="utf-8"), catalog)
        after = json.loads(agentctl(repo, "context", "report", "--json").stdout)["always_loaded_chars"]
        self.assertEqual(before, after)

    def test_s52_promotion_over_budget_is_refused(self) -> None:
        """S52: a draft that would exceed the budget is refused with sizes and merge candidates; a small one is promoted.

        @spec SPEC-003 S52
        """
        repo = project("feature", self.tmp)
        habits.apply_habits(repo, ["skill:huge:" + "很長的說明" * 3000], "x")
        refused = agentctl(repo, "skill", "promote", "huge", "--yes")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("超過上限", refused.stdout)
        self.assertIn("可以改成併入現有的 skill", refused.stdout)
        self.assertTrue((repo / ".agents" / "skill-drafts" / "huge").is_dir())
        habits.apply_habits(repo, ["skill:weekly-report:每週五整理報告"], "x")
        preview = agentctl(repo, "skill", "promote", "weekly-report")
        self.assertEqual(preview.returncode, 0)
        self.assertFalse((repo / ".agents" / "skills" / "weekly-report").exists())
        done = agentctl(repo, "skill", "promote", "weekly-report", "--yes")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertTrue((repo / ".agents" / "skills" / "weekly-report" / "SKILL.md").is_file())
        catalog = json.loads((repo / ".agents" / "skills" / "catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(catalog["skills"]["weekly-report"]["tier"], "project")


class FeedbackConsolidationTest(Case):
    """R4.9 steps 5–6: S53 and TEMPLATE_FEEDBACK hygiene."""

    def feedback(self, name: str, rows: list[str]) -> Path:
        """Write a project with a TEMPLATE_FEEDBACK table.

        Args:
            name: Project folder name.
            rows: Table rows.

        Returns:
            The feedback file.
        """
        project = self.tmp / "projects" / name
        path = project / "docs" / "TEMPLATE_FEEDBACK.md"
        path.parent.mkdir(parents=True)
        (project / ".agents").mkdir()
        (project / ".agents" / "framework.lock").write_text("{}", encoding="utf-8")  # marks a tracked project
        (project / "scripts").mkdir()
        (project / "scripts" / "agentctl.py").write_text("", encoding="utf-8")
        path.write_text("# TF\n\n| 日期 | 建議 | 來源（對話 / 任務） | 狀態 |\n|---|---|---|---|\n" + "\n".join(rows) + "\n", encoding="utf-8")
        return path

    def test_s53_duplicates_merge_and_projects_stay_untouched(self) -> None:
        """S53: two similar rows with the same source become one item listing both projects.

        @spec SPEC-003 S53
        """
        a = self.feedback("app_a", ["| 2026-12-01 | **推送前列出 commit**：每次推送前列出 | gemini / A12 | 待決定 |"])
        b = self.feedback("app_b", ["| 2026-12-02 | **推送前先列出 commits**：列出再推 | gemini / A12 | 待決定 |",
                                    "| 2026-12-02 | **深色模式**：網頁支援深色 | 使用者 | 待決定 |"])
        hashes = [hashlib.sha256(p.read_bytes()).hexdigest() for p in (a, b)]
        path, rows, groups = feedback_consolidate.consolidate([self.tmp / "projects"], 2, self.tmp / "reports", registered=False)
        self.assertEqual((rows, groups), (3, 2))
        text = path.read_text(encoding="utf-8")
        self.assertIn("`app_a`（2026-12-01）、`app_b`（2026-12-02）", text)
        self.assertEqual([hashlib.sha256(p.read_bytes()).hexdigest() for p in (a, b)], hashes)

    def test_feedback_rows_need_a_source_and_open_rows_are_capped(self) -> None:
        """R4.9 step 6: a row without a source and more than 30 open rows are reported by docs lint."""
        root = self.tmp / "p"
        rows = ["| 2026-12-01 | 沒有出處 |  | 待決定 |"] + [f"| 2026-12-01 | idea {n} | src | 待決定 |" for n in range(31)]
        (root / "docs").mkdir(parents=True)
        (root / "docs" / "TEMPLATE_FEEDBACK.md").write_text("| 日期 | 建議 | 來源 | 狀態 |\n|---|---|---|---|\n" + "\n".join(rows) + "\n",
                                                            encoding="utf-8")
        warnings = docs_lint.feedback_issues(root)
        self.assertTrue(any("沒有寫出處" in w for w in warnings))
        self.assertTrue(any("feedback-consolidate" in w for w in warnings))


if __name__ == "__main__":
    unittest.main()
