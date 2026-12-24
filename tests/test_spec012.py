#!/usr/bin/env python3
"""SPEC-012: a fix needs an ISSUE and a decision needs an ADR at commit time, with a written reason to skip."""

from __future__ import annotations

import logging
import os
import shlex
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
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "skills" / "session-closeout" / "scripts"))

import record_gate  # noqa: E402

from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)
TEST_ENV = {"TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1"}
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.com"}
for _var in ("AI_AGENT_NAME", "CLAUDECODE", "GEMINI_CLI", "AGENT_MODE", "AGENTCTL_PROJECT_ROOT", "AGENTCTL_FRAMEWORK_DIR"):
    os.environ.pop(_var, None)
MODULE = ('"""Helpers."""\n\nimport logging\n\nlogger = logging.getLogger(__name__)\n\n\n'
          'def ttl(seconds: int) -> int:\n    """Clamp a TTL.\n\n    Args:\n        seconds: Requested TTL.\n\n'
          '    Returns:\n        TTL between 1 and {top}.\n    """\n    return max(1, min(seconds, {top}))\n')


def run(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    """Run a command in `cwd` (a leading `.py` runs with this interpreter).

    Args:
        cwd: Working directory.
        *args: Command and arguments.

    Returns:
        The completed process.
    """
    cmd = [sys.executable, *args] if args[0].endswith(".py") else list(args)
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env={**os.environ, **TEST_ENV, **GIT_ENV})


class CommitGateTest(unittest.TestCase):
    """R1–R4 through `agentctl commit` in a fresh project."""

    def setUp(self) -> None:
        """Scaffold a project with one committed module and its test."""
        self.tmp = Path(tempfile.mkdtemp(prefix="spec012-"))
        self.root = self.tmp / "proj"
        with mock.patch.dict(os.environ, TEST_ENV):
            scaffold_project(self.root, "proj", stack="python")
        toml = self.root / ".agents" / "project.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace(
            'test = "uv run python -m unittest discover -s tests -t . -b"',
            f'test = "{shlex.quote(sys.executable)} -m unittest discover -s tests -v"'), encoding="utf-8")
        self.module = self.root / "src" / "proj" / "services" / "cache.py"
        self.module.write_text(MODULE.format(top=3600), encoding="utf-8")
        run(self.root, "git", "add", "-A")
        run(self.root, "git", "commit", "-qm", "chore(test): base\n\nAgent: test-harness", "--no-verify")

    def tearDown(self) -> None:
        """Delete it."""
        shutil.rmtree(self.tmp, ignore_errors=True)

    def commit(self, *args: str) -> subprocess.CompletedProcess:
        """Run agentctl commit.

        Args:
            *args: Extra arguments.

        Returns:
            The completed process.
        """
        return run(self.root, "scripts/agentctl.py", "commit", "--agent", "claude-code", *args)

    def test_fix_without_issue_is_stopped(self) -> None:
        """@spec SPEC-012 S1: a fix without an ISSUE is stopped with both ways out; nothing is committed."""
        self.module.write_text(MODULE.format(top=7200), encoding="utf-8")
        head = run(self.root, "git", "rev-parse", "HEAD").stdout
        res = self.commit("-m", "fix(services): raise the TTL limit")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("修正沒有 ISSUE", res.stderr)
        self.assertIn("--no-issue", res.stderr)
        self.assertEqual(run(self.root, "git", "rev-parse", "HEAD").stdout, head)

    def test_issue_reference_or_record_passes(self) -> None:
        """@spec SPEC-012 S2: naming an ISSUE, or committing a new ISSUE file with the fix, passes."""
        self.module.write_text(MODULE.format(top=7200), encoding="utf-8")
        self.assertEqual(self.commit("-m", "fix(services): raise the TTL limit (ISSUE-001)").returncode, 0)
        self.module.write_text(MODULE.format(top=9000), encoding="utf-8")
        made = run(self.root, "scripts/agentctl.py", "issue", "new", "ttl-limit", "--title", "TTL limit too low")
        self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
        res = self.commit("-m", "fix(services): raise the TTL limit again")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_written_reason_passes(self) -> None:
        """@spec SPEC-012 S3: --no-issue lets it through and keeps the reason in a No-Issue trailer."""
        self.module.write_text(MODULE.format(top=3601), encoding="utf-8")
        res = self.commit("-m", "fix(services): correct a typo in the limit", "--no-issue", "錯字")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("No-Issue: 錯字", run(self.root, "git", "log", "-1", "--format=%B").stdout)

    def test_fix_hidden_in_feat_is_stopped(self) -> None:
        """@spec SPEC-012 S4: feat changing code and an existing test is a fix; feat with only new files is not."""
        test_file = self.root / "tests" / "test_cache.py"
        test_file.write_text('"""Cache tests."""\n\nimport unittest\n\n\nclass CacheTest(unittest.TestCase):\n    """Cache."""\n\n'
                             '    def test_ok(self) -> None:\n        """Placeholder."""\n        self.assertTrue(True)\n', encoding="utf-8")
        run(self.root, "git", "add", "-A")
        run(self.root, "git", "commit", "-qm", "test: base\n\nAgent: test-harness", "--no-verify")
        self.module.write_text(MODULE.format(top=7200), encoding="utf-8")
        test_file.write_text(test_file.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        blocked = self.commit("-m", "feat(services): longer TTL")
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("同時改了程式與既有的測試", blocked.stderr)
        run(self.root, "git", "checkout", "--", ".")
        (self.root / "src" / "proj" / "services" / "queue.py").write_text(MODULE.format(top=10), encoding="utf-8")
        self.assertEqual(self.commit("-m", "feat(services): add queue").returncode, 0)

    def test_dependency_change_needs_adr(self) -> None:
        """@spec SPEC-012 S5: adding a dependency needs an ADR or --no-adr."""
        pyproject = self.root / "pyproject.toml"
        text = pyproject.read_text(encoding="utf-8")
        pyproject.write_text(text.replace("dependencies = [", 'dependencies = [\n    "httpx>=0.27",', 1), encoding="utf-8")
        self.assertNotEqual(pyproject.read_text(encoding="utf-8"), text, "the fixture changed pyproject.toml")
        blocked = self.commit("-m", "chore(deps): add httpx")
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("決策沒有 ADR", blocked.stderr)
        res = self.commit("-m", "chore(deps): add httpx", "--no-adr", "HTTP client for the demo")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_unclosed_warning_goes_once_files_are_committed(self) -> None:
        """ISSUE-030: status warns about an unclosed session only while its files are still uncommitted."""
        self.module.write_text(MODULE.format(top=7200), encoding="utf-8")
        run(self.root, "scripts/agentctl.py", "conversations", "autosave", "--event", "SessionEnd")
        self.assertIn("上一次對話沒有收尾", run(self.root, "scripts/agentctl.py", "status", "--brief").stdout)
        self.assertEqual(self.commit("-m", "fix(services): longer TTL", "--no-issue", "test fixture").returncode, 0)
        self.assertNotIn("上一次對話沒有收尾", run(self.root, "scripts/agentctl.py", "status", "--brief").stdout)

    def test_autosave_does_not_wait_on_open_stdin(self) -> None:
        """ISSUE-036: autosave run with an open but silent stdin (scripts, tests, other agents) finishes at once."""
        proc = subprocess.Popen([sys.executable, "scripts/agentctl.py", "conversations", "autosave", "--event", "manual"],
                                cwd=self.root, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                env={**os.environ, **TEST_ENV, **GIT_ENV})
        try:
            self.assertEqual(proc.wait(timeout=20), 0)
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.communicate()  # closes stdin and collects the output

    def test_release_check_lists_unrecorded_commits(self) -> None:
        """@spec SPEC-012 S6: a fix committed around the gate is listed until a record names its SHA."""
        run(self.root, "git", "tag", "v0.1.1")
        self.module.write_text(MODULE.format(top=7200), encoding="utf-8")
        run(self.root, "git", "commit", "-qam", "fix(services): sneaky\n\nAgent: test-harness", "--no-verify")
        sha = run(self.root, "git", "rev-parse", "--short=7", "HEAD").stdout.strip()
        found = record_gate.unrecorded_since_tag(self.root)
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0].startswith(sha))
        issue = self.root / "docs" / "known-issues" / "009-sneaky.md"
        issue.write_text(f"# ISSUE-009：sneaky\n\n修正 commit：{sha}\n", encoding="utf-8")
        self.assertEqual(record_gate.unrecorded_since_tag(self.root), [])

    def test_spec_done_lists_fixes_without_an_issue(self) -> None:
        """R-15: a fix committed around the gate during the work is listed by spec done, which asks for an ISSUE."""
        sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))
        import state_flow

        run(self.root, "git", "tag", "v0.1.1")
        self.module.write_text(MODULE.format(top=7200), encoding="utf-8")
        run(self.root, "git", "commit", "-qam", "fix(services): sneaky\n\nAgent: test-harness", "--no-verify")
        lines = state_flow.unrecorded_lines(self.root)
        self.assertTrue(any("sneaky" in ln for ln in lines), lines)
        self.assertTrue(any("issue new" in ln for ln in lines), lines)

    def test_framework_scripts_are_not_project_tests(self) -> None:
        """ISSUE-044: a framework update touching `.agents/bin/test_cmd.py` is not a fix that changed a test."""
        changes = [("M", ".agents/bin/test_cmd.py"), ("M", ".agents/bin/auto_commit.py")]
        self.assertFalse(record_gate.is_test(".agents/bin/test_cmd.py"))
        self.assertEqual(record_gate.fix_reason("chore", "chore(framework): update to v9.9.9", changes), "")
        self.assertTrue(record_gate.is_test("tests/test_cache.py"))
        self.assertTrue(record_gate.is_test("src/app/test_parser.py"))

    def test_one_fix_commit_for_several_issues_is_told_to_split(self) -> None:
        """R-15: a fix naming two ISSUEs gets a hint to split it; one ISSUE gets none."""
        self.assertIn("拆", record_gate.split_hint("fix", "fix(a): two bugs (ISSUE-001, ISSUE-002)"))
        self.assertEqual(record_gate.split_hint("fix", "fix(a): one bug (ISSUE-001)\n\nRefs: ISSUE-001"), "")
        self.assertEqual(record_gate.split_hint("docs", "docs: ISSUE-001 and ISSUE-002"), "")
        self.module.write_text(MODULE.format(top=7200), encoding="utf-8")
        res = self.commit("-m", "fix(services): two bugs (ISSUE-001, ISSUE-002)")
        self.assertIn("拆", res.stdout + res.stderr)


class LeftOutFilesTest(CommitGateTest):
    """ISSUE-057: a commit limited by --task / --paths lists the changed files it leaves out."""

    def test_left_out_files_are_listed(self) -> None:
        """Changed files outside --paths are named, so an incomplete commit is noticed at once."""
        self.module.write_text(MODULE.format(top=7200), encoding="utf-8")
        extra = self.root / "src" / "proj" / "services" / "extra.py"
        extra.write_text(MODULE.format(top=60), encoding="utf-8")
        res = self.commit("-m", "feat(services): raise the TTL limit", "--no-adr", "test", "--paths",
                          "src/proj/services/cache.py")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("src/proj/services/extra.py", res.stdout + res.stderr)
        self.assertIn("ISSUE-057", res.stdout + res.stderr)
        self.assertIn("extra.py", run(self.root, "git", "status", "--porcelain").stdout)

    def test_nothing_listed_when_all_changes_fit(self) -> None:
        """No warning when every changed file is inside the paths."""
        self.module.write_text(MODULE.format(top=7200), encoding="utf-8")
        res = self.commit("-m", "feat(services): raise the TTL limit", "--no-adr", "test", "--paths", "src")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertNotIn("ISSUE-057", res.stdout + res.stderr)


class BackfillTest(unittest.TestCase):
    """R7 and the regression test SPEC-011 never had."""

    def test_backfilled_issues_name_their_commits(self) -> None:
        """@spec SPEC-012 S7: every unrecorded fix found on 2026-12-22 has an ISSUE that names its commit."""
        text = "\n".join(p.read_text(encoding="utf-8") for p in (TEMPLATE_ROOT / "docs" / "known-issues").glob("[0-9]*.md"))
        for sha in ("a696d0c", "d8ebe11", "1b9419a", "8a0f0b8"):
            self.assertIn(sha, text, sha)

    def test_closeout_finds_the_shared_framework(self) -> None:
        """ISSUE-033: closeout uses the shared framework's scripts in external mode instead of silently skipping the commit."""
        import closeout_runner

        with tempfile.TemporaryDirectory() as tmp:
            root, shared = Path(tmp) / "proj", Path(tmp) / "fw"
            (root / ".agents").mkdir(parents=True)
            (shared / "lib").mkdir(parents=True)
            (shared / "bin").mkdir()
            with mock.patch.dict(os.environ, {"AGENTCTL_FRAMEWORK_DIR": str(shared)}):
                self.assertEqual(closeout_runner.framework_bin(root), shared / "bin")


class CloseoutSessionTest(unittest.TestCase):
    """R-21: closeout counts records committed and pushed earlier in this session, and hints agentctl commands."""

    def setUp(self) -> None:
        """A repository whose ISSUE is committed and already pushed to a bare remote."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.root = base / "proj"
        run(base, "git", "init", "-q", "--bare", "remote.git")
        run(base, "git", "init", "-q", "-b", "main", "proj")
        (self.root / "docs" / "known-issues").mkdir(parents=True)
        (self.root / "docs" / "known-issues" / "001-x.md").write_text("# ISSUE-001\n", encoding="utf-8")
        run(self.root, "git", "add", "-A")
        run(self.root, "git", "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "docs: issue")
        run(self.root, "git", "remote", "add", "origin", str(base / "remote.git"))
        run(self.root, "git", "push", "-q", "-u", "origin", "main")

    def test_pushed_records_of_this_session_count(self) -> None:
        """Only unpushed commits were read before; commits since the session started now count too."""
        import closeout_runner

        self.assertNotIn("docs/known-issues/001-x.md", closeout_runner.session_changed_files(self.root, None))
        changed = closeout_runner.session_changed_files(self.root, None, since="2000-01-01T00:00:00")
        self.assertIn("docs/known-issues/001-x.md", changed)
        notes = {"issues": "a root cause", "decisions": "決定改分層"}
        with mock.patch("builtins.print") as shown:
            warnings = closeout_runner.report_markdown(self.root, None, notes, since="2000-01-01T00:00:00")
        self.assertFalse(any("known-issues" in w for w in warnings), warnings)
        text = "\n".join(str(c.args[0]) for c in shown.call_args_list if c.args)
        self.assertIn("agentctl.py adr new", text)
        self.assertNotIn("tracker_cli", text)

    def test_session_start_comes_from_the_transcript(self) -> None:
        """The first timestamp of a Claude-format transcript is the session start."""
        sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))
        import conversations

        path = Path(self.tmp.name) / "s.jsonl"
        path.write_text('{"type": "summary"}\n{"type": "user", "timestamp": "2026-12-22T09:00:00.000Z"}\n', encoding="utf-8")
        self.assertEqual(conversations.started_at(path), "2026-12-22T09:00:00Z")
        self.assertEqual(conversations.started_at(None), "")


if __name__ == "__main__":
    unittest.main()
