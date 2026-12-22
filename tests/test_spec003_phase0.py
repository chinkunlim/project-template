#!/usr/bin/env python3
"""Acceptance tests for SPEC-003 phase 0 (framework fixes ported from gemini-notebook-study-studio).

Each test names the SPEC-003 requirement (R1.x) or scenario (Sx) it covers.
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "skills" / "code-review-guard" / "scripts"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import project_config  # noqa: E402
import review_guard  # noqa: E402
import scan_compliance  # noqa: E402

from project_template.packs.stack_config import UV_TEST  # noqa: E402
from project_template.services import feedback  # noqa: E402
from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)

TEST_ENV = {
    "GIT_AUTHOR_NAME": "Template Test", "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Template Test", "GIT_COMMITTER_EMAIL": "test@example.com",
    "GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "maintenance.auto", "GIT_CONFIG_VALUE_0": "false",
    "GIT_CONFIG_KEY_1": "gc.auto", "GIT_CONFIG_VALUE_1": "0",
    "TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1",
}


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


class ScaffoldedProject(unittest.TestCase):
    """Base class: one scaffolded python project with a git repository per test."""

    def setUp(self) -> None:
        """Scaffold a python project in a temporary folder."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "demo"
        old_env = {k: os.environ.get(k) for k in TEST_ENV}
        os.environ.update(TEST_ENV)
        try:
            scaffold_project(self.root, "demo", stack="python")
        finally:
            for key, value in old_env.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

    def tearDown(self) -> None:
        """Remove the temporary project."""
        self.tmp.cleanup()

    def task(self, task_id: str) -> dict:
        """Load one task card.

        Args:
            task_id: Task ID such as `TASK-001`.

        Returns:
            The task card as a dict.
        """
        path = next((self.root / ".agents" / "tasks").glob(f"{task_id}-*.json"))
        return json.loads(path.read_text(encoding="utf-8"))

    def finish_call(self, expr: str) -> str:
        """Evaluate an expression with the project's own `finish` module imported.

        Args:
            expr: Python expression using `finish`.

        Returns:
            The printed result (last stdout line).
        """
        code = f"import sys; sys.path[:0] = ['.agents/bin', '.agents/lib']; import finish; print({expr})"
        res = run(self.root, sys.executable, "-c", code)
        self.assertEqual(res.returncode, 0, res.stderr)
        return res.stdout.strip().splitlines()[-1]


class TaskParkingTest(ScaffoldedProject):
    """R1.1 / S4: `deferred` and `waiting_user` task states."""

    def test_defer_does_not_block_finish(self) -> None:
        """S4: a deferred card is listed as paused and never blocks a release.

        @spec SPEC-003 S4
        """
        run(self.root, ".agents/bin/agent_task.py", "create", "Paused work", "--agent", "claude-code")
        res = run(self.root, ".agents/bin/agent_task.py", "defer", "TASK-001", "--reason", "user paused")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.task("TASK-001")["status"], "deferred")
        self.assertEqual(self.finish_call("finish.open_tasks(None)"), "[]")
        self.assertIn("TASK-001 (deferred)", self.finish_call("finish.parked_tasks()"))

    def test_waiting_user_blocks_minor_but_not_patch(self) -> None:
        """R1.1: waiting_user blocks a minor release and a completion check, not a patch release."""
        run(self.root, ".agents/bin/agent_task.py", "create", "Needs phone test", "--agent", "claude-code")
        res = run(self.root, ".agents/bin/agent_task.py", "wait-user", "TASK-001", "--reason", "test on iPhone")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.finish_call("finish.open_tasks('patch')"), "[]")
        self.assertIn("TASK-001", self.finish_call("finish.open_tasks('minor')"))

    def test_park_requires_reason(self) -> None:
        """R1.1: parking a task without a reason is refused."""
        run(self.root, ".agents/bin/agent_task.py", "create", "Work", "--agent", "claude-code")
        res = run(self.root, ".agents/bin/agent_task.py", "defer", "TASK-001", "--reason", " ")
        self.assertNotEqual(res.returncode, 0)
        self.assertEqual(self.task("TASK-001")["status"], "in_progress")


class ReleaseLockTest(ScaffoldedProject):
    """R1.2 / S5: `finish --tag` refreshes uv.lock."""

    def test_release_runs_uv_lock_when_lock_exists(self) -> None:
        """S5: with a uv.lock present, the release step runs `uv lock` and commits the lock file.

        @spec SPEC-003 S5
        """
        fake_bin = Path(self.tmp.name) / "bin"
        fake_bin.mkdir()
        marker = Path(self.tmp.name) / "uv-called.txt"
        uv = fake_bin / "uv"
        uv.write_text(f"#!/bin/sh\necho \"$@\" >> '{marker}'\n", encoding="utf-8")
        uv.chmod(0o755)
        (self.root / "uv.lock").write_text("version = 1\n", encoding="utf-8")
        run(self.root, "git", "add", "uv.lock")
        run(self.root, "git", "commit", "-qm", "chore: add lock\n\nAgent: test-harness")
        (self.root / "src" / "demo" / "services" / "extra.py").write_text(
            '"""Extra."""\n\nimport logging\n\nlogger = logging.getLogger(__name__)\n\n\n'
            'def one() -> int:\n    """Return one.\n\n    Returns:\n        One.\n    """\n    return 1\n', encoding="utf-8")
        env = {"PATH": f"{fake_bin}{os.pathsep}{os.environ['PATH']}", "AI_AGENT_NAME": "claude-code"}
        self.assertEqual(run(self.root, "scripts/agentctl.py", "commit", "--agent", "claude-code", env=env).returncode, 0)
        code = "import sys; sys.path[:0] = ['.agents/bin', '.agents/lib']; import finish, project_config; print(finish.release(project_config.load_config(), 'auto'))"
        res = run(self.root, sys.executable, "-c", code, env=env)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("lock", marker.read_text(encoding="utf-8"))


class TestCommandTest(unittest.TestCase):
    """R1.3: the default test command loads tests as a package and buffers output."""

    def test_default_command_everywhere(self) -> None:
        """R1.3: stack default, template config, scanner and tdd runner use `-t . -b`."""
        self.assertEqual(UV_TEST, "uv run python -m unittest discover -s tests -t . -b")
        toml = (TEMPLATE_ROOT / ".agents" / "project.toml").read_text(encoding="utf-8")
        # The template runs its own suite class by class in parallel (SPEC-011 R16); each class still loads
        # as `tests.<module>` and buffers output, the two things R1.3 is about
        self.assertIn('test = "uv run python .agents/bin/parallel_tests.py"', toml)
        runner = (TEMPLATE_ROOT / ".agents" / "bin" / "parallel_tests.py").read_text(encoding="utf-8")
        self.assertIn('"-m", "unittest", "-b"', runner)
        self.assertIn('default="tests"', runner)
        for rel in (".agents/bin/scan_compliance.py",
                    ".agents/skills/tdd-bugfix/scripts/tdd_runner.py"):
            text = (TEMPLATE_ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("discover -s tests -v", text, rel)
            self.assertIn("discover -s tests -t .", text, rel)
        self.assertTrue((TEMPLATE_ROOT / "tests" / "__init__.py").is_file(), "-t . needs tests/ to be a package")


class RemovedCommentTest(ScaffoldedProject):
    """R1.5 / S6: the deleted-comment warning understands file types and moved code."""

    def commit_all(self) -> None:
        """Commit every change so the next edit starts from a clean tree."""
        run(self.root, "git", "add", "-A")
        run(self.root, "git", "commit", "-qm", "chore: base\n\nAgent: test-harness", "--no-verify")

    def test_css_selectors_and_markdown_headings_are_not_comments(self) -> None:
        """S6: deleting CSS `#id` rules and Markdown headings is not reported.

        @spec SPEC-003 S6
        """
        (self.root / "style.css").write_text("".join(f"#box{i} {{ color: red; }}\n" for i in range(6)), encoding="utf-8")
        (self.root / "notes.md").write_text("".join(f"# Heading {i}\n\ntext\n\n" for i in range(6)), encoding="utf-8")
        self.commit_all()
        (self.root / "style.css").write_text("", encoding="utf-8")
        (self.root / "notes.md").write_text("", encoding="utf-8")
        self.assertEqual(review_guard.removed_comment_issues(self.root), [])

    def test_moved_comments_are_not_deleted(self) -> None:
        """S6: comments moved verbatim into a new untracked file do not count as deleted.

        @spec SPEC-003 S6
        """
        body = "".join(f"# step {i}: explain why\nx{i} = {i}\n" for i in range(6))
        (self.root / "old.py").write_text(body, encoding="utf-8")
        self.commit_all()
        (self.root / "old.py").write_text("", encoding="utf-8")
        (self.root / "new.py").write_text(body, encoding="utf-8")
        self.assertEqual(review_guard.removed_comment_issues(self.root), [])

    def test_real_python_comment_deletion_still_warns(self) -> None:
        """R1.5: deleting more than 3 Python comments is still reported."""
        (self.root / "old.py").write_text("".join(f"# reason {i}\nx{i} = {i}\n" for i in range(6)), encoding="utf-8")
        self.commit_all()
        (self.root / "old.py").write_text("".join(f"x{i} = {i}\n" for i in range(6)), encoding="utf-8")
        issues = review_guard.removed_comment_issues(self.root)
        self.assertEqual(len(issues), 1)
        self.assertIn("6", issues[0]["msg"] if "msg" in issues[0] else json.dumps(issues[0], ensure_ascii=False))


class FeedbackCollectorTest(unittest.TestCase):
    """R1.6: the collector reads only the summary table, knows 已整合, and skips archived projects."""

    def write_project(self, base: Path, name: str, body: str, archived: bool = False) -> Path:
        """Create a minimal project with a feedback file.

        Args:
            base: Parent folder.
            name: Project folder name.
            body: Content of `docs/TEMPLATE_FEEDBACK.md`.
            archived: Whether `[project] archived = true` is set.

        Returns:
            The feedback file path.
        """
        root = base / name
        (root / "docs").mkdir(parents=True)
        (root / ".agents").mkdir()
        (root / ".agents" / "project.toml").write_text(
            f'[project]\nname = "{name}"\n' + ("archived = true\n" if archived else ""), encoding="utf-8")
        path = root / "docs" / "TEMPLATE_FEEDBACK.md"
        path.write_text(body, encoding="utf-8")
        return path

    def test_only_summary_table_rows(self) -> None:
        """R1.6: a 4-column table in the detailed notes is not read as suggestions."""
        body = ("# FB\n\n## 總表\n\n| 日期 | 建議 | 來源 | 狀態 |\n|---|---|---|---|\n"
                "| 2026-12-14 | real idea | chat | 待決定 |\n\n## 詳細\n\n"
                "| 能力 | Antigravity | Claude | 差異 |\n|---|---|---|---|\n| skills | yes | yes | none |\n")
        rows = feedback.parse_rows(body)
        self.assertEqual([r[1] for r in rows], ["real idea"])

    def test_merged_status_is_closed(self) -> None:
        """R1.6: `已整合（…）` counts as decided."""
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write_project(Path(tmp), "p", "| 日期 | 建議 | 來源 | 狀態 |\n|---|---|---|---|\n"
                                      "| 2026-12-01 | old | chat | 已整合（移至 other A1） |\n")
            items = feedback.read_suggestions(path)
            self.assertFalse(feedback.is_open(items[0]))

    def test_archived_project_is_skipped(self) -> None:
        """R1.6: projects with `[project] archived = true` are not collected."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            table = "| 日期 | 建議 | 來源 | 狀態 |\n|---|---|---|---|\n| 2026-12-01 | idea | chat | 待決定 |\n"
            active = self.write_project(base, "active", table)
            archived = self.write_project(base, "old", table, archived=True)
            kept = feedback.drop_archived([active, archived])
            self.assertEqual(kept, [active])


class VersionAndBoardTest(unittest.TestCase):
    """R1.7–R1.10: version consistency, status version, board freshness, scanner checks."""

    def test_status_shows_template_version(self) -> None:
        """R1.8: in the template (no framework.lock) status shows FRAMEWORK_VERSION, not `v?`."""
        res = run(TEMPLATE_ROOT, "scripts/agentctl.py", "status")
        first = res.stdout.splitlines()[0]
        self.assertIn(f"framework v{project_config.FRAMEWORK_VERSION}", first)

    def test_template_versions_agree(self) -> None:
        """R1.7: pyproject, FRAMEWORK_VERSION, CHANGELOG section and git tag agree in the template."""
        problems = scan_compliance.version_consistency_issues(TEMPLATE_ROOT)
        self.assertEqual(problems, [], problems)

    def test_version_mismatch_is_reported(self) -> None:
        """R1.10: a version without a CHANGELOG section or tag is reported."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run(root, "git", "init", "-q")
            (root / "pyproject.toml").write_text('[project]\nname = "x"\nversion = "1.2.0"\n', encoding="utf-8")
            (root / "CHANGELOG.md").write_text("# Changelog\n\n## [Unreleased]\n\n## [1.1.0] - 2026-01-01\n", encoding="utf-8")
            problems = scan_compliance.version_consistency_issues(root)
            self.assertTrue(any("1.2.0" in p for p in problems), problems)

    def test_stale_board_is_reported(self) -> None:
        """R1.9 → SPEC-008 R7: commits without an Agent trailer since the latest tag are reported; a tag clears them."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run(root, "git", "init", "-q")
            (root / "a.txt").write_text("a\n", encoding="utf-8")
            run(root, "git", "add", "-A")
            run(root, "git", "commit", "-qm", "feat: attributed\n\nAgent: claude-code", "--no-verify")
            self.assertEqual(scan_compliance.unattributed_commit_issues(root), [])
            (root / "b.txt").write_text("b\n", encoding="utf-8")
            run(root, "git", "add", "b.txt")
            run(root, "git", "commit", "-qm", "plain git commit", "--no-verify")
            self.assertTrue(scan_compliance.unattributed_commit_issues(root))
            run(root, "git", "tag", "-a", "v0.2.0", "-m", "Release v0.2.0")
            self.assertEqual(scan_compliance.unattributed_commit_issues(root), [], "only commits after the latest tag count")


if __name__ == "__main__":
    unittest.main()
