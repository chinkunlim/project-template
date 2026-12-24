#!/usr/bin/env python3
"""Background jobs can be cancelled and a hung step is stopped by a time limit (third review, reliability)."""

from __future__ import annotations

import logging
import sys
import tempfile
import time
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))

from project_template.services.template_service import JobRunner, wait_for  # noqa: E402

logger = logging.getLogger(__name__)
SLEEP = [sys.executable, "-c", "import time; time.sleep(60)"]


class JobControlTest(unittest.TestCase):
    """Cancel and time limit."""

    def test_cancel_stops_a_running_job(self) -> None:
        """cancel() ends the running step at once and marks the job cancelled; a new job can start."""
        runner = JobRunner()
        with tempfile.TemporaryDirectory() as tmp:
            job = runner.start("sleep", [(SLEEP, Path(tmp)), (SLEEP, Path(tmp))])
            time.sleep(0.5)
            self.assertIs(runner.cancel(), job)
            wait_for(job, timeout=10)
            self.assertEqual(job.state, "cancelled")
            self.assertEqual(len([line for line in job.log if line.startswith("$")]), 1)  # the second step never ran
            runner.start("next", [([sys.executable, "-c", "print('ok')"], Path(tmp))])

    def test_cancel_without_a_job_returns_none(self) -> None:
        """Nothing running: cancel() does nothing."""
        self.assertIsNone(JobRunner().cancel())

    def test_step_time_limit(self) -> None:
        """A step that runs past the limit is stopped and the job fails with a clear message."""
        runner = JobRunner(step_timeout=1)
        with tempfile.TemporaryDirectory() as tmp:
            job = wait_for(runner.start("hang", [(SLEEP, Path(tmp))]), timeout=15)
        self.assertEqual(job.state, "failed")
        self.assertTrue(any("超過 1 秒" in line for line in job.log), job.log)


if __name__ == "__main__":
    unittest.main()
