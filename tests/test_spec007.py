#!/usr/bin/env python3
"""SPEC-007: rules enforced by tools, noun-verb CLI, fewer reruns and shorter output."""

from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import adr_links  # noqa: E402
import auto_commit  # noqa: E402
import docs_check  # noqa: E402

from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)
TEST_ENV = {"TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1"}
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.com"}


def run(cwd: Path, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    """Run a Python script in `cwd` and capture its output.

    Args:
        cwd: Working directory.
        *args: Script path and arguments.
        env: Extra environment variables.

    Returns:
        The completed process.
    """
    return subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, text=True,
                          env={**os.environ, **TEST_ENV, **GIT_ENV, **(env or {})})


class ProjectCase(unittest.TestCase):
    """A freshly scaffolded Python project per test class."""

    @classmethod
    def setUpClass(cls) -> None:
        """Scaffold the project."""
        cls.tmp = Path(tempfile.mkdtemp(prefix="spec007-"))
        cls.root = cls.tmp / "proj"
        with mock.patch.dict(os.environ, TEST_ENV):
            scaffold_project(cls.root, "proj", stack="python")

    @classmethod
    def tearDownClass(cls) -> None:
        """Delete it."""
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def agentctl(self, *args: str) -> subprocess.CompletedProcess:
        """Run `agentctl` in the project.

        Args:
            *args: Sub-command and arguments.

        Returns:
            The completed process.
        """
        return run(self.root, "scripts/agentctl.py", *args)


DECISIONS = """# 決策

| ADR | 標題 | 狀態 | 日期 | 相關程式 |
|---|---|---|---|---|
| [ADR-001](001-a.md) | 追蹤的專案 | Accepted | 2026-01-01 | `services/update_all.py`（`tracked_projects`）、`entrypoints/{web_routes,cli}.py` |
| [ADR-002](002-b.md) | 舊決策 | Superseded by ADR-003 | 2026-01-01 | `services/update_all.py` |
| [ADR-003](003-c.md) | 打包 | Accepted | 2026-01-01 | `packs/*_pack.py`、`.agents/bin/` |
"""


class Stage1Test(unittest.TestCase):
    """R1.1–R1.3, R1.5: rules surface at the moment they matter, generated files fix themselves."""

    def setUp(self) -> None:
        """A temporary docs tree."""
        self.root = Path(tempfile.mkdtemp(prefix="spec007-docs-"))
        (self.root / "docs" / "adr").mkdir(parents=True)
        (self.root / "docs" / "adr" / "DECISIONS.md").write_text(DECISIONS, encoding="utf-8")

    def tearDown(self) -> None:
        """Delete it."""
        shutil.rmtree(self.root, ignore_errors=True)

    def test_related_adrs_follow_the_changed_files(self) -> None:
        """S1: Accepted ADRs whose code is touched are listed; Superseded ones and unrelated files are not.

        @spec SPEC-007 S1
        """
        ids = lambda files: [a for a, _ in adr_links.related_adrs(self.root, files)]  # noqa: E731
        self.assertEqual(ids(["src/app/services/update_all.py"]), ["ADR-001"])
        self.assertEqual(ids(["src/app/entrypoints/cli.py"]), ["ADR-001"])
        self.assertEqual(ids(["src/app/packs/web_pack.py", ".agents/bin/finish.py"]), ["ADR-003"])
        self.assertEqual(ids(["README.md"]), [])
        lines = adr_links.hint_lines(self.root, ["src/x/services/update_all.py"])
        self.assertIn("RULE-CORE-003", lines[0])
        self.assertEqual(lines[1:], ["   ADR-001 追蹤的專案"])
        self.assertEqual(adr_links.hint_lines(self.root, ["README.md"]), [])

    def test_strict_review_fails_on_warnings(self) -> None:
        """S2: `review_guard --strict` turns an IMPORTANT warning into a failure; without it the gate passes.

        @spec SPEC-007 S2
        """
        guard = TEMPLATE_ROOT / ".agents" / "skills" / "code-review-guard" / "scripts" / "review_guard.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            body = "\n".join(f"    x{i} = {i}" for i in range(30))
            (root / "src" / "long.py").write_text(
                '"""Module."""\nimport logging\n\nlogger = logging.getLogger(__name__)\n\n\n'
                f'def long() -> int:\n    """Long function.\n\n    Returns:\n        A number.\n    """\n{body}\n    return 1\n',
                encoding="utf-8")
            plain = run(root, str(guard), str(root))
            strict = run(root, str(guard), str(root), "--strict")
        self.assertIn("IMPORTANT", plain.stdout)
        self.assertEqual(plain.returncode, 0, plain.stdout)
        self.assertNotEqual(strict.returncode, 0, strict.stdout)

    def test_update_suggests_strict_mode_once(self) -> None:
        """R1.2: an existing project without `warnings_fail` gets one hint; once set (true or false) it gets none."""
        import update_framework

        toml = self.root / ".agents" / "project.toml"
        toml.parent.mkdir(parents=True)
        toml.write_text("[quality]\nmax_params = 4\n", encoding="utf-8")
        self.assertIn("warnings_fail = true", update_framework.strict_check_hint(self.root))
        for value in ("true", "false"):
            toml.write_text(f"[quality]\nwarnings_fail = {value}\n", encoding="utf-8")
            self.assertEqual(update_framework.strict_check_hint(self.root), "")

    def test_fix_commits_are_reminded_to_record_an_issue(self) -> None:
        """S3: a fix without an ISSUE id gets one reminder line; other types or a named ISSUE get none.

        @spec SPEC-007 S3
        """
        # the reminder became a check (SPEC-012): a fix without an ISSUE is now stopped
        import record_gate

        self.assertTrue(record_gate.commit_problems("fix(x): y", "fix", [], {}))
        self.assertEqual(record_gate.commit_problems("fix(x): y\nRefs: ISSUE-012", "fix", [], {}), [])
        self.assertEqual(record_gate.commit_problems("feat(x): y", "feat", [], {}), [])

    def test_missing_backlinks_are_added_once(self) -> None:
        """S5: a record mentioned without a link back gets one line under 相關文件; a second run adds nothing.

        @spec SPEC-007 S5
        """
        specs = self.root / "docs" / "specs"
        specs.mkdir(parents=True)
        (specs / "001-a.md").write_text("# SPEC-001：A\n\n依 SPEC-002 的做法。\n", encoding="utf-8")
        (specs / "002-b.md").write_text("# SPEC-002：B\n\n內容。\n", encoding="utf-8")
        self.assertEqual(docs_check.fix_backlinks(self.root), ["docs/specs/002-b.md"])
        text = (specs / "002-b.md").read_text(encoding="utf-8")
        self.assertIn("## 相關文件\n\n- [SPEC-001](001-a.md)\n", text)
        self.assertEqual(docs_check.fix_backlinks(self.root), [])
        self.assertEqual((specs / "002-b.md").read_text(encoding="utf-8"), text)

    def test_agent_mode_hides_the_banner(self) -> None:
        """S14: CLAUDECODE=1 or AGENT_MODE=1 turns on the short output; unset or 0 keeps the banner.

        @spec SPEC-007 S14
        """
        for env, expected in (({"CLAUDECODE": "1"}, True), ({"AGENT_MODE": "1"}, True), ({"AGENT_MODE": "0"}, False), ({}, False)):
            clean = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "AGENT_MODE")}
            with mock.patch.dict(os.environ, {**clean, **env}, clear=True):
                self.assertEqual(auto_commit.agent_mode(), expected, env)


class PreflightTest(ProjectCase):
    """R1.4: preflight lists every quick problem in seconds, without tests or a tag."""

    def test_preflight_lists_problems_without_tests_or_tag(self) -> None:
        """S4: README is still the template's: preflight reports it, runs no test and creates no tag.

        @spec SPEC-007 S4
        """
        res = self.agentctl("release", "preflight")
        out = res.stdout + res.stderr
        self.assertEqual(res.returncode, 1, out)
        self.assertIn("README / ARCHITECTURE", out)
        self.assertIn("未執行測試", out)
        self.assertNotIn("測試通過", out)
        tags = subprocess.run(["git", "tag"], cwd=self.root, capture_output=True, text=True).stdout
        self.assertEqual(tags.strip(), "")


class StateCommandTest(ProjectCase):
    """R2.1–R2.5, R2.7, R2.8: state is written by commands, never by hand."""

    def test_task_note_appends_a_dated_line(self) -> None:
        """S6: `task note` appends a dated line to the card's done_items.

        @spec SPEC-007 S6
        """
        self.assertEqual(self.agentctl("task", "create", "Note probe", "--scope", "feature").returncode, 0)
        res = self.agentctl("task", "note", "TASK-001", "S7 ok")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        card = json.loads(next((self.root / ".agents" / "tasks").glob("TASK-001-*.json")).read_text(encoding="utf-8"))
        self.assertRegex(card["done_items"][-1], r"^\d{4}-\d{2}-\d{2} S7 ok$")
        self.assertNotEqual(self.agentctl("task", "note", "TASK-999", "x").returncode, 0)

    def test_issue_and_adr_status_change_file_and_index(self) -> None:
        """S7: status changes both the record and its index row; a missing id fails.

        @spec SPEC-007 S7
        """
        made = self.agentctl("issue", "new", "probe-bug", "--title", "Probe bug", "--summary", "s")
        self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
        # mitigated: resolved also needs a regression test that exists (SPEC-010 R12, covered there)
        self.assertEqual(self.agentctl("issue", "status", "ISSUE-001", "mitigated").returncode, 0)
        record = next((self.root / "docs" / "known-issues").glob("001-*.md")).read_text(encoding="utf-8")
        index = (self.root / "docs" / "known-issues" / "KNOWN_ISSUES.md").read_text(encoding="utf-8")
        self.assertIn("- **狀態**：🟡 已規避 (Mitigated)", record)
        self.assertRegex(index, r"\[ISSUE-001\][^\n]*🟡 已規避 \(Mitigated\)")
        draft = self.agentctl("adr", "new", "probe-choice", "--title", "Probe choice", "--status", "Proposed")
        self.assertEqual(draft.returncode, 0, draft.stdout + draft.stderr)
        self.assertRegex((self.root / "docs" / "adr" / "DECISIONS.md").read_text(encoding="utf-8"), r"\[ADR-001\][^\n]*\| Proposed \|")
        self.assertIn("Probe bug", self.agentctl("issue", "list").stdout)
        self.assertNotEqual(self.agentctl("issue", "status", "ISSUE-777", "resolved").returncode, 0)
        self.assertNotEqual(self.agentctl("adr", "status", "ADR-001", "Maybe").returncode, 0)

    def test_spec_new_and_status(self) -> None:
        """S8: `spec new` creates the next spec and index row; `spec status` updates both.

        @spec SPEC-007 S8
        """
        res = self.agentctl("spec", "new", "Login API", "--slug", "login-api")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        spec = self.root / "docs" / "specs" / "001-login-api.md"
        self.assertIn("# SPEC-001：Login API", spec.read_text(encoding="utf-8"))
        self.assertEqual(self.agentctl("spec", "status", "SPEC-001", "Implemented").returncode, 0)
        self.assertIn("- **狀態**：Implemented", spec.read_text(encoding="utf-8"))
        self.assertIn("| [`001-login-api.md`](001-login-api.md) | Implemented | Login API |",
                      (self.root / "docs" / "specs" / "SPECS.md").read_text(encoding="utf-8"))
        self.assertNotEqual(self.agentctl("spec", "new", "X", "--slug", "Bad Slug").returncode, 0)

    def test_roadmap_add_and_set(self) -> None:
        """S9: `roadmap add` adds a row; `roadmap set` changes only that row's status and note.

        @spec SPEC-007 S9
        """
        roadmap = self.root / "docs" / "ROADMAP.md"
        self.assertEqual(self.agentctl("roadmap", "add", "改進", "Probe item").returncode, 0)
        row = next(ln for ln in roadmap.read_text(encoding="utf-8").splitlines() if "Probe item" in ln)
        ident = row.split("|")[1].strip()
        before = [ln for ln in roadmap.read_text(encoding="utf-8").splitlines() if ln.startswith("| R-") and ident not in ln]
        self.assertEqual(self.agentctl("roadmap", "set", ident, "完成", "--note", "done").returncode, 0)
        text = roadmap.read_text(encoding="utf-8")
        cells = [c.strip() for c in next(ln for ln in text.splitlines() if "Probe item" in ln).split("|")]
        self.assertEqual((cells[4], cells[6]), ("完成", "done"))
        self.assertEqual([ln for ln in text.splitlines() if ln.startswith("| R-") and ident not in ln], before)

    def test_plan_done_ticks_steps(self) -> None:
        """S10: `plan done` ticks the named steps; `--all` ticks the rest and marks the plan 完成.

        @spec SPEC-007 S10
        """
        plan = self.root / "docs" / "plans" / "007-probe.md"
        plan.write_text("# PLAN-007\n\n- **狀態**：實作中 <!-- 草稿 | 完成 -->\n\n## 實作步驟\n\n1. [ ] a\n2. [ ] b\n3. [ ] c\n",
                        encoding="utf-8")
        self.assertEqual(self.agentctl("plan", "done", "PLAN-007", "2").returncode, 0)
        self.assertIn("1. [ ] a\n2. [x] b", plan.read_text(encoding="utf-8"))
        self.assertEqual(self.agentctl("plan", "done", "PLAN-007", "--all").returncode, 0)
        text = plan.read_text(encoding="utf-8")
        self.assertNotIn("[ ]", text)
        self.assertIn("- **狀態**：完成 <!-- 草稿 | 完成 -->", text)
        self.assertTrue((self.root / "docs" / "plans" / "_PLAN_TEMPLATE.md").read_text(encoding="utf-8").rstrip().endswith("1. [ ]"))

    def test_ship_without_yes_only_previews(self) -> None:
        """S11: `release ship` without --yes lists the three steps and changes nothing.

        @spec SPEC-007 S11
        """
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root, capture_output=True, text=True).stdout
        res = self.agentctl("release", "ship")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        for step in ("release prepare", "release push --yes", "release publish"):
            self.assertIn(step, res.stdout)
        self.assertEqual(subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root, capture_output=True, text=True).stdout, head)

    def test_help_lists_the_new_commands(self) -> None:
        """S12: `agentctl --help` names the new nouns; `help ISSUE` points to `issue new`.

        @spec SPEC-007 S12
        """
        overview = self.agentctl("--help").stdout
        for noun in ("adr ", "issue ", "spec ", "roadmap ", "preflight"):
            self.assertIn(noun, overview)
        self.assertIn("issue new", self.agentctl("help", "ISSUE").stdout)
        self.assertIn("release preflight", self.agentctl("help", "發版前").stdout)


class Stage3Test(unittest.TestCase):
    """R3.1, R3.3–R3.6, R4: no reruns, more callable tools, ADR drafts."""

    def test_finish_reuses_a_cached_pass_of_the_same_tree(self) -> None:
        """S13: a clean tree with a cached pass skips the run; a miss or --no-cache runs and stores the pass.

        @spec SPEC-007 S13
        """
        import check_runner
        import finish

        def never(*_args: object, **_kwargs: object) -> None:
            """Fail when the slow tests would run."""
            raise AssertionError("tests ran although a cached pass existed")

        with mock.patch.object(finish, "git", return_value=""), mock.patch.object(check_runner, "cache_key", return_value="k"), \
                mock.patch.object(check_runner, "cache_hit", return_value=True), \
                mock.patch.object(finish.release_tools, "run_in_clean_checkout", side_effect=never):
            ok, text = finish.test_result("python -m unittest", clean=True)
        self.assertTrue(ok)
        self.assertIn("沿用", text)
        stored: list[str] = []
        with mock.patch.object(finish, "git", return_value=""), mock.patch.object(check_runner, "cache_key", return_value="k"), \
                mock.patch.object(check_runner, "cache_hit", return_value=True), \
                mock.patch.object(check_runner, "store_pass", side_effect=lambda _root, key: stored.append(key)), \
                mock.patch.object(finish.release_tools, "run_in_clean_checkout", return_value=(0, "")):
            ok, text = finish.test_result("python -m unittest", clean=True, use_cache=False)
        self.assertTrue(ok)
        self.assertNotIn("沿用", text)
        self.assertEqual(stored, ["k"])

    def test_probe_lists_a_throwaway_project(self) -> None:
        """S15: `agentctl probe --with api` lists the generated files and deletes the project.

        @spec SPEC-007 S15
        """
        res = run(TEMPLATE_ROOT, "scripts/agentctl.py", "probe", "--with", "api")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("src/probe/entrypoints/http/app.py", res.stdout)
        self.assertNotIn(".agents/bin/", res.stdout)
        self.assertIn("已刪除", res.stdout)

    def test_new_projects_get_read_only_runs_tools(self) -> None:
        """S16: the generated MCP server has list_runs / get_run and its test calls them.

        @spec SPEC-007 S16
        """
        from project_template.packs import api_pack
        from project_template.services import template_service

        server = api_pack.build_mcp_module("pkg", {"project": "p", "dist": "p"}, with_db=False)
        self.assertIn("def list_runs(limit: int = 20)", server)
        self.assertIn("def get_run(run_id: str)", server)
        self.assertIn("from pkg.adapters.storage import run_status", server)
        self.assertIn("def test_runs_tools", api_pack.build_mcp_test("pkg", with_db=False))
        self.assertEqual(template_service.PROJECT_COMMANDS["preflight"], ["release", "preflight"])
        self.assertEqual(template_service.PROJECT_COMMANDS["spec-trace"], ["spec", "trace"])

    def test_hub_csp_probe_script(self) -> None:
        """S17: the browser probe returns violations, errors and tabs, and `help` points to it.

        @spec SPEC-007 S17
        """
        probe = (TEMPLATE_ROOT / "tests" / "e2e" / "hub_csp_probe.js").read_text(encoding="utf-8")
        for key in ("violations", "errors", "tabs", "securitypolicyviolation"):
            self.assertIn(key, probe)
        self.assertNotIn("data-pick", probe)  # never opens the OS folder picker
        self.assertIn("hub_csp_probe.js", run(TEMPLATE_ROOT, "scripts/agentctl.py", "help", "CSP").stdout)

    def test_architecture_drafts_are_proposed(self) -> None:
        """S18: ADR-010 and ADR-011 exist and are listed in DECISIONS.md (the user has since accepted both).

        @spec SPEC-007 S18
        """
        index = (TEMPLATE_ROOT / "docs" / "adr" / "DECISIONS.md").read_text(encoding="utf-8")
        for adr in ("ADR-010", "ADR-011"):
            self.assertRegex(index, rf"\[{adr}\][^\n]*\| (Proposed|Accepted) \|")

if __name__ == "__main__":
    unittest.main()
