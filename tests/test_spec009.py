#!/usr/bin/env python3
"""SPEC-009: the framework outside the project (shared per-version cache), hooks and modes."""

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
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))

from project_config import FRAMEWORK_VERSION  # noqa: E402

from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)
TEST_ENV = {"TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1"}
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.com"}
for _var in ("AI_AGENT_NAME", "CLAUDECODE", "GEMINI_CLI", "AGENT_MODE", "AGENTCTL_PROJECT_ROOT", "AGENTCTL_FRAMEWORK_DIR"):
    os.environ.pop(_var, None)
TOKEN = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"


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


def make_source(folder: Path, extra_tag: str = "") -> Path:
    """Build a local template repository holding today's framework under tag `v<FRAMEWORK_VERSION>`.

    Args:
        folder: Where to create it.
        extra_tag: Another tag on the same commit (its version does not match the content).

    Returns:
        The repository path.
    """
    for part in ("bin", "lib"):
        shutil.copytree(TEMPLATE_ROOT / ".agents" / part, folder / ".agents" / part, ignore=shutil.ignore_patterns("__pycache__"))
    run(folder, "git", "init", "-q", "-b", "main")
    run(folder, "git", "add", "-A")
    run(folder, "git", "commit", "-qm", "framework", "--no-verify")
    run(folder, "git", "tag", f"v{FRAMEWORK_VERSION}")
    if extra_tag:
        run(folder, "git", "tag", extra_tag)
    return folder


class ExternalCase(unittest.TestCase):
    """A fresh project, a local template repository and an empty cache per test."""

    def setUp(self) -> None:
        """Scaffold the project and the source repository."""
        self.tmp = Path(tempfile.mkdtemp(prefix="spec009-"))
        self.cache = self.tmp / "cache"
        self.source = make_source(self.tmp / "source", extra_tag="v8.8.8")
        self.root = self.tmp / "proj"
        with mock.patch.dict(os.environ, TEST_ENV):
            scaffold_project(self.root, "proj", stack="python")
        toml = self.root / ".agents" / "project.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace(
            'test = "uv run python -m unittest discover -s tests -t . -b"',
            f'test = "{shlex.quote(sys.executable)} -m unittest discover -s tests -v"'), encoding="utf-8")
        run(self.root, "git", "commit", "-qam", "chore(test): offline test command\n\nAgent: test-harness")
        self.env = {"AGENTCTL_CACHE": str(self.cache)}

    def tearDown(self) -> None:
        """Delete everything."""
        shutil.rmtree(self.tmp, ignore_errors=True)

    def agentctl(self, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
        """Run the project's launcher.

        Args:
            *args: Sub-command and arguments.
            env: Extra environment variables.

        Returns:
            The completed process.
        """
        return run(self.root, "scripts/agentctl.py", *args, env={**self.env, **(env or {})})

    def go_external(self) -> None:
        """Switch the project to external mode with the local source."""
        res = self.agentctl("framework", "mode", "external", "--source", str(self.source), "--yes")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def set_lock_version(self, version: str) -> None:
        """Point the lock at another version.

        Args:
            version: Version to write.
        """
        lock = self.root / ".agents" / "framework.lock"
        lock.write_text(lock.read_text(encoding="utf-8").replace(f'"framework_version": "{FRAMEWORK_VERSION}"',
                                                                 f'"framework_version": "{version}"'), encoding="utf-8")


class PhaseOneTest(ExternalCase):
    """Framework scripts, hooks and skills work from a copy outside the project."""

    def test_framework_copy_elsewhere_acts_on_the_project(self) -> None:
        """@spec SPEC-009 S1: a copy outside the project shows that project's status."""
        copy = self.tmp / "fwcopy"
        for part in ("bin", "lib"):
            shutil.copytree(TEMPLATE_ROOT / ".agents" / part, copy / part)
        res = run(self.root, str(copy / "bin" / "agentctl.py"), "status", "--brief", env={"AGENTCTL_PROJECT_ROOT": str(self.root)})
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("# proj", res.stdout)

    def test_path_and_exec(self) -> None:
        """@spec SPEC-009 S2: path names the framework; exec returns the script's code; unknown scripts exit 2."""
        self.assertEqual(Path(self.agentctl("framework", "path").stdout.strip()).resolve(), (self.root / ".agents").resolve())
        direct = run(self.root, ".agents/bin/check_staged.py").returncode
        self.assertEqual(self.agentctl("framework", "exec", "check_staged.py").returncode, direct)
        self.assertEqual(self.agentctl("framework", "exec", "nope.py").returncode, 2)
        self.assertEqual(self.agentctl("framework", "exec", "../scripts/agentctl.py").returncode, 2)

    def test_hooks_scan_secrets_in_external_mode(self) -> None:
        """@spec SPEC-009 S3: without .agents/bin the pre-commit hook still blocks a token."""
        self.go_external()
        run(self.root, "git", "add", "-A")
        run(self.root, "git", "commit", "-qm", "chore: external\n\nAgent: test-harness", env=self.env)
        leak = self.root / "src" / "proj" / "services" / "leak.py"
        leak.write_text(f'"""Leak."""\n\nTOKEN = "{TOKEN}"\n', encoding="utf-8")
        run(self.root, "git", "add", "-A")
        res = run(self.root, "git", "commit", "-qm", "feat: leak\n\nAgent: test-harness", env=self.env)
        self.assertNotEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("PRE-COMMIT BLOCKED", res.stdout + res.stderr)

    def test_missing_framework_blocks_the_commit(self) -> None:
        """@spec SPEC-009 S4: no .agents/bin and no reachable framework blocks the commit with a reason."""
        self.go_external()
        shutil.rmtree(self.cache)
        toml = self.root / ".agents" / "project.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace(str(self.source), str(self.tmp / "missing")), encoding="utf-8")
        (self.root / "notes.txt").write_text("x\n", encoding="utf-8")
        run(self.root, "git", "add", "-A")
        res = run(self.root, "git", "commit", "-qm", "chore: notes\n\nAgent: test-harness", env=self.env)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("framework (external mode) cannot be found", res.stdout + res.stderr)

    def test_skill_scripts_find_the_library(self) -> None:
        """@spec SPEC-009 S5: code-review-guard runs in a project without .agents/lib."""
        self.go_external()
        framework = self.cache / FRAMEWORK_VERSION
        res = run(self.root, ".agents/skills/code-review-guard/scripts/review_guard.py", "--quiet",
                  env={**self.env, "AGENTCTL_FRAMEWORK_DIR": str(framework)})
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)


class PhaseTwoTest(ExternalCase):
    """The per-version cache, mode switching, update and CI."""

    def test_fetch_once_then_reuse(self) -> None:
        """@spec SPEC-009 S6: the first run fetches the locked version into the cache; the second reuses it."""
        self.go_external()
        shutil.rmtree(self.cache)
        first = self.agentctl("status", "--brief")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        self.assertIn("# proj", first.stdout)
        self.assertIn("取得框架", first.stderr)
        self.assertTrue((self.cache / FRAMEWORK_VERSION / "bin" / "agentctl.py").is_file())
        second = self.agentctl("status", "--brief")
        self.assertNotIn("取得框架", second.stderr)

    def test_moved_tag_is_refused(self) -> None:
        """ADR-019: when the tag no longer points at the commit the lock recorded, the fetch is refused."""
        self.go_external()
        shutil.rmtree(self.cache)
        lock = self.root / ".agents" / "framework.lock"
        data = json.loads(lock.read_text(encoding="utf-8"))
        data["framework_commit"] = "0" * 40  # what a moved tag looks like from the project's side
        lock.write_text(json.dumps(data), encoding="utf-8")
        res = self.agentctl("status", "--brief")
        self.assertEqual(res.returncode, 3, res.stdout + res.stderr)
        self.assertIn("tag 可能被移動過", res.stderr)
        self.assertFalse((self.cache / FRAMEWORK_VERSION).exists())

    def test_recorded_commit_is_accepted(self) -> None:
        """ADR-019: the lock's framework_commit equal to the tag's commit fetches normally."""
        self.go_external()
        shutil.rmtree(self.cache)
        tag = run(self.source, "git", "rev-list", "-n", "1", f"v{FRAMEWORK_VERSION}").stdout.strip()
        lock = self.root / ".agents" / "framework.lock"
        data = json.loads(lock.read_text(encoding="utf-8"))
        data["framework_commit"] = tag
        lock.write_text(json.dumps(data), encoding="utf-8")
        res = self.agentctl("status", "--brief")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_missing_version_exits_3_cleanly(self) -> None:
        """@spec SPEC-009 S7: a tag that does not exist exits 3, names the fixes and leaves no half folder."""
        self.go_external()
        self.set_lock_version("9.9.9")
        res = self.agentctl("status")
        self.assertEqual(res.returncode, 3, res.stdout + res.stderr)
        self.assertIn("source", res.stderr)
        self.assertIn("framework mode vendored", res.stderr)
        self.assertEqual(sorted(p.name for p in self.cache.iterdir()), [FRAMEWORK_VERSION])

    def test_tag_with_other_version_is_refused(self) -> None:
        """@spec SPEC-009 S8: a tag whose FRAMEWORK_VERSION differs is not cached."""
        self.go_external()
        self.set_lock_version("8.8.8")
        res = self.agentctl("status")
        self.assertEqual(res.returncode, 3, res.stdout + res.stderr)
        self.assertIn("不符合", res.stderr)
        self.assertFalse((self.cache / "8.8.8").exists())

    def test_version_without_external_support_is_refused(self) -> None:
        """@spec SPEC-009 S8: a framework version from before SPEC-009 is not cached (it would act on the cache folder)."""
        old = self.tmp / "old"
        for part in ("bin", "lib"):
            shutil.copytree(TEMPLATE_ROOT / ".agents" / part, old / ".agents" / part, ignore=shutil.ignore_patterns("__pycache__"))
        (old / ".agents" / "bin" / "framework_cmd.py").unlink()
        config = old / ".agents" / "lib" / "project_config.py"
        config.write_text(config.read_text(encoding="utf-8").replace(f'FRAMEWORK_VERSION = "{FRAMEWORK_VERSION}"',
                                                                     'FRAMEWORK_VERSION = "7.7.7"'), encoding="utf-8")
        run(old, "git", "init", "-q", "-b", "main")
        run(old, "git", "add", "-A")
        run(old, "git", "commit", "-qm", "old framework", "--no-verify")
        run(old, "git", "tag", "v7.7.7")
        self.go_external()
        self.set_lock_version("7.7.7")
        toml = self.root / ".agents" / "project.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace(str(self.source), str(old)), encoding="utf-8")
        lock = self.root / ".agents" / "framework.lock"  # a new source has its own tag commit (ADR-019)
        data = json.loads(lock.read_text(encoding="utf-8"))
        data.pop("framework_commit", None)
        lock.write_text(json.dumps(data), encoding="utf-8")
        res = self.agentctl("status")
        self.assertEqual(res.returncode, 3, res.stdout + res.stderr)
        self.assertIn("還不支援放在專案外", res.stderr)
        self.assertFalse((self.cache / "7.7.7").exists())

    def test_switch_to_external(self) -> None:
        """@spec SPEC-009 S9: preview changes nothing; --yes removes bin/lib from git and the tools still run."""
        before = run(self.root, "git", "status", "--porcelain").stdout
        preview = self.agentctl("framework", "mode", "external", "--source", str(self.source))
        self.assertEqual(preview.returncode, 0, preview.stdout + preview.stderr)
        self.assertEqual(run(self.root, "git", "status", "--porcelain").stdout, before)
        self.assertIn("本機路徑", preview.stdout)
        self.go_external()
        self.assertEqual(run(self.root, "git", "ls-files", ".agents/bin", ".agents/lib").stdout.strip(), "")
        self.assertFalse((self.root / ".agents" / "bin").exists())
        self.assertIn('mode = "external"', (self.root / ".agents" / "project.toml").read_text(encoding="utf-8"))
        res = self.agentctl("commit", "--agent", "claude-code", "-m", "chore(framework): use the shared framework cache")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        check = self.agentctl("check")
        self.assertEqual(check.returncode, 0, check.stdout[-2000:] + check.stderr[-1000:])

    def test_local_changes_block_the_switch(self) -> None:
        """@spec SPEC-009 S10: a changed framework file is listed and nothing is removed."""
        changed = self.root / ".agents" / "bin" / "ci_status.py"
        changed.write_text(changed.read_text(encoding="utf-8") + "\n# local tweak\n", encoding="utf-8")
        res = self.agentctl("framework", "mode", "external", "--source", str(self.source), "--yes")
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn(".agents/bin/ci_status.py", res.stderr)
        self.assertTrue((self.root / ".agents" / "lib" / "project_config.py").is_file())

    def test_switch_back_to_vendored(self) -> None:
        """@spec SPEC-009 S11: vendored copies the framework back and records the mode."""
        self.go_external()
        res = self.agentctl("framework", "mode", "vendored", "--yes")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertTrue((self.root / ".agents" / "bin" / "agentctl.py").is_file())
        self.assertTrue((self.root / ".agents" / "lib" / "project_config.py").is_file())
        self.assertIn('mode = "vendored"', (self.root / ".agents" / "project.toml").read_text(encoding="utf-8"))
        again = self.agentctl("framework", "mode", "external", "--yes")  # the lock was refreshed: no false "local change"
        self.assertEqual(again.returncode, 0, again.stdout + again.stderr)

    def test_update_skips_bin_and_lib(self) -> None:
        """@spec SPEC-009 S12: updating an external project plans no .agents/bin or .agents/lib files."""
        self.go_external()
        (self.root / ".agents" / "hooks" / "pre-commit").write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
        res = run(TEMPLATE_ROOT, ".agents/bin/update_framework.py", "--from", str(TEMPLATE_ROOT), "--project", str(self.root), "--dry-run")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("external 模式", res.stdout)
        self.assertNotIn(".agents/bin/", res.stdout)
        self.assertNotIn(".agents/lib/", res.stdout)

    def test_ci_goes_through_the_launcher(self) -> None:
        """@spec SPEC-009 S13: the generated CI never calls .agents/bin directly."""
        workflow = (self.root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        runs = [ln for ln in workflow.splitlines() if "run:" in ln]
        self.assertTrue(runs)
        self.assertFalse([ln for ln in runs if ".agents/bin/" in ln], runs)

    def test_template_refuses_to_switch(self) -> None:
        """@spec SPEC-009 S14: the template is the framework's source and cannot switch."""
        before = run(TEMPLATE_ROOT, "git", "status", "--porcelain").stdout
        res = run(TEMPLATE_ROOT, "scripts/agentctl.py", "framework", "mode", "external", "--yes")
        self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
        self.assertEqual(run(TEMPLATE_ROOT, "git", "status", "--porcelain").stdout, before)


if __name__ == "__main__":
    unittest.main()
