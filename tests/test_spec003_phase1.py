#!/usr/bin/env python3
"""Acceptance tests for SPEC-003 phase 1 (rule slimming, on-demand loading, token-saving tools).

Each test names the SPEC-003 requirement (R8.x) or scenario (Sx) it covers.
"""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import check_runner  # noqa: E402

from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)

TEST_ENV = {
    "GIT_AUTHOR_NAME": "Template Test", "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Template Test", "GIT_COMMITTER_EMAIL": "test@example.com",
    "GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "maintenance.auto", "GIT_CONFIG_VALUE_0": "false",
    "GIT_CONFIG_KEY_1": "gc.auto", "GIT_CONFIG_VALUE_1": "0",
    "TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1",
}
OLD_BIG_FILES = ("CODING_PRINCIPLES.md", "ARCHITECTURE_RULES.md", "TESTING_AND_QUALITY.md")


def run(cwd: Path, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    """Run a command in `cwd` and capture its output.

    Args:
        cwd: Working directory.
        *args: Command and arguments; a leading `.py` path runs with the current Python.
        env: Extra environment variables.

    Returns:
        The completed process.
    """
    cmd = [sys.executable, *args] if args[0].endswith(".py") else list(args)
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env={**os.environ, **TEST_ENV, **(env or {})})


class TemplateContentTest(unittest.TestCase):
    """S28, S31, S36, R8.5–R8.7: the template's own rules after the restructure."""

    def test_context_within_limits(self) -> None:
        """S28: AGENTS.md ≤ 4,000 chars, board ≤ 40 lines, no volatile content, report succeeds.

        @spec SPEC-003 S28
        """
        res = run(TEMPLATE_ROOT, "scripts/agentctl.py", "context", "report", "--json")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        report = json.loads(res.stdout)
        self.assertLessEqual(report["agents_md_chars"], 4000)
        self.assertLessEqual(report["board_lines"], 40)
        self.assertEqual(report["volatile"], [])

    def test_docs_lint_passes_on_template(self) -> None:
        """S31: the template has no duplicate rules, broken links, or unregistered standards.

        @spec SPEC-003 S31
        """
        res = run(TEMPLATE_ROOT, "scripts/agentctl.py", "docs", "lint")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_old_big_files_removed(self) -> None:
        """S31: the three old large standards files are gone and nothing links to them.

        @spec SPEC-003 S31
        """
        for name in OLD_BIG_FILES:
            self.assertFalse((TEMPLATE_ROOT / "docs" / "standards" / name).exists(), name)
        for path in [TEMPLATE_ROOT / "AGENTS.md", *(TEMPLATE_ROOT / "docs" / "standards").rglob("*.md"),
                     *(TEMPLATE_ROOT / ".agents" / "skills").rglob("SKILL.md")]:
            text = path.read_text(encoding="utf-8")
            for name in OLD_BIG_FILES:
                self.assertNotIn(name, text, f"{path} still mentions {name}")

    def test_agents_md_shape(self) -> None:
        """R8.5, R8.6, S36: precedence present; no task-routing table, command table or tree.

        @spec SPEC-003 S36
        """
        text = (TEMPLATE_ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("優先順序", text)
        self.assertNotIn("任務情境", text, "the task-routing table moved into skills (R8.16)")
        self.assertNotIn("使用者說什麼", text)
        self.assertNotIn("TREE_START", text)
        self.assertRegex(text, r"\*\*RULE-CORE-001\*\*")

    def test_task_standards_referenced_by_skills(self) -> None:
        """S36: every standard classified 依任務 is referenced by at least one SKILL.md.

        @spec SPEC-003 S36
        """
        index = (TEMPLATE_ROOT / "docs" / "standards" / "STANDARDS.md").read_text(encoding="utf-8")
        task_rows = re.findall(r"\| \[`([^`]+)`\]\([^)]+\) \| 依任務 \|", index)
        self.assertTrue(task_rows)
        skills = "".join(p.read_text(encoding="utf-8") for p in (TEMPLATE_ROOT / ".agents" / "skills").rglob("SKILL.md"))
        for rel in task_rows:
            self.assertIn(f"docs/standards/{rel}", skills, rel)

    def test_new_project_agents_md_is_small(self) -> None:
        """R8.6: a freshly scaffolded project's AGENTS.md also stays within 4,000 characters."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "fresh"
            os.environ.update(TEST_ENV)
            scaffold_project(root, "fresh", stack="python")
            self.assertLessEqual(len((root / "AGENTS.md").read_text(encoding="utf-8")), 4000)
            self.assertEqual(run(root, "scripts/agentctl.py", "docs", "lint").returncode, 0)


class ScaffoldedProject(unittest.TestCase):
    """Base class: one scaffolded python project per test."""

    def setUp(self) -> None:
        """Scaffold a python project in a temporary folder with its own DATA_DIR."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "demo"
        self.data = Path(self.tmp.name) / "data"
        os.environ.update(TEST_ENV)
        scaffold_project(self.root, "demo", stack="python")
        self.std = self.root / "docs" / "standards"

    def tearDown(self) -> None:
        """Remove the temporary project."""
        self.tmp.cleanup()

    def agentctl(self, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
        """Run the project's agentctl.

        Args:
            *args: Sub-command and options.
            env: Extra environment variables.

        Returns:
            The completed process.
        """
        return run(self.root, "scripts/agentctl.py", *args, env={"DATA_DIR": str(self.data), **(env or {})})

    def append(self, rel: str, text: str) -> None:
        """Append text to a project file.

        Args:
            rel: Repo-relative path.
            text: Text to append.
        """
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text((path.read_text(encoding="utf-8") if path.exists() else "") + text, encoding="utf-8")


class DocsLintTest(ScaffoldedProject):
    """S29, S30, S37, S39, S47: deterministic rule checks."""

    def lint(self) -> subprocess.CompletedProcess:
        """Run `agentctl docs lint`.

        Returns:
            The completed process.
        """
        return self.agentctl("docs", "lint")

    def test_clean_project_passes(self) -> None:
        """A new project passes docs lint."""
        res = self.lint()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_duplicate_rule_definition(self) -> None:
        """S29: the same rule ID defined in two files is an error naming both places.

        @spec SPEC-003 S29
        """
        self.append(".agents/skills/tdd-bugfix/SKILL.md", "\n- **RULE-CODE-010**：重複定義。[人工]\n")
        res = self.lint()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("RULE-CODE-010", res.stdout)
        self.assertIn("tdd-bugfix/SKILL.md", res.stdout)

    def test_unknown_check_tag(self) -> None:
        """S30: a rule tagged with a check that does not exist is reported.

        @spec SPEC-003 S30
        """
        self.append("docs/standards/coding/principles.md", "\n- **RULE-CODE-999**：測試。[檢查：review_guard:no_such_rule]\n")
        res = self.lint()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("review_guard:no_such_rule", res.stdout)

    def test_task_standard_without_skill(self) -> None:
        """S37: a 依任務 standard that no SKILL.md references cannot be loaded.

        @spec SPEC-003 S37
        """
        (self.std / "coding" / "orphan.md").write_text("# Orphan\n\n- **RULE-CODE-998**：孤兒。[人工]\n", encoding="utf-8")
        self.append("docs/standards/STANDARDS.md", "| [`coding/orphan.md`](coding/orphan.md) | 依任務 | 測試 | - |\n")
        res = self.lint()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("coding/orphan.md", res.stdout)

    def test_unregistered_standard(self) -> None:
        """R8.1: a standards file missing from the STANDARDS.md index is reported."""
        (self.std / "coding" / "unlisted.md").write_text("# Unlisted\n", encoding="utf-8")
        res = self.lint()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("coding/unlisted.md", res.stdout)

    def test_skill_mentions_missing_command(self) -> None:
        """S39: a SKILL.md that names a non-existent agentctl command is reported.

        @spec SPEC-003 S39
        """
        self.append(".agents/skills/tdd-bugfix/SKILL.md", "\n執行 `python3 scripts/agentctl.py no-such-command`。\n")
        res = self.lint()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("no-such-command", res.stdout)

    def test_manual_rule_cannot_be_dropped(self) -> None:
        """S47: deleting a [人工] rule recorded in the rules lock is an error.

        @spec SPEC-003 S47
        """
        path = self.std / "coding" / "principles.md"
        text = path.read_text(encoding="utf-8")
        manual = next(ln for ln in text.splitlines() if "[人工]" in ln and "**RULE-" in ln)
        path.write_text(text.replace(manual + "\n", ""), encoding="utf-8")
        res = self.lint()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn(re.search(r"RULE-[A-Z]+-\d+", manual).group(0), res.stdout)

    def test_semantic_report_only(self) -> None:
        """S35: --semantic writes a report under DATA_DIR/reports and changes no document.

        @spec SPEC-003 S35
        """
        before = {p: p.read_text(encoding="utf-8") for p in self.std.rglob("*.md")}
        res = self.agentctl("docs", "lint", "--semantic")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertTrue(list((self.data / "reports").glob("docs-semantic-*.md")))
        self.assertEqual(before, {p: p.read_text(encoding="utf-8") for p in self.std.rglob("*.md")})


class DocsShowAndStatsTest(ScaffoldedProject):
    """R8.13, S46: read one section; count rule hits."""

    def test_show_spec_requirement(self) -> None:
        """R8.13: `docs show SPEC-001 S2` prints only that scenario."""
        spec = self.root / "docs" / "specs" / "001-demo.md"
        spec.write_text("# SPEC-001\n\n- **S1（a）**：\n  - **Given** x\n- **S2（b）**：\n  - **Given** y\n- **S3（c）**：\n", encoding="utf-8")
        res = self.agentctl("docs", "show", "SPEC-001", "S2")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("Given** y", res.stdout)
        self.assertNotIn("Given** x", res.stdout)
        self.assertNotIn("S3", res.stdout)

    def test_show_rule(self) -> None:
        """R8.13: `docs show RULE-CORE-001` prints the rule line."""
        res = self.agentctl("docs", "show", "RULE-CORE-001")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("RULE-CORE-001", res.stdout)

    def test_rule_hits_logged_and_counted(self) -> None:
        """S46, S33: a blocked rule is logged with ID and time only, and the message names the rule and fix.

        @spec SPEC-003 S46 S33
        """
        bad = self.root / "src" / "demo" / "services" / "bad.py"
        bad.write_text("def f(x):\n    return x\n", encoding="utf-8")
        guard = self.root / ".agents" / "skills" / "code-review-guard" / "scripts" / "review_guard.py"
        res = run(self.root, str(guard), str(self.root), env={"DATA_DIR": str(self.data)})
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("RULE-CORE-001", res.stdout)
        lines = (self.data / "logs" / "rule-hits.jsonl").read_text(encoding="utf-8").splitlines()
        entry = json.loads(lines[0])
        self.assertEqual(set(entry), {"rule", "source", "time"})
        stats = self.agentctl("docs", "stats", "--json")
        self.assertGreaterEqual(json.loads(stats.stdout)["RULE-CORE-001"], 1)

    def test_json_findings_have_fix_and_next_command(self) -> None:
        """S38: JSON findings carry rule, file, line, fix and next_command.

        @spec SPEC-003 S38
        """
        bad = self.root / "src" / "demo" / "services" / "bad.py"
        bad.write_text("def f(x):\n    return x\n", encoding="utf-8")
        guard = self.root / ".agents" / "skills" / "code-review-guard" / "scripts" / "review_guard.py"
        res = run(self.root, str(guard), str(self.root), "--json", env={"DATA_DIR": str(self.data)})
        findings = json.loads(res.stdout)["issues"]
        self.assertTrue(findings)
        self.assertTrue({"rule", "file", "line", "fix", "next_command"} <= set(findings[0]))


class CheckRunnerTest(ScaffoldedProject):
    """S34, S40, S44, S45: compact output, changed files, test cache."""

    def test_compact_success_and_detailed_failure(self) -> None:
        """S34: a passing gate prints one line; a failing gate prints its output.

        @spec SPEC-003 S34
        """
        ok = check_runner.run_gate("ok", [sys.executable, "-c", "print('lots\\nof\\noutput')"], self.root, verbose=False)
        self.assertEqual(ok.returncode, 0)
        self.assertEqual(len(ok.summary.splitlines()), 1)
        bad = check_runner.run_gate("bad", [sys.executable, "-c", "import sys; print('why'); sys.exit(1)"], self.root, verbose=False)
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("why", bad.summary)

    def test_changed_files_only(self) -> None:
        """S40: --changed limits the review to files in the git diff.

        @spec SPEC-003 S40
        """
        (self.root / "src" / "demo" / "services" / "a.py").write_text('"""A."""\n', encoding="utf-8")
        changed = check_runner.changed_files(self.root)
        self.assertIn("src/demo/services/a.py", changed)
        self.assertNotIn("src/demo/config/settings.py", changed)

    def test_cache_hit_then_invalidated(self) -> None:
        """S44, S45: same code -> cache hit; one edited line -> miss.

        @spec SPEC-003 S44 S45
        """
        key1 = check_runner.cache_key(self.root)
        check_runner.store_pass(self.root, key1, self.data)
        self.assertTrue(check_runner.cache_hit(self.root, key1, self.data))
        (self.root / "src" / "demo" / "services" / "greeting.py").write_text('"""Changed."""\n', encoding="utf-8")
        key2 = check_runner.cache_key(self.root)
        self.assertNotEqual(key1, key2)
        self.assertFalse(check_runner.cache_hit(self.root, key2, self.data))


class StatusAndSyncTest(ScaffoldedProject):
    """S43, S48, S49, S32, R8.27: brief status, entry files, prune, hook, path rules."""

    def test_status_brief(self) -> None:
        """S43: `status --brief` prints at most 20 lines.

        @spec SPEC-003 S43
        """
        res = self.agentctl("status", "--brief")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertLessEqual(len(res.stdout.strip().splitlines()), 20)

    def test_only_two_entry_files(self) -> None:
        """S48: a new project has CLAUDE.md and GEMINI.md only.

        @spec SPEC-003 S48
        """
        self.assertTrue((self.root / "CLAUDE.md").exists())
        self.assertTrue((self.root / "GEMINI.md").exists())
        for rel in (".github/copilot-instructions.md", ".cursor", ".windsurf"):
            self.assertFalse((self.root / rel).exists(), rel)

    def test_prune_dry_run_then_apply(self) -> None:
        """S49: --prune --dry-run lists retired entry files only and deletes nothing; --yes deletes them.

        @spec SPEC-003 S49
        """
        (self.root / ".cursor" / "rules").mkdir(parents=True)
        (self.root / ".cursor" / "rules" / "00-project-constitution.mdc").write_text("x", encoding="utf-8")
        (self.root / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
        (self.root / ".github" / "workflows" / "ci.yml").write_text("x", encoding="utf-8")
        res = self.agentctl("sync", "--prune", "--dry-run")
        self.assertIn(".cursor/rules/00-project-constitution.mdc", res.stdout)
        self.assertNotIn("workflows", res.stdout)
        self.assertTrue((self.root / ".cursor" / "rules" / "00-project-constitution.mdc").exists())
        self.agentctl("sync", "--prune", "--yes")
        self.assertFalse((self.root / ".cursor" / "rules" / "00-project-constitution.mdc").exists())
        self.assertTrue((self.root / ".github" / "workflows" / "ci.yml").exists())

    def test_session_start_hook_is_project_local(self) -> None:
        """S43: sync writes a SessionStart hook in the project's .claude/settings.json, not in HOME.

        @spec SPEC-003 S43
        """
        home = Path(self.tmp.name) / "home"
        home.mkdir()
        self.agentctl("sync", env={"HOME": str(home)})
        settings = json.loads((self.root / ".claude" / "settings.json").read_text(encoding="utf-8"))
        self.assertIn("status --brief", json.dumps(settings["hooks"]["SessionStart"]))
        self.assertEqual(list(home.iterdir()), [])

    def test_path_scoped_rules(self) -> None:
        """S32: [context.paths] produces a nested CLAUDE.md and a GEMINI.md mapping.

        @spec SPEC-003 S32
        """
        toml = self.root / ".agents" / "project.toml"
        entry = '"src/demo/entrypoints/**" = ["web/fastapi_mcp.md"]\n'
        text = toml.read_text(encoding="utf-8")  # new projects already have the table (SPEC-010 R5): add to it
        text = text.replace("[context.paths]\n", "[context.paths]\n" + entry, 1) if "[context.paths]\n" in text else text + "\n[context.paths]\n" + entry
        toml.write_text(text, encoding="utf-8")
        res = self.agentctl("sync")
        self.assertEqual(res.returncode, 0, res.stderr)
        nested = (self.root / "src" / "demo" / "entrypoints" / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("docs/standards/web/fastapi_mcp.md", nested)
        self.assertIn("src/demo/entrypoints/**", (self.root / "GEMINI.md").read_text(encoding="utf-8"))

    def test_help_maps_user_words(self) -> None:
        """R8.6: `agentctl help 收工` shows the closeout command."""
        res = self.agentctl("help", "收工")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("closeout", res.stdout)


if __name__ == "__main__":
    unittest.main()
