#!/usr/bin/env python3
"""Tests for SPEC-004: safe releases, idempotent writers, fast feedback and agent efficiency."""

from __future__ import annotations

import json
import logging
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import release_tools  # noqa: E402

sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)


def git(cwd: Path, *args: str) -> str:
    """Run git quietly in `cwd`.

    Args:
        cwd: Repository folder.
        *args: Git arguments.

    Returns:
        Standard output, stripped.
    """
    res = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True)
    return res.stdout.strip()


def make_repo(root: Path) -> None:
    """Create a git repository with one commit.

    Args:
        root: Empty folder to turn into a repository.
    """
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "t")
    (root / "README.md").write_text("x\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")


class Case(unittest.TestCase):
    """A temporary folder per test."""

    def setUp(self) -> None:
        """Create the folder."""
        self.tmp = Path(tempfile.mkdtemp(prefix="spec004-"))

    def tearDown(self) -> None:
        """Delete it."""
        shutil.rmtree(self.tmp, ignore_errors=True)


class VersionConsistencyTest(Case):
    """Phase 1: R1.1 and R1.6."""

    def test_unwritable_version_file_is_reported(self) -> None:
        """@spec SPEC-004 S1: a version file that did not take the new version is named, so the release stops."""
        (self.tmp / "pyproject.toml").write_text('[project]\nversion = "1.2.3"\n', encoding="utf-8")
        (self.tmp / "about.py").write_text('"""About."""\nNAME = "x"\n', encoding="utf-8")
        config = {"release": {"version_files": ["pyproject.toml", "about.py"]}}
        problems = release_tools.version_mismatches(self.tmp, config, "1.2.4", written=["pyproject.toml"])
        self.assertTrue(any("about.py" in p for p in problems), problems)
        (self.tmp / "pyproject.toml").write_text('[project]\nversion = "1.2.4"\n', encoding="utf-8")
        (self.tmp / "about.py").write_text('"""About."""\n__version__ = "1.2.4"\n', encoding="utf-8")
        self.assertEqual(release_tools.version_mismatches(self.tmp, config, "1.2.4"), [])

    def test_restore_puts_files_back(self) -> None:
        """@spec SPEC-004 S1: a stopped release leaves no half-bumped files and no commit or tag."""
        make_repo(self.tmp)
        (self.tmp / "README.md").write_text("changed\n", encoding="utf-8")
        head = git(self.tmp, "rev-parse", "HEAD")
        release_tools.restore_files(self.tmp, ["README.md"])
        self.assertEqual((self.tmp / "README.md").read_text(encoding="utf-8"), "x\n")
        self.assertEqual(git(self.tmp, "rev-parse", "HEAD"), head)
        self.assertEqual(git(self.tmp, "tag", "--list"), "")

    def test_hardcoded_current_version_in_tests(self) -> None:
        """@spec SPEC-004 S6: a test that spells out the current version is reported with file and line."""
        (self.tmp / "tests").mkdir()
        (self.tmp / "tests" / "test_x.py").write_text('"""T."""\n\nVERSION = "9.7.1"\nOTHER = "9.7.0"\n', encoding="utf-8")
        findings = release_tools.hardcoded_version_findings(self.tmp, "9.7.1")
        self.assertEqual(len(findings), 1)
        self.assertIn("tests/test_x.py:3", findings[0])
        self.assertIn("FRAMEWORK_VERSION", findings[0])

    def test_template_tests_do_not_hardcode_the_version(self) -> None:
        """The template's own tests follow R1.6."""
        sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
        import project_config

        self.assertEqual(release_tools.hardcoded_version_findings(TEMPLATE_ROOT, project_config.FRAMEWORK_VERSION), [])


class RecordsGateTest(Case):
    """Phase 1: R1.6 inside `agentctl check`."""

    def test_check_fails_on_hardcoded_version(self) -> None:
        """@spec SPEC-004 S6: the records gate fails (not just warns) on a hard-coded current version."""
        sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "skills" / "compliance-scanner" / "scripts"))
        import scan_compliance

        shutil.copytree(TEMPLATE_ROOT / ".agents" / "lib", self.tmp / ".agents" / "lib",
                        ignore=shutil.ignore_patterns("__pycache__"))
        (self.tmp / "pyproject.toml").write_text('[project]\nname = "x"\nversion = "9.6.3"\n', encoding="utf-8")
        (self.tmp / "tests").mkdir()
        (self.tmp / "tests" / "test_v.py").write_text('"""T."""\nV = "9.6.3"\n', encoding="utf-8")
        result = scan_compliance.check_records(self.tmp)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("tests/test_v.py:2" in f for f in result["findings"]), result["findings"])


class CleanCheckoutTest(Case):
    """Phase 1: R1.2."""

    def test_ignored_files_do_not_reach_the_test_run(self) -> None:
        """@spec SPEC-004 S2: tests run in a clean checkout and the temporary worktree is removed."""
        make_repo(self.tmp)
        (self.tmp / ".gitignore").write_text(".cache/\n", encoding="utf-8")
        git(self.tmp, "add", "-A")
        git(self.tmp, "commit", "-q", "-m", "ignore")
        (self.tmp / ".cache").mkdir()
        (self.tmp / ".cache" / "bad").write_text("only on this computer", encoding="utf-8")
        probe = f"{shlex.quote(sys.executable)} -c \"import pathlib,sys; sys.exit(1 if pathlib.Path('.cache/bad').exists() else 0)\""
        self.assertNotEqual(subprocess.run(probe, shell=True, cwd=self.tmp).returncode, 0)
        code, output = release_tools.run_in_clean_checkout(self.tmp, probe)
        self.assertEqual(code, 0, output)
        self.assertEqual(len(git(self.tmp, "worktree", "list").splitlines()), 1)


class VulnerabilityScanTest(Case):
    """Phase 1: R1.3."""

    def test_vulnerability_stops_the_release(self) -> None:
        """@spec SPEC-004 S3: a known vulnerability is reported with package, id and fixed version."""
        (self.tmp / "uv.lock").write_text("version = 1\n", encoding="utf-8")
        report = "Name Version ID Fix Versions\n---- ------- -- ------------\nopentelemetry-api 1.45.1 CVE-2026-126360 1.45.2\n"

        def fake(cmd: list[str], cwd: Path) -> tuple[int, str]:
            """Pretend pip-audit found one vulnerability."""
            return 1, report

        status, message = release_tools.vulnerability_scan(self.tmp, runner=fake, online=True)
        self.assertEqual(status, "fail")
        self.assertIn("CVE-2026-126360", message)
        self.assertIn("opentelemetry-api", message)

    def test_offline_is_not_a_pass(self) -> None:
        """@spec SPEC-004 S4: without a network the scan is "unchecked", never a pass."""
        (self.tmp / "uv.lock").write_text("version = 1\n", encoding="utf-8")
        status, message = release_tools.vulnerability_scan(self.tmp, runner=lambda c, d: (0, ""), online=False)
        self.assertEqual(status, "unchecked")
        self.assertIn("未檢查", message)

    def test_nothing_to_scan(self) -> None:
        """A project without lock files has nothing to scan."""
        status, _ = release_tools.vulnerability_scan(self.tmp, runner=lambda c, d: (1, "boom"), online=True)
        self.assertEqual(status, "pass")


class ReleasePushTest(Case):
    """Phase 1: R1.4 and R1.5."""

    def test_atomic_push_of_commit_and_tag(self) -> None:
        """@spec SPEC-004 S5: commit and tag are pushed together; without confirm nothing is pushed."""
        remote = self.tmp / "remote.git"
        work = self.tmp / "work"
        work.mkdir()
        git(self.tmp, "init", "-q", "--bare", str(remote))
        make_repo(work)
        git(work, "remote", "add", "origin", str(remote))
        git(work, "tag", "-a", "v1.0.0", "-m", "Release v1.0.0")
        plan = release_tools.push_plan(work)
        self.assertEqual(plan["command"], ["git", "push", "--atomic", "origin", "main", "v1.0.0"])
        self.assertEqual(git(remote, "tag", "--list"), "")
        code, _ = release_tools.push_release(work, plan, env={"ALLOW_PUSH": "1"})
        self.assertEqual(code, 0)
        self.assertEqual(git(remote, "tag", "--list"), "v1.0.0")
        self.assertEqual(git(remote, "rev-parse", "main"), git(work, "rev-parse", "HEAD"))

    def test_no_tag_on_head_is_refused(self) -> None:
        """A push without a release tag on HEAD is refused with the command to make one."""
        make_repo(self.tmp)
        with self.assertRaises(release_tools.ReleaseError) as ctx:
            release_tools.push_plan(self.tmp)
        self.assertIn("finish --tag", str(ctx.exception))

    def test_failed_ci_moves_forward(self) -> None:
        """@spec SPEC-004 S5: a failed CI points to the next patch release and never deletes the tag."""
        hint = release_tools.fix_forward_hint("1.2.3")
        self.assertIn("1.2.4", hint)
        self.assertIn("finish --tag --bump patch", hint)
        source = (TEMPLATE_ROOT / ".agents" / "lib" / "release_tools.py").read_text(encoding="utf-8")
        for forbidden in ('"tag", "-d"', '"--delete"', '"tag", "-f"'):
            self.assertNotIn(forbidden, source)


def run(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    """Run a framework script (or any command) in `cwd`.

    Args:
        cwd: Working directory.
        *args: Command; a leading `.py` path runs with the current Python.

    Returns:
        The completed process.
    """
    cmd = [sys.executable, *args] if args[0].endswith(".py") else list(args)
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env={**os.environ, "AI_AGENT_NAME": "tester"})


class IdempotencyTest(Case):
    """Phase 2: R2.1 and R2.3."""

    def setUp(self) -> None:
        """Scaffold and commit one project."""
        super().setUp()
        self.root = self.tmp / "idem"
        scaffold_project(self.root, "idem", stack="python")
        self.commit_all()

    def commit_all(self) -> None:
        """Commit every change without running the project's hooks."""
        git(self.root, "add", "-A")
        subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "commit", "-q", "--allow-empty", "-m", "chore: snapshot"],
                       cwd=self.root, check=True, capture_output=True)

    def test_writers_change_nothing_the_second_time(self) -> None:
        """@spec SPEC-004 S7: sync, update, scale set, inventory and readme facts are idempotent."""
        commands = [
            ("scripts/agentctl.py", "sync"),
            ("scripts/agentctl.py", "update", "--from", str(TEMPLATE_ROOT)),
            ("scripts/agentctl.py", "scale", "set", "system", "--yes"),
            ("scripts/agentctl.py", "inventory"),
            (".agents/bin/readme_facts.py", "--fix"),
        ]
        for cmd in commands:  # each command on its own: f(f(x)) == f(x)
            first = run(self.root, *cmd)
            self.assertEqual(first.returncode, 0, f"{cmd}: {first.stdout}{first.stderr}")
            self.commit_all()
            run(self.root, *cmd)
            changed = git(self.root, "status", "--porcelain")
            self.assertEqual(changed, "", f"second run of {' '.join(cmd)} changed files")

    def test_update_removes_duplicate_hooks_and_keeps_the_users(self) -> None:
        """@spec SPEC-004 S8: duplicated framework hooks are cleaned, the user's own hook is kept and reported."""
        import sync_agent_adapters

        settings = self.root / ".claude" / "settings.json"
        ours = {"matcher": "startup", "hooks": [{"type": "command", "command": sync_agent_adapters.BRIEF_COMMAND}]}
        mine = {"matcher": "startup", "hooks": [{"type": "command", "command": "echo hello"}]}
        data = json.loads(settings.read_text(encoding="utf-8")) if settings.exists() else {}
        data.setdefault("hooks", {})["SessionStart"] = [ours, mine, ours, ours]
        settings.parent.mkdir(exist_ok=True)
        settings.write_text(json.dumps(data), encoding="utf-8")
        res = run(self.root, "scripts/agentctl.py", "update", "--from", str(TEMPLATE_ROOT))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        starts = json.loads(settings.read_text(encoding="utf-8"))["hooks"]["SessionStart"]
        self.assertEqual(starts.count(ours), 1)
        self.assertIn(mine, starts)
        self.assertIn("2 份重複", res.stdout)


if __name__ == "__main__":
    unittest.main()
