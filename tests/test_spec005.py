#!/usr/bin/env python3
"""Tests for SPEC-005: shared atomic writes, locks and run status."""

from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))

from project_template.adapters.storage import fileio  # noqa: E402

logger = logging.getLogger(__name__)

WRITER = """
import sys
sys.path.insert(0, {src!r})
from pathlib import Path
from project_template.adapters.storage.fileio import atomic_write, file_lock
target, tag = Path(sys.argv[1]), sys.argv[2]
for i in range(200):
    with file_lock(target, timeout=30):
        atomic_write(target, (f"{{tag}}-{{i}}\\n") * 50)
"""


class Case(unittest.TestCase):
    """A temporary folder per test."""

    def setUp(self) -> None:
        """Create the folder."""
        self.tmp = Path(tempfile.mkdtemp(prefix="spec005-"))

    def tearDown(self) -> None:
        """Delete it."""
        shutil.rmtree(self.tmp, ignore_errors=True)


class AtomicWriteTest(Case):
    """Phase 1: R1 and R1.3."""

    def test_two_processes_never_mix_or_truncate(self) -> None:
        """@spec SPEC-005 S1: two processes writing 200 times each leave only whole versions and no temp files."""
        target = self.tmp / "state.txt"
        atomic_write_text = "start\n" * 50
        fileio.atomic_write(target, atomic_write_text)
        script = self.tmp / "writer.py"
        script.write_text(WRITER.format(src=str(TEMPLATE_ROOT / "src")), encoding="utf-8")
        procs = [subprocess.Popen([sys.executable, str(script), str(target), tag]) for tag in ("a", "b")]
        reads = 0
        while any(p.poll() is None for p in procs):
            lines = target.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 50, "never truncated")
            self.assertEqual(len(set(lines)), 1, "never a mix of two versions")
            reads += 1
        self.assertEqual([p.returncode for p in procs], [0, 0])
        self.assertGreater(reads, 0)
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir() if p.name.endswith(".tmp")), [])

    def test_failure_keeps_the_original(self) -> None:
        """@spec SPEC-005 S2: an exception while writing leaves the original and no temp file."""
        target = self.tmp / "config.json"
        target.write_text('{"ok": true}\n', encoding="utf-8")

        class Boom:
            """Data that fails while being encoded."""

            def encode(self, encoding: str) -> bytes:
                """Fail.

                Args:
                    encoding: Ignored.

                Returns:
                    Never returns.
                """
                raise RuntimeError("boom")

        with self.assertRaises(RuntimeError):
            fileio.atomic_write(target, Boom())  # type: ignore[arg-type]
        self.assertEqual(target.read_text(encoding="utf-8"), '{"ok": true}\n')
        self.assertEqual([p.name for p in self.tmp.iterdir()], ["config.json"])

    def test_permissions_are_kept(self) -> None:
        """A private file (600) stays private after an atomic write."""
        target = self.tmp / "secret.txt"
        target.write_text("a", encoding="utf-8")
        os.chmod(target, 0o600)
        fileio.atomic_write(target, "b")
        self.assertEqual(target.stat().st_mode & 0o777, 0o600)


class LockTest(Case):
    """Phase 1: R1.1 and R1.2."""

    def test_lock_times_out_with_the_holder(self) -> None:
        """@spec SPEC-005 S3: waiting past the timeout raises an error naming the holder's PID and time."""
        target = self.tmp / "data.json"
        with fileio.file_lock(target, timeout=5):
            started = time.monotonic()
            with self.assertRaises(fileio.LockTimeout) as ctx:
                with fileio.file_lock(target, timeout=0.3):
                    pass
            self.assertLess(time.monotonic() - started, 3)
        self.assertIn(str(os.getpid()), str(ctx.exception))
        self.assertIn("秒", str(ctx.exception))

    def test_stale_lock_is_taken_over(self) -> None:
        """@spec SPEC-005 S4: a lock file left by a process that no longer exists is taken over with a warning."""
        target = self.tmp / "data.json"
        lock = fileio.lock_path(target)
        lock.write_text(json.dumps({"pid": 999999, "since": time.time() - 60}), encoding="utf-8")
        with self.assertLogs("project_template.adapters.storage.fileio", level="WARNING") as logs:
            with fileio.file_lock(target, timeout=1):
                pass
        self.assertIn("999999", "\n".join(logs.output))

    def test_run_lock_allows_one_run(self) -> None:
        """@spec SPEC-005 S5: a second run of the same job fails at once, saying who runs it and for how long."""
        with fileio.RunLock("nightly-import", self.tmp):
            started = time.monotonic()
            with self.assertRaises(fileio.AlreadyRunning) as ctx:
                with fileio.RunLock("nightly-import", self.tmp):
                    pass
            self.assertLess(time.monotonic() - started, 1)
        self.assertIn("nightly-import", str(ctx.exception))
        self.assertIn(str(os.getpid()), str(ctx.exception))
        with fileio.RunLock("nightly-import", self.tmp):
            pass  # released after the first run ended


class ScaffoldStorageTest(Case):
    """Phase 1: R1.3 (new projects get the tools; old ones only get a hint)."""

    def setUp(self) -> None:
        """Scaffold one Python project."""
        super().setUp()
        from project_template.services.scaffold import scaffold_project

        self.root = self.tmp / "store"
        scaffold_project(self.root, "store", stack="python")
        self.storage = self.root / "src" / "store" / "adapters" / "storage"

    def test_new_project_has_the_tools_and_their_tests_pass(self) -> None:
        """The project gets fileio.py and run_status.py with a version marker, and its own tests pass."""
        from project_template.config.framework import FRAMEWORK_VERSION

        for name in ("fileio.py", "run_status.py"):
            text = (self.storage / name).read_text(encoding="utf-8")
            self.assertIn(f"# generated-by: project-template {FRAMEWORK_VERSION}", text)
        self.assertTrue((self.root / "tests" / "test_storage.py").is_file())
        env = {**os.environ, "PYTHONPATH": str(self.root / "src")}
        res = subprocess.run([sys.executable, "-m", "unittest", "tests.test_storage"], cwd=self.root,
                             capture_output=True, text=True, env=env)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_update_only_hints_at_a_newer_version(self) -> None:
        """An older generated copy is never overwritten; update prints a hint with the diff command."""
        sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))
        import update_framework

        target = self.storage / "fileio.py"
        old = target.read_text(encoding="utf-8").replace("# generated-by: project-template ", "# generated-by: project-template 0.0.1 #", 1)
        target.write_text(old + "\n# project tweak\n", encoding="utf-8")
        hints = update_framework.storage_hints(self.root, TEMPLATE_ROOT)
        self.assertEqual(len(hints), 1)
        self.assertIn("fileio.py", hints[0])
        self.assertIn("diff", hints[0])
        self.assertIn("# project tweak", target.read_text(encoding="utf-8"))
        self.assertEqual(update_framework.storage_hints(self.root / "nothing", TEMPLATE_ROOT), [])
        fresh = self.storage / "run_status.py"
        same_content = fresh.read_text(encoding="utf-8").replace("# generated-by: project-template ", "# generated-by: project-template 0.0.1 #", 1)
        fresh.write_text(same_content, encoding="utf-8")
        self.assertEqual(len(update_framework.storage_hints(self.root, TEMPLATE_ROOT)), 1, "identical content: no hint")


class DirectWriteGuardTest(Case):
    """Phase 1: R1.5."""

    def test_services_writing_files_directly_get_a_warning(self) -> None:
        """@spec SPEC-005 S8: a direct write in `services` is a warning (not blocking) pointing to atomic_write."""
        sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "skills" / "code-review-guard" / "scripts"))
        sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
        import project_config
        import review_guard

        config = project_config.load_config(TEMPLATE_ROOT)
        code = ('"""Doc."""\n\nimport logging\nfrom pathlib import Path\n\nlogger = logging.getLogger(__name__)\n\n\n'
                'def save(path: Path) -> None:\n    """Save.\n\n    Args:\n        path: Target.\n    """\n'
                '    path.write_text("x")\n    with open(path, "w") as fh:\n        fh.write("y")\n'
                '    with open(path, "a") as fh:\n        fh.write("log")\n')
        found = [i for i in review_guard.audit_python_file(code, "src/pkg/services/save.py", "services", config)
                 if "[AtomicWrite]" in i["msg"]]
        self.assertEqual(len(found), 2, found)
        self.assertTrue(all(i["severity"] == "IMPORTANT" for i in found))
        self.assertIn("atomic_write", found[0]["msg"])
        in_adapter = review_guard.audit_python_file(code, "src/pkg/adapters/storage/x.py", "adapters", config)
        self.assertFalse(any("[AtomicWrite]" in i["msg"] for i in in_adapter))


class FakeClock:
    """A clock the test moves by hand (no sleeps, no timing luck)."""

    def __init__(self, now: float = 1_000_000.0) -> None:
        """Start at a fixed time.

        Args:
            now: Starting time in seconds.
        """
        self.now = now

    def __call__(self) -> float:
        """Current fake time.

        Returns:
            Seconds.
        """
        return self.now


class RunStatusTest(Case):
    """Phase 2: R2, R2.1 and R2.2."""

    def setUp(self) -> None:
        """A database and a log folder in the temporary DATA_DIR."""
        super().setUp()
        from project_template.adapters.storage import run_status

        sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))
        import runs_cmd

        self.rs, self.cmd = run_status, runs_cmd
        self.db, self.logs = self.tmp / "runs" / "runs.db", self.tmp / "logs"
        self.logs.mkdir()
        self.clock = FakeClock()

    def test_silent_run_is_marked_stuck(self) -> None:
        """@spec SPEC-005 S6: no heartbeat past max(3 x interval, 2 x expected) marks the run as possibly stuck."""
        run = self.rs.start_run(self.db, self.rs.RunPlan("import", total=10, expected_seconds=60, interval_seconds=5), clock=self.clock)
        (self.logs / "app.log").write_text(f"10:00 INFO run={run.run_id} step one\n10:01 INFO run=other noise\n",
                                          encoding="utf-8")
        self.clock.now += 119
        self.assertFalse(self.rs.list_runs(self.db, now=self.clock())[0]["stuck"])
        self.clock.now += 2  # 121 s > max(15, 120)
        rows = self.rs.list_runs(self.db, now=self.clock())
        self.assertTrue(rows[0]["stuck"])
        out = self.cmd.render(rows, self.logs, tail=3)
        self.assertIn("可能卡住", out)
        self.assertIn("step one", out)
        self.assertNotIn("noise", out)

    def test_one_run_as_json_with_log_tail(self) -> None:
        """@spec SPEC-005 S7: one run's phase, progress, heartbeat and last log lines come out as JSON."""
        run = self.rs.start_run(self.db, self.rs.RunPlan("import", total=3, interval_seconds=5), clock=self.clock)
        lines = []
        for n, phase in enumerate(("download", "parse", "save"), 1):
            self.clock.now += 1
            fake = "abcd1234" + "secret"  # built at runtime: a sample, not a credential (.gitleaksignore)
            run.step(phase, n=n, message=f"{phase} token={fake}")
            lines.append(f"INFO run={run.run_id} {phase}")
        (self.logs / "app.log").write_text("\n".join(lines * 3) + "\n", encoding="utf-8")
        data = json.loads(self.cmd.render_json(self.rs.get_run(self.db, run.run_id, now=self.clock()), self.logs, tail=5))
        self.assertEqual((data["phase"], data["progress"], data["total"]), ("save", 3, 3))
        self.assertEqual(data["heartbeat_at"], self.clock.now)
        self.assertEqual(len(data["log"]), 5)
        self.assertNotIn("abcd1234" + "secret", data["message"], "secrets are masked (RULE-CODE-075)")
        run.finish(ok=True)
        self.assertEqual(self.rs.get_run(self.db, run.run_id, now=self.clock())["status"], "done")

    def test_unknown_schema_is_a_hint_not_an_error(self) -> None:
        """A database whose schema the framework does not know gives a hint (PLAN-002 conflict 3)."""
        self.rs.start_run(self.db, self.rs.RunPlan("import"), clock=self.clock)
        import sqlite3

        with sqlite3.connect(self.db) as conn:
            conn.execute("UPDATE meta SET value = '99' WHERE key = 'schema_version'")
        code, text = self.cmd.load(self.db)
        self.assertEqual(code, 0)
        self.assertIn("schema_version 99", text)


if __name__ == "__main__":
    unittest.main()
