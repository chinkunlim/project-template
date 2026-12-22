#!/usr/bin/env python3
"""SPEC-014: projects with a web page stream run progress over SSE (ROADMAP R-07)."""
from __future__ import annotations

import importlib
import logging
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))

from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)
TEST_ENV = {
    "GIT_AUTHOR_NAME": "Template Test", "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Template Test", "GIT_COMMITTER_EMAIL": "test@example.com",
    "TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1",
}


def scaffold(addons: str) -> Path:
    """Create a python project with the given add-ons in a temporary folder removed at exit.

    Args:
        addons: Comma-separated add-ons, e.g. `api,web`.

    Returns:
        The project root.
    """
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name) / "sse"
    with mock.patch.dict(os.environ, TEST_ENV):
        scaffold_project(root, "sse", stack="python", addons=addons.split(","))
    scaffold.keep.append(tmp)  # type: ignore[attr-defined]
    return root


scaffold.keep = []  # type: ignore[attr-defined]


class StreamTest(unittest.TestCase):
    """R2: the event stream of the generated `run_events.py`, without a server or real time."""

    @classmethod
    def setUpClass(cls) -> None:
        """Import `run_event_stream` from a freshly generated api+web project."""
        root = scaffold("api,web")
        sys.path.insert(0, str(root / "src"))
        cls.module = importlib.import_module("sse.entrypoints.http.run_events")

    def stream(self, runs: list[dict[str, Any] | None], step: float = 1.0) -> list[str]:
        """Collect the stream for a run that returns `runs` one after another.

        Args:
            runs: What each read returns (the last one repeats).
            step: Seconds the fake clock moves per wait.

        Returns:
            The text chunks sent.
        """
        reads, now = iter(runs), [0.0]
        last: list[dict[str, Any] | None] = [None]

        def fetch(run_id: str) -> dict[str, Any] | None:
            last[0] = next(reads, last[0])
            return last[0]

        def sleep(seconds: float) -> None:
            now[0] += step

        timing = self.module.StreamTiming(sleep=sleep, interval=1.0, keepalive=15.0, clock=lambda: now[0])
        return list(self.module.run_event_stream(fetch, "r1", timing))

    def test_progress_changes_then_end(self) -> None:
        """@spec SPEC-014 S1: a repeated read sends nothing; a finished run sends `end` and stops."""
        run = {"run_id": "r1", "status": "running", "done": 1, "total": 3}
        chunks = self.stream([run, dict(run), {**run, "done": 2}, {**run, "status": "done", "done": 3}])
        kinds = [c.split("\n", 1)[0] for c in chunks]
        self.assertEqual(kinds, ["event: progress", "event: progress", "event: end"])
        self.assertIn('"done": 2', chunks[1])
        self.assertTrue(all(c.endswith("\n\n") for c in chunks))

    def test_keepalive_when_nothing_changes(self) -> None:
        """@spec SPEC-014 S2: 16 seconds without a change sends a `: keepalive` comment line."""
        run = {"run_id": "r1", "status": "running", "done": 1, "total": 3}
        chunks = self.stream([run] * 17 + [{**run, "status": "done"}])
        self.assertIn(": keepalive\n\n", chunks)

    def test_unknown_run(self) -> None:
        """@spec SPEC-014 S3: an unknown run raises RunNotFound before any event (the route answers 404)."""
        with self.assertRaises(self.module.RunNotFound):
            self.stream([None])


class ScaffoldTest(unittest.TestCase):
    """R1, R3, R4, R5: which projects get the files, and that they pass the project's own check."""

    def test_api_and_web_project_gets_the_stream(self) -> None:
        """@spec SPEC-014 S4: run_events.py, web/runs.js and the router in create_app(); the project's check passes."""
        root = scaffold("api,web")
        app = (root / "src" / "sse" / "entrypoints" / "http" / "app.py").read_text(encoding="utf-8")
        self.assertIn("app.include_router(build_run_events_router(config))", app)
        self.assertTrue((root / "src" / "sse" / "entrypoints" / "http" / "run_events.py").is_file())
        runs_js = (root / "web" / "runs.js").read_text(encoding="utf-8")
        self.assertIn("export function watchRun", runs_js)
        self.assertIn("new EventSource", runs_js)
        res = subprocess.run([sys.executable, "scripts/agentctl.py", "check"], cwd=root, capture_output=True, text=True,
                             check=False, env={**os.environ, **TEST_ENV})
        self.assertEqual(res.returncode, 0, res.stdout[-3000:] + res.stderr[-1000:])

    def test_api_without_web_gets_nothing(self) -> None:
        """@spec SPEC-014 S5: an api-only project has neither run_events.py nor web/runs.js."""
        root = scaffold("api")
        self.assertFalse((root / "src" / "sse" / "entrypoints" / "http" / "run_events.py").exists())
        self.assertFalse((root / "web" / "runs.js").exists())


if __name__ == "__main__":
    unittest.main()
