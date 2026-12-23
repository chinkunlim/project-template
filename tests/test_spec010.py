#!/usr/bin/env python3
"""SPEC-010: rules checked by tools, rules at the right moment, fewer manual steps, smaller MCP, honest network errors."""

from __future__ import annotations

import contextlib
import io
import logging
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import netcheck  # noqa: E402
import path_rules  # noqa: E402
import rule_registry  # noqa: E402
from project_config import RUFF_RULES  # noqa: E402

from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)
TEST_ENV = {"TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1"}
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.com"}
for _var in ("AI_AGENT_NAME", "CLAUDECODE", "GEMINI_CLI", "AGENT_MODE", "AGENTCTL_PROJECT_ROOT", "AGENTCTL_FRAMEWORK_DIR"):
    os.environ.pop(_var, None)
SWALLOW = ('"""Sync helpers."""\n\nimport logging\n\nlogger = logging.getLogger(__name__)\n\n\n'
           'def sync() -> None:\n    """Try the sync and ignore every error."""\n    try:\n        int("x")\n'
           '    except Exception:\n        pass\n')
MODULE = ('"""Cache helpers."""\n\nimport logging\n\nlogger = logging.getLogger(__name__)\n\n\n'
          'def ttl(seconds: int) -> int:\n    """Clamp a TTL.\n\n    Args:\n        seconds: Requested TTL.\n\n'
          '    Returns:\n        TTL between 1 and 3600.\n    """\n    return max(1, min(seconds, 3600))\n')


def run(cwd: Path, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    """Run a command in `cwd` (a leading `.py` runs with this interpreter); CI is unset so `check` may fix.

    Args:
        cwd: Working directory.
        *args: Command and arguments.
        env: Extra environment variables.

    Returns:
        The completed process.
    """
    cmd = [sys.executable, *args] if args[0].endswith(".py") else list(args)
    base = {k: v for k, v in os.environ.items() if k != "CI"}
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env={**base, **TEST_ENV, **GIT_ENV, **(env or {})})


def ruff(project: Path, *paths: str) -> subprocess.CompletedProcess:
    """Lint with the project's own ruff settings.

    Args:
        project: Project root (its `pyproject.toml` is used).
        *paths: Paths to lint.

    Returns:
        The completed process.
    """
    return subprocess.run([sys.executable, "-m", "ruff", "check", "--output-format", "concise", *paths],
                          cwd=project, capture_output=True, text=True)


class ProjectCase(unittest.TestCase):
    """One api+db+web project per class (read-mostly scenarios)."""

    @classmethod
    def setUpClass(cls) -> None:
        """Scaffold it with an offline test command."""
        cls.tmp = Path(tempfile.mkdtemp(prefix="spec010-"))
        cls.root = cls.tmp / "app"
        with mock.patch.dict(os.environ, TEST_ENV):
            scaffold_project(cls.root, "app", stack="python", addons=["api", "db", "web"])
        toml = cls.root / ".agents" / "project.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace(
            'test = "uv run python -m unittest discover -s tests -t . -b"',
            f'test = "{shlex.quote(sys.executable)} -m unittest discover -s tests -v"'), encoding="utf-8")
        run(cls.root, "git", "commit", "-qam", "chore(test): offline test command\n\nAgent: test-harness")

    @classmethod
    def tearDownClass(cls) -> None:
        """Delete it."""
        shutil.rmtree(cls.tmp, ignore_errors=True)


class ToolRulesTest(ProjectCase):
    """A1: rules checked by ruff instead of memory."""

    def test_swallowed_error_is_reported_with_its_rule(self) -> None:
        """@spec SPEC-010 S1: `except Exception: pass` in services is reported with RULE-CODE-032."""
        target = self.root / "src" / "app" / "services" / "sync.py"
        target.write_text(SWALLOW, encoding="utf-8")
        try:
            res = ruff(self.root, "src/app/services/sync.py")
            self.assertNotEqual(res.returncode, 0)
            self.assertRegex(res.stdout, r"BLE001|S110")
            lines = rule_registry.ruff_rule_lines(res.stdout)
            self.assertTrue(any("RULE-CODE-032" in ln for ln in lines), lines)
        finally:
            target.unlink()
        self.assertEqual(ruff(self.root, "src/app/services").returncode, 0)

    def test_generated_project_is_clean(self) -> None:
        """@spec SPEC-010 S2: an api+db+web project passes its own ruff settings (S608 fixed)."""
        res = ruff(self.root, "src", "tests")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        backup = (self.root / "src" / "app" / "adapters" / "db" / "backup.py").read_text(encoding="utf-8")
        self.assertIn("table.replace('\"', '\"\"')", backup)

    def test_rule_tags_and_registry(self) -> None:
        """@spec SPEC-010 S3: the ruff-enforced rules are tagged and registered; new projects enable RUFF_RULES."""
        for rule_id, check in (("RULE-CODE-004", "ruff:print"), ("RULE-CODE-028", "ruff:private"),
                               ("RULE-CODE-032", "ruff:except"), ("RULE-SEC-024", "ruff:injection")):
            self.assertEqual(rule_registry.CHECKS[check][0], rule_id)
            found = [p for p in (TEMPLATE_ROOT / "docs" / "standards").rglob("*.md")
                     if re.search(rf"\*\*{rule_id}\*\*.*\[檢查：{re.escape(check)}\]", p.read_text(encoding="utf-8"))]
            self.assertTrue(found, rule_id)
        pyproject = (self.root / "pyproject.toml").read_text(encoding="utf-8")
        select = re.search(r"^select = \[(.*?)\]", pyproject, re.M | re.S).group(1)
        self.assertEqual(re.findall(r'"([A-Z]+[0-9]*)"', select), list(RUFF_RULES))
        manual = sum(p.read_text(encoding="utf-8").count("[人工]") for p in (TEMPLATE_ROOT / "docs" / "standards").rglob("*.md"))
        self.assertLess(manual, 184)

    def test_update_hints_missing_ruff_rules(self) -> None:
        """@spec SPEC-010 S4: an older project gets one hint; its pyproject.toml is not changed."""
        import update_framework

        old = self.tmp / "old"
        old.mkdir(exist_ok=True)
        text = '[tool.ruff.lint]\nselect = ["E", "F"]\n'
        (old / "pyproject.toml").write_text(text, encoding="utf-8")
        hint = update_framework.ruff_rules_hint(old, update_framework.template_ruff_rules(TEMPLATE_ROOT))
        self.assertIn("BLE001", hint)
        self.assertEqual((old / "pyproject.toml").read_text(encoding="utf-8"), text)
        self.assertEqual(update_framework.ruff_rules_hint(self.root, list(RUFF_RULES)), "")


class RightMomentTest(ProjectCase):
    """A2, A3: rules shown where and when they apply."""

    def test_default_paths_and_nested_rules(self) -> None:
        """@spec SPEC-010 S5: [context.paths] exists and the db folder's CLAUDE.md lists its manual rules."""
        toml = (self.root / ".agents" / "project.toml").read_text(encoding="utf-8")
        self.assertIn('"src/app/adapters/db/**" = ["RULE-WEB-030"', toml)
        nested = (self.root / "src" / "app" / "adapters" / "db" / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("**RULE-WEB-033**", nested)
        self.assertNotIn("**RULE-WEB-032**", nested, "R-16: a rule code-review-guard checks is not listed as manual")
        self.assertNotIn("先讀", nested)

    def test_commit_lists_the_folder_rules(self) -> None:
        """@spec SPEC-010 S6: a commit touching entrypoints lists that folder's manual rules, at most 8."""
        (self.root / "src" / "app" / "entrypoints" / "limits.py").write_text(MODULE, encoding="utf-8")
        res = run(self.root, "scripts/agentctl.py", "commit", "--agent", "claude-code", "-m", "feat(entrypoints): add limits")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("📏 改到的檔案適用這些人工規則", res.stdout)
        self.assertIn("RULE-WEB-004", res.stdout)
        self.assertNotIn("RULE-WEB-002", res.stdout, "tool-checked rules are not repeated (SPEC-011 R17)")
        self.assertNotIn("RULE-WEB-003", res.stdout, "R-25: checked by code-review-guard now")
        rules = [ln for ln in res.stdout.splitlines() if re.match(r"^   RULE-", ln)]
        self.assertLessEqual(len(rules), path_rules.MAX_LINES)

    def test_task_create_reminds_judgment_rules(self) -> None:
        """@spec SPEC-010 S7: `task create` prints the judgment-rule reminder."""
        res = run(self.root, "scripts/agentctl.py", "task", "create", "Try it", "--agent", "claude-code")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("RULE-CODE-007", res.stdout)


class FlowTest(unittest.TestCase):
    """C1–C3 in a fresh python project per test."""

    def setUp(self) -> None:
        """Scaffold it."""
        self.tmp = Path(tempfile.mkdtemp(prefix="spec010f-"))
        self.root = self.tmp / "proj"
        with mock.patch.dict(os.environ, TEST_ENV):
            scaffold_project(self.root, "proj", stack="python")
        toml = self.root / ".agents" / "project.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace(
            'test = "uv run python -m unittest discover -s tests -t . -b"',
            f'test = "{shlex.quote(sys.executable)} -m unittest discover -s tests -v"'), encoding="utf-8")
        run(self.root, "git", "commit", "-qam", "chore(test): offline test command\n\nAgent: test-harness")

    def tearDown(self) -> None:
        """Delete it."""
        shutil.rmtree(self.tmp, ignore_errors=True)

    def agentctl(self, *args: str) -> subprocess.CompletedProcess:
        """Run the project's agentctl.

        Args:
            *args: Sub-command and arguments.

        Returns:
            The completed process.
        """
        return run(self.root, "scripts/agentctl.py", *args)

    def test_check_fixes_generated_files(self) -> None:
        """@spec SPEC-010 S8: a missing document back-link is fixed by `check`; `check --no-fix` fails on it."""
        self.assertEqual(self.agentctl("spec", "new", "Demo", "--slug", "demo").returncode, 0)
        self.assertEqual(self.agentctl("issue", "new", "demo-bug", "--title", "Demo bug", "--cause", "SPEC-001 misses a case").returncode, 0)
        strict = self.agentctl("check", "--no-fix")
        self.assertNotEqual(strict.returncode, 0, strict.stdout)
        fixed = self.agentctl("check")
        self.assertIn("🔄 已自動更新產生的檔案", fixed.stdout)
        self.assertEqual(fixed.returncode, 0, fixed.stdout[-2000:])

    def write_spec(self, task_id: str) -> Path:
        """Create SPEC-001 with one scenario, linked to a task and a plan.

        Args:
            task_id: Task named in the spec header.

        Returns:
            The spec path.
        """
        self.assertEqual(self.agentctl("spec", "new", "Demo", "--slug", "demo").returncode, 0)
        spec = next((self.root / "docs" / "specs").glob("001-*.md"))
        text = spec.read_text(encoding="utf-8").replace("TASK-NNN", task_id)
        text = text.replace("- **S1（正常路徑）**：", "- **S1（正常路徑）**：it works")
        spec.write_text(text, encoding="utf-8")
        plans = self.root / "docs" / "plans"
        plans.mkdir(parents=True, exist_ok=True)
        (plans / "001-demo.md").write_text(f"# PLAN-001：Demo\n\n- **任務 / 規格**：{task_id} / SPEC-001\n- **狀態**：實作中\n\n## 實作步驟\n\n1. [ ] build it\n",
                                           encoding="utf-8")
        return spec

    def test_spec_done_refuses_untested_scenarios(self) -> None:
        """@spec SPEC-010 S9: `spec done` with an untested scenario changes nothing and exits 1."""
        spec = self.write_spec("TASK-001")
        res = self.agentctl("spec", "done", "SPEC-001")
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("S1", res.stderr)
        self.assertIn("Draft", spec.read_text(encoding="utf-8"))

    def test_spec_done_finishes_spec_plan_and_task(self) -> None:
        """@spec SPEC-010 S10: with every scenario tested, spec, plan and task are finished together."""
        created = self.agentctl("task", "create", "Demo", "--agent", "claude-code")
        task_id = re.search(r"TASK-\d{3}", created.stdout).group(0)
        spec = self.write_spec(task_id)
        (self.root / "tests" / "test_demo.py").write_text(
            '"""Demo tests."""\n\nimport unittest\n\n\nclass DemoTest(unittest.TestCase):\n    """Demo."""\n\n'
            '    def test_it(self) -> None:\n        """@spec SPEC-001 S1 S2: it works and refuses bad input."""\n        self.assertTrue(True)\n', encoding="utf-8")
        res = self.agentctl("spec", "done", "SPEC-001")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("Implemented", spec.read_text(encoding="utf-8"))
        self.assertIn("完成", (self.root / "docs" / "plans" / "001-demo.md").read_text(encoding="utf-8"))
        card = next((self.root / ".agents" / "tasks").glob(f"{task_id}-*.json")).read_text(encoding="utf-8")
        self.assertIn('"status": "done"', card)

    def test_issue_new_fills_sections(self) -> None:
        """@spec SPEC-010 S11: --symptom/--cause/--fix/--test land in their sections and the index."""
        res = self.agentctl("issue", "new", "slow-sync", "--title", "Sync is slow", "--symptom", "Sync takes 9 s",
                            "--cause", "N+1 queries in sync()", "--fix", "Batch the queries", "--test", "tests/test_sync.py::test_batched")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        issue = next((self.root / "docs" / "known-issues").glob("001-slow-sync.md")).read_text(encoding="utf-8")
        for text in ("Sync takes 9 s", "N+1 queries in sync()", "Batch the queries", "tests/test_sync.py::test_batched"):
            self.assertIn(text, issue)
        self.assertIn("ISSUE-001", (self.root / "docs" / "known-issues" / "KNOWN_ISSUES.md").read_text(encoding="utf-8"))

    def test_resolved_needs_an_existing_test(self) -> None:
        """@spec SPEC-010 S12: resolved is refused until the regression test exists."""
        self.agentctl("issue", "new", "slow-sync", "--title", "Sync is slow", "--test", "tests/test_sync.py::test_batched")
        refused = self.agentctl("issue", "status", "ISSUE-001", "resolved")
        self.assertEqual(refused.returncode, 1, refused.stdout + refused.stderr)
        (self.root / "tests" / "test_sync.py").write_text(
            '"""Sync tests."""\n\nimport unittest\n\n\nclass SyncTest(unittest.TestCase):\n    """Sync."""\n\n'
            '    def test_batched(self) -> None:\n        """One query."""\n        self.assertTrue(True)\n', encoding="utf-8")
        ok = self.agentctl("issue", "status", "ISSUE-001", "resolved")
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)


class RegressionTest(unittest.TestCase):
    """Root causes found while building SPEC-010."""

    def test_new_issue_is_not_read_as_resolved(self) -> None:
        """ISSUE-026: the template's hint text says 已根治; only the status line decides."""
        import docs_check

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "001-x.md"
            path.write_text("# ISSUE-001：x\n\n- **狀態**：🔴 未解決 (Open)\n\n## 4. 防回歸\n\nTODO（必填）：狀態標「已根治」前必須填好。\n",
                            encoding="utf-8")
            self.assertEqual(docs_check.record_findings(Path(tmp), {"ISSUE-001": [path]}), [])

    def test_fix_to_an_already_dirty_file_is_reported(self) -> None:
        """ISSUE-027: a generated fix to an untracked or modified file is listed as changed."""
        import auto_commit

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run(root, "git", "init", "-q")
            (root / "a.md").write_text("one\n", encoding="utf-8")
            with mock.patch.object(auto_commit, "ROOT", root):
                before = auto_commit._dirty_contents()
                (root / "a.md").write_text("two\n", encoding="utf-8")
                after = auto_commit._dirty_contents()
            self.assertNotEqual(before["a.md"], after["a.md"])


class ContextAndNetworkTest(unittest.TestCase):
    """B1, C4, C5, E1."""

    def test_mcp_is_counted_and_within_budget(self) -> None:
        """@spec SPEC-010 S13: the template's MCP size is measured and stays within mcp_max_chars."""
        import docs_tool

        report = docs_tool.context_report(TEMPLATE_ROOT)
        self.assertIsNotNone(report["mcp_chars"])
        self.assertLessEqual(report["mcp_chars"], int(report["limits"].get("mcp_max_chars", 8000)))
        self.assertTrue(report["within_limits"])

    def test_network_errors_are_classified(self) -> None:
        """@spec SPEC-010 S14: timeouts, DNS and TLS errors are network errors; other failures are not."""
        for text in ("requests.exceptions.ReadTimeout: Read timed out.", "net/http: TLS handshake timeout",
                     "Could not resolve host: github.com", "npm ERR! code ETIMEDOUT"):
            self.assertTrue(netcheck.is_network_error(text), text)
        for text in ("", "Found 2 known vulnerabilities", "HTTP 401: Bad credentials"):
            self.assertFalse(netcheck.is_network_error(text), text)
        import ci_status
        import release_tools

        self.assertIs(ci_status.netcheck, netcheck)
        self.assertIs(release_tools.netcheck, netcheck)

    def test_long_steps_report_progress(self) -> None:
        """@spec SPEC-010 S15: each stage is announced and a slow step prints "still running"."""
        import finish

        out = io.StringIO()
        with mock.patch.dict(os.environ, {"AGENTCTL_PROGRESS_SECONDS": "0.3"}), contextlib.redirect_stdout(out):
            finish.stage("完整測試")
            with finish.heartbeat("完整測試"):
                time.sleep(1.0)
        self.assertIn("▶ 完整測試", out.getvalue())
        self.assertIn("完整測試仍在執行", out.getvalue())

    def test_child_processes_are_offline(self) -> None:
        """@spec SPEC-010 S16: importing the test package sets UV_OFFLINE=1 for child processes."""
        import tests  # noqa: F401  (already imported by discovery; the guard ran)

        self.assertEqual(os.environ.get("UV_OFFLINE"), "1")


if __name__ == "__main__":
    unittest.main()
