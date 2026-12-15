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


if __name__ == "__main__":
    unittest.main()
