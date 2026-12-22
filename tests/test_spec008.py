#!/usr/bin/env python3
"""SPEC-008: CHANGELOG fragments and a handoff board that does not change on every commit."""

from __future__ import annotations

import logging
import os
import shlex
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
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "skills" / "code-review-guard" / "scripts"))

import changelog_fragments as fragments  # noqa: E402
import scan_compliance  # noqa: E402
from project_config import release_bump  # noqa: E402

from project_template.packs.project_docs import build_changelog_readme  # noqa: E402
from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)
TEST_ENV = {"TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1"}
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.com"}
for _var in ("AI_AGENT_NAME", "CLAUDECODE", "GEMINI_CLI", "CURSOR_TRACE_ID", "WINDSURF_SESSION", "AGENT_MODE"):
    os.environ.pop(_var, None)
MODULE = ('"""Cache helpers."""\n\nimport logging\n\nlogger = logging.getLogger(__name__)\n\n\n'
          'def ttl(seconds: int) -> int:\n    """Clamp a TTL.\n\n    Args:\n        seconds: Requested TTL.\n\n'
          '    Returns:\n        TTL between 1 and 3600.\n    """\n    return max(1, min(seconds, 3600))\n')


def run(cwd: Path, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    """Run a command in `cwd`; a leading `.py` path runs with this interpreter.

    Args:
        cwd: Working directory.
        *args: Command and arguments.
        env: Extra environment variables.

    Returns:
        The completed process.
    """
    cmd = [sys.executable, *args] if args[0].endswith(".py") else list(args)
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          env={**os.environ, **TEST_ENV, **GIT_ENV, **(env or {})})


def write_fragment_file(root: Path, name: str, text: str) -> Path:
    """Write a raw fragment file for parser tests.

    Args:
        root: Project root.
        name: File name inside `changelog.d/`.
        text: File content.

    Returns:
        The path.
    """
    folder = root / fragments.FRAGMENT_DIR
    folder.mkdir(exist_ok=True)
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


class FragmentUnitTest(unittest.TestCase):
    """Reading, parsing and merging fragments without a project."""

    def setUp(self) -> None:
        """Create an empty folder."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        """Remove it."""
        self.tmp.cleanup()

    def test_readme_is_skipped(self) -> None:
        """@spec SPEC-008 S6: `_TEMPLATE.md` and non-Markdown files are not fragments."""
        write_fragment_file(self.root, "_TEMPLATE.md", "# changelog.d\n")
        write_fragment_file(self.root, "notes.txt", "x\n")
        write_fragment_file(self.root, "20261222T000000-aaaaaa.md", "### Added\n- one\n")
        found = fragments.read_fragments(self.root)
        self.assertEqual([(f.section, f.lines) for f in found], [("Added", ("one",))])

    def test_malformed_fragment_is_refused(self) -> None:
        """@spec SPEC-008 S5: a fragment without a heading stops the merge and names the file."""
        bad = write_fragment_file(self.root, "20261222T000000-bad000.md", "- no heading\n")
        text = "# Changelog\n\n## [Unreleased]\n\n## [0.1.0] - 2026-01-01\n"
        with self.assertRaises(fragments.FragmentError) as ctx:
            fragments.merge_into(self.root, text)
        self.assertIn(bad.name, str(ctx.exception))
        self.assertTrue(bad.exists())

    def test_pending_counts_fragments(self) -> None:
        """@spec SPEC-008 S7: an empty Unreleased plus an Added fragment is pending and bumps minor."""
        fragments.write_fragment(self.root, "Added", "feat(x): add y")
        text = "# Changelog\n\n## [Unreleased]\n\n## [0.1.0] - 2026-01-01\n"
        pending = fragments.pending_entries(self.root, text)
        self.assertEqual(pending, {"Added": ["feat(x): add y"]})
        self.assertEqual(release_bump(pending), "minor")
        self.assertTrue((self.root / "changelog.d" / "_TEMPLATE.md").exists(), "the folder explains itself")

    def test_new_project_readme_matches_the_library(self) -> None:
        """@spec SPEC-008 S12: new projects ship the same `_TEMPLATE.md` the library writes."""
        self.assertEqual(build_changelog_readme(), fragments.TEMPLATE_TEXT)


class SurgicalDeletedFunctionTest(unittest.TestCase):
    """ISSUE-020: deleting a whole function is removing dead code, not deleting comments."""

    def test_deleting_a_whole_function_is_not_counted(self) -> None:
        """A removed def with its docstring is not counted; a reworded comment is not; a dropped one is."""
        import review_guard  # noqa: PLC0415  (skill script folder is added below)

        whole = ("--- a/m.py\n+++ b/m.py\n@@ -1,8 +0,0 @@\n-def gone(x: int) -> int:\n"
                 '-    """Explain gone.\n-\n-    Args:\n-        x: Value.\n-    """\n-    # keep it small\n-    return x\n')
        self.assertEqual(review_guard._diff_comment_lines(whole)[0], [])
        partial = ('--- a/m.py\n+++ b/m.py\n@@ -2,2 +1,0 @@\n-    """Explain kept."""\n-    # a note\n')
        self.assertEqual(len(review_guard._diff_comment_lines(partial)[0]), 2)
        removed, added = review_guard._diff_comment_lines(
            '--- a/m.py\n+++ b/m.py\n@@ -2,2 +2,1 @@\n-    """Old wording."""\n-    # gone\n+    """New wording."""\n')
        left = list(removed)
        for line in added:
            if line in left:
                left.remove(line)
        self.assertEqual(left, ["# gone"], "a reworded docstring is not a deletion; the extra removed comment still is")


class CommitFragmentTest(unittest.TestCase):
    """`agentctl commit`, `finish.release` and `scale set` in a fresh project."""

    def setUp(self) -> None:
        """Scaffold one python project with an offline test command."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "proj"
        with mock.patch.dict(os.environ, TEST_ENV):
            scaffold_project(self.root, "proj", stack="python")
        toml = self.root / ".agents" / "project.toml"
        text = toml.read_text(encoding="utf-8").replace(
            'test = "uv run python -m unittest discover -s tests -t . -b"',
            f'test = "{shlex.quote(sys.executable)} -m unittest discover -s tests -v"')
        toml.write_text(text, encoding="utf-8")
        run(self.root, "git", "commit", "-qam", "chore(test): offline test command\n\nAgent: test-harness")

    def tearDown(self) -> None:
        """Remove the project."""
        self.tmp.cleanup()

    def commit(self, rel: str, message: str = "") -> subprocess.CompletedProcess:
        """Write a documented module and commit it with agentctl.

        Args:
            rel: Module path relative to the project root.
            message: Optional commit message.

        Returns:
            The completed process.
        """
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(MODULE, encoding="utf-8")
        extra = ["-m", message] if message else []
        res = run(self.root, "scripts/agentctl.py", "commit", "--agent", "claude-code", *extra)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        return res

    def fragment_files(self) -> list[str]:
        """List fragment file names (`_TEMPLATE.md` excluded).

        Returns:
            Sorted names.
        """
        folder = self.root / "changelog.d"
        return sorted(p.name for p in folder.glob("*.md") if not p.name.startswith("_")) if folder.is_dir() else []

    def test_commit_writes_a_fragment(self) -> None:
        """@spec SPEC-008 S1: the commit adds one fragment and leaves CHANGELOG.md alone."""
        before = (self.root / "CHANGELOG.md").read_text(encoding="utf-8")
        self.commit("src/proj/services/cache.py")
        self.assertEqual(len(self.fragment_files()), 1)
        self.assertEqual((self.root / "CHANGELOG.md").read_text(encoding="utf-8"), before)
        tree = (self.root / "docs" / "architecture" / "PROJECT_TREE.md").read_text(encoding="utf-8")
        self.assertNotIn(self.fragment_files()[0], tree, "ISSUE-023: fragments are not listed in the tree")
        shown = run(self.root, "git", "show", "--name-only", "--pretty=format:").stdout
        self.assertIn(f"changelog.d/{self.fragment_files()[0]}", shown)
        self.assertNotIn("CHANGELOG.md", shown)
        self.assertEqual(run(self.root, "git", "status", "--porcelain").stdout.strip(), "")

    def test_first_fragment_folder_is_in_the_committed_tree(self) -> None:
        """A project without changelog.d (updated from an old version) gets the folder in the same commit's tree (ISSUE-042)."""
        run(self.root, "git", "rm", "-rq", "changelog.d")
        run(self.root, "python3", ".agents/bin/update_tree.py")
        run(self.root, "git", "commit", "-qam", "chore(test): an old project without changelog.d\n\nAgent: test-harness")
        self.commit("src/proj/services/cache.py")
        tree = run(self.root, "git", "show", "HEAD:docs/architecture/PROJECT_TREE.md").stdout
        self.assertIn("changelog.d/", tree)
        self.assertEqual(run(self.root, "git", "status", "--porcelain").stdout.strip(), "")

    def test_ignored_handoff_board_does_not_stop_the_commit(self) -> None:
        """ISSUE-047: a project that git-ignores .agents/handoff/ still commits; the board stays untracked."""
        run(self.root, "git", "rm", "-rq", "--cached", ".agents/handoff")
        with (self.root / ".gitignore").open("a", encoding="utf-8") as handle:
            handle.write("\n.agents/handoff/\n")
        run(self.root, "git", "commit", "-qam", "chore(test): ignore the handoff board\n\nAgent: test-harness")
        run(self.root, "scripts/agentctl.py", "task", "create", "Cache", "--agent", "claude-code")
        run(self.root, "git", "add", "-A")
        run(self.root, "git", "commit", "-qm", "chore(test): a task card\n\nAgent: test-harness", "--no-verify")
        (self.root / ".agents" / "handoff" / "LATEST.md").write_text("# old board\n", encoding="utf-8")  # the commit rewrites it
        self.commit("src/proj/services/cache.py")
        tracked = run(self.root, "git", "ls-files", ".agents/handoff").stdout.strip()
        self.assertEqual(tracked, "")

    def test_bookkeeping_commit_writes_no_fragment(self) -> None:
        """@spec SPEC-008 S2: a commit that only touches task cards writes no fragment."""
        res = run(self.root, "scripts/agentctl.py", "task", "create", "Try it", "--agent", "claude-code")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        res = run(self.root, "scripts/agentctl.py", "commit", "--agent", "claude-code")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.fragment_files(), [])

    def test_failed_commit_removes_the_fragment(self) -> None:
        """@spec SPEC-008 S3: a commit blocked by the secret scan leaves no fragment behind."""
        before = (self.root / "CHANGELOG.md").read_text(encoding="utf-8")
        leak = self.root / "src" / "proj" / "services" / "leak.py"
        leak.write_text('"""Leak."""\n\nTOKEN = "ghp_' + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8" + '"\n', encoding="utf-8")
        res = run(self.root, "scripts/agentctl.py", "commit", "--agent", "claude-code")
        self.assertNotEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.fragment_files(), [])
        self.assertEqual((self.root / "CHANGELOG.md").read_text(encoding="utf-8"), before)

    def test_release_merges_fragments(self) -> None:
        """@spec SPEC-008 S4: fragments and old Unreleased lines become one section; fragments are deleted."""
        changelog = self.root / "CHANGELOG.md"
        changelog.write_text(changelog.read_text(encoding="utf-8").replace(
            "## [Unreleased]\n", "## [Unreleased]\n\n### Changed\n- chore: an older line\n", 1), encoding="utf-8")
        run(self.root, "git", "commit", "-qam", "chore: old unreleased line\n\nAgent: test-harness")
        self.commit("src/proj/services/cache.py", "feat(services): add cache")
        self.commit("src/proj/services/queue.py", "fix(services): clamp queue size (ISSUE-001)")  # a fix names its ISSUE (SPEC-012)
        code = ("import sys; sys.path[:0] = ['.agents/bin', '.agents/lib']; import finish, project_config; "
                "print(finish.release(project_config.load_config(), 'auto'))")
        res = run(self.root, sys.executable, "-c", code, env={"AI_AGENT_NAME": "claude-code"})
        self.assertEqual(res.stdout.strip().splitlines()[-1:], ["v0.2.0"], res.stdout + res.stderr)
        text = changelog.read_text(encoding="utf-8")
        section = text.split("## [0.2.0]", 1)[1].split("## [0.1.0]", 1)[0]
        self.assertLess(section.index("### Added"), section.index("### Changed"))
        self.assertLess(section.index("### Changed"), section.index("### Fixed"))
        for line in ("feat(services): add cache", "chore: an older line", "fix(services): clamp queue size"):
            self.assertIn(line, section)
        self.assertEqual(self.fragment_files(), [])
        deleted = run(self.root, "git", "show", "--name-status", "--pretty=format:").stdout
        self.assertEqual(deleted.count("D\tchangelog.d/"), 2, deleted)
        self.assertEqual(run(self.root, "git", "status", "--porcelain").stdout.strip(), "")

    def test_board_does_not_change_per_commit(self) -> None:
        """@spec SPEC-008 S8: two commits leave LATEST.md untouched and it holds no volatile fields."""
        board = self.root / ".agents" / "handoff" / "LATEST.md"
        run(self.root, "scripts/agentctl.py", "commit", "--agent", "claude-code")
        before = board.read_text(encoding="utf-8")
        self.commit("src/proj/services/cache.py")
        self.commit("src/proj/services/queue.py")
        after = board.read_text(encoding="utf-8")
        self.assertEqual(after, before)
        for volatile in ("最新 Git Commit", "最後更新時間", "最近操作 Agent"):
            self.assertNotIn(volatile, after)

    def test_status_shows_head_when_read(self) -> None:
        """@spec SPEC-008 S9: status prints the branch and the latest commit at read time."""
        self.commit("src/proj/services/cache.py", "feat(services): add cache")
        head = run(self.root, "git", "log", "-1", "--pretty=format:%h").stdout.strip()
        brief = run(self.root, "scripts/agentctl.py", "status", "--brief").stdout
        self.assertIn(head, brief)
        full = run(self.root, "scripts/agentctl.py", "status").stdout
        self.assertIn(head, full)
        self.assertIn("main", full)

    def test_unattributed_commit_is_reported(self) -> None:
        """@spec SPEC-008 S10: a plain `git commit` without an Agent trailer is listed; agentctl commits are not."""
        self.commit("src/proj/services/cache.py")
        self.assertEqual(scan_compliance.unattributed_commit_issues(self.root), [])
        (self.root / "a.txt").write_text("a\n", encoding="utf-8")
        run(self.root, "git", "add", "a.txt")
        run(self.root, "git", "commit", "-qm", "plain git commit", "--no-verify")
        sha = run(self.root, "git", "log", "-1", "--pretty=format:%h").stdout.strip()
        issues = scan_compliance.unattributed_commit_issues(self.root)
        self.assertEqual(len(issues), 1)
        self.assertIn(sha, issues[0])

    def test_scale_set_writes_a_fragment(self) -> None:
        """@spec SPEC-008 S11: `scale set` records the change as a Changed fragment."""
        before = (self.root / "CHANGELOG.md").read_text(encoding="utf-8")
        res = run(self.root, "scripts/agentctl.py", "scale", "set", "module", "--reason", "測試", "--yes")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        found = fragments.read_fragments(self.root)
        self.assertEqual([f.section for f in found], ["Changed"])
        self.assertIn("module", found[0].lines[0])
        self.assertEqual((self.root / "CHANGELOG.md").read_text(encoding="utf-8"), before)

    def test_new_project_has_fragment_folder(self) -> None:
        """@spec SPEC-008 S12: a new project ships `changelog.d/_TEMPLATE.md` and no second README."""
        self.assertTrue((self.root / "changelog.d" / "_TEMPLATE.md").is_file())
        self.assertFalse((self.root / "changelog.d" / "README.md").exists())


if __name__ == "__main__":
    unittest.main()
