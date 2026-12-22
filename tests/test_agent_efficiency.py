#!/usr/bin/env python3
"""TASK-015: commands that fail fast and say less, so agents spend fewer tokens and less time."""

from __future__ import annotations

import contextlib
import io
import logging
import os
import re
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

import auto_commit  # noqa: E402
import feature_inventory  # noqa: E402

from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)
TEST_ENV = {"TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1"}


def run(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    """Run a Python script in `cwd` and capture its output.

    Args:
        cwd: Working directory.
        *args: Script path and arguments.

    Returns:
        The completed process.
    """
    return subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, text=True,
                          env={**os.environ, **TEST_ENV})


class FinishTest(unittest.TestCase):
    """T1, T2: `finish` stops before the slow tests when a quick check fails, and prints only what matters."""

    @classmethod
    def setUpClass(cls) -> None:
        """Scaffold one project whose test command leaves a marker file when it runs."""
        cls.tmp = Path(tempfile.mkdtemp(prefix="efficiency-"))
        cls.root = cls.tmp / "proj"
        with mock.patch.dict(os.environ, TEST_ENV):
            scaffold_project(cls.root, "proj", stack="python")
        toml = cls.root / ".agents" / "project.toml"
        marker = cls.tmp / "tests-ran.txt"
        command = f"python3 -c \\\"open('{marker}', 'w').write('x')\\\""
        text = re.sub(r'^test = ".*"$', f'test = "{command}"', toml.read_text(encoding="utf-8"), count=1, flags=re.M)
        toml.write_text(text, encoding="utf-8")
        subprocess.run(["git", "commit", "-qam", "test: marker command", "--no-verify"], cwd=cls.root, check=True,
                       env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
                            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"})
        cls.marker = marker

    @classmethod
    def tearDownClass(cls) -> None:
        """Delete the project."""
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_release_skips_slow_tests_when_a_quick_check_fails(self) -> None:
        """T1: README is still the template's, so `finish --tag` fails before running the tests."""
        res = run(self.root, "scripts/agentctl.py", "finish", "--tag")
        out = res.stdout + res.stderr
        self.assertEqual(res.returncode, 1, out)
        self.assertFalse(self.marker.exists(), "the slow tests ran although a quick check had failed")
        self.assertIn("測試未執行", out)
        self.assertIn("README / ARCHITECTURE", out)
        self.assertNotIn("已發布並建立本機 tag", out)

    def test_output_lists_failures_and_hides_passed_and_manual_items(self) -> None:
        """T2: the default report shows ❌ lines and counts; --verbose shows every ✅ and ☐ line."""
        short = run(self.root, "scripts/agentctl.py", "finish").stdout
        full = run(self.root, "scripts/agentctl.py", "finish", "--verbose").stdout
        self.assertIn("❌", short)
        self.assertNotIn("  ✅ ", short)
        self.assertNotIn("  ☐ ", short)
        self.assertRegex(short, r"✅ \d+ 項通過")
        self.assertRegex(short, r"☐ \d+ 項請你確認")
        self.assertIn("  ✅ ", full)
        self.assertIn("  ☐ ", full)
        self.assertLess(len(short.splitlines()), len(full.splitlines()))


class InventoryMatchTest(unittest.TestCase):
    """T4: a route with path parameters counts as tested when a test calls a matching URL."""

    def test_route_parameters_match_concrete_urls(self) -> None:
        """`/{name}.js` matches `/app.js`; `/items/{item_id}` matches `/items/42`; other paths do not."""
        tests_text = 'call(app, "GET", "/app.js")\ncall(app, "GET", f"/items/{42}")\nget("/items/7/parts")'
        self.assertTrue(feature_inventory.mentioned("/{name}.js", tests_text))
        self.assertTrue(feature_inventory.mentioned("/items/{item_id}", 'get("/items/42")'))
        self.assertTrue(feature_inventory.mentioned("/items/{item_id}/parts", tests_text))
        self.assertFalse(feature_inventory.mentioned("/{name}.css", tests_text))
        self.assertFalse(feature_inventory.mentioned("/users/{user_id}", tests_text))
        self.assertTrue(feature_inventory.mentioned("greet", "client.call_tool('greet')"))


class PushWaitCiTest(unittest.TestCase):
    """T5: `agentctl commit --push --wait-ci` pushes and then waits for CI in one command."""

    def test_wait_ci_runs_after_the_push(self) -> None:
        """The CI wait runs only after a successful push and decides the exit code."""
        calls: list[str] = []
        with mock.patch.object(auto_commit, "push_with_permission", side_effect=lambda: calls.append("push")), \
                mock.patch.object(auto_commit, "wait_for_ci", side_effect=lambda: calls.append("ci") or 1):
            self.assertEqual(auto_commit.push_then_wait(wait_ci=True), 1)
            self.assertEqual(calls, ["push", "ci"])
            calls.clear()
            self.assertEqual(auto_commit.push_then_wait(wait_ci=False), 0)
            self.assertEqual(calls, ["push"])

    def test_flag_is_offered(self) -> None:
        """The flag is part of the command line (help text names it)."""
        res = run(TEMPLATE_ROOT, ".agents/bin/auto_commit.py", "--help")
        self.assertIn("--wait-ci", res.stdout)


class CiStatusTest(unittest.TestCase):
    """ISSUE-025: a CI status that cannot be read (network, TLS) is retried and never reported as a failure."""

    def test_failed_reads_are_retried_until_a_result(self) -> None:
        """Two failed reads, then a passing run: the verdict is success."""
        import ci_status  # noqa: PLC0415

        answers = iter([None, None, [{"status": "completed", "conclusion": "success"}]])
        with mock.patch.object(ci_status, "fetch_runs", lambda root, sha: next(answers)), mock.patch.object(ci_status.time, "sleep"):
            runs, state = ci_status.wait_for(Path("."), "abc", timeout=60, interval=0)
        self.assertEqual(state, "success")

    def test_unreadable_status_exits_4_not_1(self) -> None:
        """Every read fails: exit code 4 (unknown) and a message that says it is not a failure."""
        import ci_status  # noqa: PLC0415

        out = io.StringIO()
        with mock.patch.object(ci_status, "fetch_runs", lambda root, sha: None), mock.patch.object(ci_status, "head_sha", lambda root: "abc"), \
                mock.patch.object(ci_status.shutil, "which", lambda name: "/usr/bin/gh"), contextlib.redirect_stdout(out):
            code = ci_status.main([])
        self.assertEqual(code, ci_status.UNKNOWN)
        self.assertIn("不代表 CI 失敗", out.getvalue())


if __name__ == "__main__":
    unittest.main()
