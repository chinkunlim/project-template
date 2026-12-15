#!/usr/bin/env python3
"""Acceptance tests for SPEC-003 phase 6 (standards, debt ceilings, optional tests: R6.1–R6.5, S15, S16)."""

from __future__ import annotations

import logging
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_spec003_phase3 import TEMPLATE_ROOT, agentctl, commit_all, project, run

sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))

import debt  # noqa: E402
import optional_tests  # noqa: E402
import project_config  # noqa: E402
import scale as sc  # noqa: E402

logger = logging.getLogger(__name__)
NEW_STANDARDS = (
    "security/owasp_top10.md", "security/day_one.md", "security/prompt_injection.md", "architecture/twelve_factor.md",
    "architecture/access_modes.md", "coding/crud.md", "coding/patterns.md", "coding/observability.md",
    "coding/external_services.md", "coding/browser_automation.md", "testing/optional_tests.md",
)


class Case(unittest.TestCase):
    """A temporary folder per test."""

    def setUp(self) -> None:
        """Create the folder."""
        self.tmp = Path(tempfile.mkdtemp(prefix="spec003p6-"))

    def tearDown(self) -> None:
        """Delete the folder."""
        shutil.rmtree(self.tmp, ignore_errors=True)


class StandardsTest(unittest.TestCase):
    """R6.1, R6.2, R6.5: the new standards are written, indexed and loadable."""

    def test_new_standards_are_indexed_and_loaded_by_a_skill(self) -> None:
        """Every new file has numbered rules, a row in STANDARDS.md and a reference from its loader skill."""
        std = TEMPLATE_ROOT / "docs" / "standards"
        index = (std / "STANDARDS.md").read_text(encoding="utf-8")
        skills = "".join(p.read_text(encoding="utf-8") for p in (TEMPLATE_ROOT / ".agents" / "skills").glob("*/SKILL.md"))
        for rel in NEW_STANDARDS:
            text = (std / rel).read_text(encoding="utf-8")
            self.assertRegex(text, r"\*\*RULE-[A-Z]+-\d{3}\*\*", rel)
            self.assertIn(f"[`{rel}`]({rel})", index, rel)
            self.assertIn(f"docs/standards/{rel}", skills, rel)

    def test_extended_rules_and_conversation_methods(self) -> None:
        """C11 atomic writes, B4 spike / dry-run / archive, and A5 conversation methods are present."""
        std = TEMPLATE_ROOT / "docs" / "standards"
        self.assertIn("RULE-CODE-035", (std / "coding" / "principles.md").read_text(encoding="utf-8"))
        guard = (std / "coding" / "data_guard.md").read_text(encoding="utf-8")
        for rule in ("RULE-DATA-006", "RULE-DATA-007", "RULE-DATA-008"):
            self.assertIn(rule, guard)
        self.assertIn("和 AI 對話的方法", (std / "MULTI_AGENT_COLLABORATION.md").read_text(encoding="utf-8"))

    def test_docs_lint_passes(self) -> None:
        """Every rule's check exists and nothing is duplicated."""
        res = run(TEMPLATE_ROOT, "scripts/agentctl.py", "docs", "lint")
        self.assertEqual(res.returncode, 0, res.stdout)


class MappingTest(Case):
    """R6.2: OWASP Top 10 and Twelve-Factor mapping in ARCHITECTURE.md."""

    def test_new_project_has_sections_to_fill(self) -> None:
        """A new system project gets both sections with `待填` cells; scan reports them."""
        repo = project("system", self.tmp)
        gaps = sc.mapping_gaps(repo)
        self.assertTrue(any("待填" in g for g in gaps), gaps)
        scan = run(repo, ".agents/skills/compliance-scanner/scripts/scan_compliance.py", "--skip-tests")
        self.assertIn("OWASP／Twelve-Factor", scan.stdout)

    def test_upgrade_adds_sections_without_overwriting(self) -> None:
        """Raising a module project to system appends the sections and keeps the rest of the file."""
        repo = project("module", self.tmp)
        arch = repo / "docs" / "architecture" / "ARCHITECTURE.md"
        arch.write_text("# 系統架構\n\n## 系統概覽\n\n自己寫的內容。\n", encoding="utf-8")
        commit_all(repo, "docs: architecture")
        self.assertEqual(agentctl(repo, "scale", "set", "system", "--yes").returncode, 0)
        text = arch.read_text(encoding="utf-8")
        self.assertIn("自己寫的內容。", text)
        self.assertIn(sc.OWASP_HEADING, text)
        self.assertIn(sc.TWELVE_HEADING, text)

    def test_template_mapping_is_complete(self) -> None:
        """The template's own ARCHITECTURE.md has no pending cell."""
        self.assertEqual(sc.mapping_gaps(TEMPLATE_ROOT), [])


class DebtCeilingTest(Case):
    """R6.3: technical-debt ceilings only go down."""

    def test_counts(self) -> None:
        """Mixins, broad excepts and untyped functions are counted."""
        source = ("class ReportMixin:\n    pass\n\n\nclass A(ReportMixin):\n    pass\n\n\n"
                  "def f(x):\n    try:\n        return x\n    except Exception:\n        raise\n\n\n"
                  "def g(x: int) -> int:\n    return x\n")
        self.assertEqual(debt.count_file(source), {"mixins": 2, "broad_excepts": 1, "untyped_functions": 1})

    def test_new_project_starts_at_its_own_counts_and_blocks_growth(self) -> None:
        """A new project's ceilings equal its counts; adding a Mixin is blocked; raising a ceiling is blocked."""
        repo = project("feature", self.tmp)
        config = project_config.load_config(repo)
        counts = debt.count_project(repo, project_config.source_dirs(repo, config))
        self.assertEqual(config["quality"]["ceilings"], counts)
        guard = ".agents/skills/code-review-guard/scripts/review_guard.py"
        self.assertEqual(run(repo, guard).returncode, 0)
        extra = repo / "src" / "scaleproj" / "services" / "extra.py"
        extra.write_text('"""Extra."""\n\nimport logging\n\nlogger = logging.getLogger(__name__)\n\n\n'
                         'class CacheMixin:\n    """A mixin."""\n', encoding="utf-8")
        blocked = run(repo, guard)
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("[Debt] `mixins`", blocked.stdout)
        extra.unlink()
        toml = repo / ".agents" / "project.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace("mixins = 0", "mixins = 3"), encoding="utf-8")
        raised = run(repo, guard)
        self.assertIn("上限只能往下調", raised.stdout)


class OptionalTestsTest(Case):
    """R6.4: S15 — optional tests run only with `check --extra`."""

    def test_s15_only_security_runs_bandit_and_semgrep(self) -> None:
        """S15: with only `security` on, the plan is Bandit and Semgrep and nothing else.

        @spec SPEC-003 S15
        """
        config = {"architecture": {"source_roots": ["src/app"]},
                  "testing": {"optional": {"security": True, "load": False, "crud": False}}}
        gates, notes = optional_tests.plan(config)
        self.assertEqual([name for name, _cmd in gates], ["extra: security (bandit)", "extra: security (semgrep)"])
        self.assertTrue(all("src/app" in cmd for _n, cmd in gates))
        self.assertEqual(notes, [])

    def test_extra_runs_only_when_asked(self) -> None:
        """A switched-on test runs with `check --extra` and never in a plain `check`."""
        repo = project("feature", self.tmp)
        toml = repo / ".agents" / "project.toml"
        text = toml.read_text(encoding="utf-8").replace("security = false", "security = true")
        text = text.replace("[testing.optional.commands]\n", '[testing.optional.commands]\nsecurity = "echo extra-security-ran"\n')
        toml.write_text(text, encoding="utf-8")
        plain = agentctl(repo, "check", "--verbose")
        self.assertNotIn("extra-security-ran", plain.stdout)
        extra = agentctl(repo, "check", "--extra", "--verbose")
        self.assertIn("extra-security-ran", extra.stdout)

    def test_switch_without_command_is_explained(self) -> None:
        """A switch with no default command says how to configure it."""
        _gates, notes = optional_tests.plan({"testing": {"optional": {"load": True}}})
        self.assertIn("[testing.optional.commands]", notes[0])


class FeedbackCoverageTest(unittest.TestCase):
    """S16: every one of the 106 feedback items has exactly one place in SPEC-003 §6."""

    def test_s16_every_item_is_assigned_once(self) -> None:
        """S16 (template side): §6 assigns 106 distinct items, none twice.

        The source project's statuses are written from this table with the user's consent; then
        `collect_feedback.py` on that project lists no undecided row.

        @spec SPEC-003 S16
        """
        spec = (TEMPLATE_ROOT / "docs" / "specs" / "003-integrate-gemini-feedback.md").read_text(encoding="utf-8")
        section = spec.split("## 6. 回饋編號對照", 1)[1].split("\n## 7", 1)[0]
        ids = re.findall(r"\b([A-G]\d{1,2})\b", section)
        self.assertEqual(len(ids), 106, sorted(ids))
        self.assertEqual(len(set(ids)), 106)


if __name__ == "__main__":
    unittest.main()
