#!/usr/bin/env python3
"""SPEC-016: the template hub streams its long job's progress over SSE (ROADMAP R-23)."""
from __future__ import annotations

import copy
import logging
import sys
import unittest
from pathlib import Path
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))

from project_template.services import job_events  # noqa: E402
from project_template.services import template_service as ts  # noqa: E402

logger = logging.getLogger(__name__)


def stream(jobs: list[ts.Job | None], step: float = 1.0) -> list[str]:
    """Collect the stream while the current job goes through `jobs` (the last one repeats).

    Args:
        jobs: What each read of the current job returns.
        step: Seconds the fake clock moves per wait.

    Returns:
        The text chunks sent.
    """
    reads, now = iter(jobs), [0.0]
    last: list[ts.Job | None] = [None]

    def current() -> ts.Job | None:
        last[0] = next(reads, last[0])
        return last[0]

    def sleep(seconds: float) -> None:
        now[0] += step

    timing = job_events.StreamTiming(sleep=sleep, interval=0.5, keepalive=15.0, clock=lambda: now[0])
    return list(job_events.job_event_stream(current, timing))


def job(job_id: int, lines: list[str], state: str = "running") -> ts.Job:
    """A job snapshot.

    Args:
        job_id: Job number.
        lines: Its output so far.
        state: `running`, `done` or `failed`.

    Returns:
        A separate Job object (later snapshots do not change earlier ones).
    """
    return ts.Job(job_id, f"job {job_id}", [], state=state, log=copy.copy(lines))


class StreamTest(unittest.TestCase):
    """R1, R2."""

    def test_full_then_new_lines_then_end(self) -> None:
        """@spec SPEC-016 S1: `job` once, `lines` with only the new lines, nothing when unchanged, `end` last."""
        chunks = stream([job(1, ["$ a"]), job(1, ["$ a", "one"]), job(1, ["$ a", "one"]),
                         job(1, ["$ a", "one", "two"]), job(1, ["$ a", "one", "two"], "done")])
        self.assertEqual([c.split("\n", 1)[0] for c in chunks], ["event: job", "event: lines", "event: lines", "event: end"])
        self.assertIn('"lines": ["one"]', chunks[1])
        self.assertIn('"lines": ["two"]', chunks[2])
        self.assertIn('"state": "done"', chunks[3])

    def test_no_job(self) -> None:
        """@spec SPEC-016 S2: without any job the stream sends one `end` with null data."""
        self.assertEqual(stream([None]), ["event: end\ndata: null\n\n"])

    def test_keepalive_and_new_job(self) -> None:
        """@spec SPEC-016 S3: 16 quiet seconds send a keepalive; a different job id sends its full `job` again."""
        quiet = [job(1, ["$ a"])] * 18
        chunks = stream([*quiet, job(2, ["$ b"]), job(2, ["$ b"], "done")])
        self.assertIn(": keepalive\n\n", chunks)
        self.assertEqual([c.split("\n", 1)[0] for c in chunks if c.startswith("event")][-2:], ["event: job", "event: end"])
        self.assertIn('"id": 2', [c for c in chunks if c.startswith("event: job")][-1])


class RouteTest(unittest.TestCase):
    """R3, R4."""

    def test_route_and_page(self) -> None:
        """@spec SPEC-016 S4: /api/job/events answers text/event-stream; jobs.js subscribes and falls back to polling."""
        from fastapi.testclient import TestClient

        from project_template.entrypoints.web_ui import create_app

        with mock.patch.object(ts.RUNNER, "current", None):
            client = TestClient(create_app(), base_url="http://127.0.0.1:8766")
            with client.stream("GET", "/api/job/events") as res:
                self.assertEqual(res.status_code, 200)
                self.assertTrue(res.headers["content-type"].startswith("text/event-stream"))
                self.assertEqual(res.read().decode(), "event: end\ndata: null\n\n")
        page = (TEMPLATE_ROOT / "src" / "project_template" / "entrypoints" / "web" / "jobs.js").read_text(encoding="utf-8")
        self.assertIn('new EventSource("/api/job/events")', page)
        self.assertIn("poll()", page.split('addEventListener("error"', 1)[1])


if __name__ == "__main__":
    unittest.main()
