"""Template text of the run-progress stream for projects with both `api` and `web` (SPEC-014, ROADMAP R-07).

Purpose:
    `entrypoints/http/run_events.py` serves one run of `DATA_DIR/runs/runs.db` (SPEC-005) as JSON and
    as a server-sent event stream; `web/runs.js` subscribes to it with `EventSource`.
    `web_api_pack.scaffold_web_api_tools()` writes both files and adds the router to `create_app()`.
    Kept apart from `web_api_pack.py` to keep both files small.
"""

RUN_EVENTS_PY = '''"""Run progress for the web page: one run as JSON and as a server-sent event stream (SPEC-014).

Reads `DATA_DIR/runs/runs.db` (SPEC-005) only; starting a run is the project's own route.
`run_event_stream()` holds the stream logic so tests need neither a server nor real time.
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from __PKG__.adapters.storage import run_status
from __PKG__.config.settings import AppConfig

logger = logging.getLogger(__name__)
Fetch = Callable[[str], "dict[str, Any] | None"]


class RunNotFound(LookupError):
    """The run id is not in the runs database."""


@dataclass(frozen=True)
class StreamTiming:
    """How the stream waits.

    Attributes:
        sleep: Waits the given seconds (`time.sleep` in the server).
        interval: Seconds between two reads of the run.
        keepalive: Seconds without output after which a `: keepalive` line is sent.
        clock: Monotonic clock in seconds.
    """

    sleep: Callable[[float], None] = time.sleep
    interval: float = 1.0
    keepalive: float = 15.0
    clock: Callable[[], float] = time.monotonic


def _event(kind: str, run: dict[str, Any]) -> str:
    """Format one server-sent event.

    Args:
        kind: Event name (`progress` or `end`).
        run: The run record.

    Returns:
        The event text, ending with a blank line.
    """
    return f"event: {kind}\\ndata: {json.dumps(run, ensure_ascii=False, default=str)}\\n\\n"


def run_event_stream(fetch: Fetch, run_id: str, timing: StreamTiming) -> Iterator[str]:
    """Check that the run exists, then stream its changes until it stops running.

    Args:
        fetch: Reads a run by id (None when it does not exist).
        run_id: The run to follow.
        timing: Waiting and clock settings.

    Returns:
        Iterator of event texts: `progress` on each change, `: keepalive` when quiet, `end` last.

    Raises:
        RunNotFound: When the run does not exist (checked before the stream starts).
    """
    first = fetch(run_id)
    if first is None:
        raise RunNotFound(run_id)
    return _follow(fetch, run_id, first, timing)


def _follow(fetch: Fetch, run_id: str, run: dict[str, Any] | None, timing: StreamTiming) -> Iterator[str]:
    """Yield the events of one run (see `run_event_stream`).

    Args:
        fetch: Reads a run by id.
        run_id: The run to follow.
        run: The run as first read.
        timing: Waiting and clock settings.

    Yields:
        Event texts.
    """
    last: dict[str, Any] | None = None
    quiet_since = timing.clock()
    while run is not None:
        if run.get("status") != "running":
            yield _event("end", run)
            return
        if run != last:
            last, quiet_since = run, timing.clock()
            yield _event("progress", run)
        elif timing.clock() - quiet_since >= timing.keepalive:
            quiet_since = timing.clock()
            yield ": keepalive\\n\\n"
        timing.sleep(timing.interval)
        run = fetch(run_id)
    logger.warning("run disappeared while streaming run_id=%s", run_id)


def make_fetch(config: AppConfig) -> Fetch:
    """Build the run reader the routes share.

    Args:
        config: Settings; `config.runs_db` is `DATA_DIR/runs/runs.db`.

    Returns:
        A function that reads one run, or None when it (or the database) does not exist.
    """

    def fetch(run_id: str) -> dict[str, Any] | None:
        """Read one run with its `stuck` flag.

        Args:
            run_id: Run id.

        Returns:
            The run record, or None.
        """
        return run_status.get_run(config.runs_db, run_id) if config.runs_db.exists() else None

    return fetch


def build_run_events_router(config: AppConfig) -> APIRouter:
    """Create the read-only run progress routes.

    Args:
        config: Settings; `config.runs_db` is `DATA_DIR/runs/runs.db`.

    Returns:
        Router with `GET /api/runs/{run_id}` and `GET /api/runs/{run_id}/events`.
    """
    router = APIRouter(prefix="/api/runs", tags=["runs"])
    fetch = make_fetch(config)

    @router.get("/{run_id}")
    def get_run(run_id: str) -> dict[str, Any]:
        """One run with its progress and stuck flag.

        Args:
            run_id: Run id.

        Returns:
            The run record.

        Raises:
            HTTPException: 404 when the run does not exist.
        """
        run = fetch(run_id)
        if run is None:
            raise HTTPException(status_code=404, detail="run not found")
        return run

    route = events_route(fetch)
    router.add_api_route("/{run_id}/events", route, methods=["GET"], response_class=StreamingResponse)
    return router


def events_route(fetch: Fetch) -> Callable[[str], StreamingResponse]:
    """Build the route that streams one run's progress.

    Args:
        fetch: Reads a run by id.

    Returns:
        The route function.
    """

    def run_events(run_id: str) -> StreamingResponse:
        """Stream the run's progress as server-sent events until it stops running.

        Args:
            run_id: Run id.

        Returns:
            A `text/event-stream` response.

        Raises:
            HTTPException: 404 when the run does not exist (checked before the stream opens).
        """
        try:
            events = run_event_stream(fetch, run_id, StreamTiming())
        except RunNotFound as exc:
            logger.info("run events for unknown run_id=%s", run_id)
            raise HTTPException(status_code=404, detail="run not found") from exc
        logger.info("run events start run_id=%s", run_id)
        headers = {"Cache-Control": "no-cache"}
        return StreamingResponse(events, media_type="text/event-stream", headers=headers)

    return run_events
'''

RUNS_JS = '''// @ts-check
/**
 * @file Follow one long-running job's progress with server-sent events (SPEC-014).
 */
import { createLogger } from "./logger.js";

const logger = createLogger("runs");

/**
 * Subscribe to `/api/runs/{runId}/events` until the run ends or the connection fails.
 * @param {string} runId Run id returned by the route that started the job.
 * @param {(run: Record<string, unknown>) => void} onProgress Called with the run on every change.
 * @param {(run: Record<string, unknown> | null) => void} onEnd Called once: the final run, or null on a connection error.
 * @returns {() => void} Stops following early.
 */
export function watchRun(runId, onProgress, onEnd) {
  const source = new EventSource(`/api/runs/${encodeURIComponent(runId)}/events`);
  let finished = false;
  /**
   * Close the stream and report the end once.
   * @param {Record<string, unknown> | null} run The final run, or null when the stream failed or was stopped.
   * @returns {void}
   */
  function finish(run) {
    if (finished) return;
    finished = true;
    source.close();
    onEnd(run);
  }
  source.addEventListener("progress", (event) => onProgress(JSON.parse(/** @type {MessageEvent} */ (event).data)));
  source.addEventListener("end", (event) => finish(JSON.parse(/** @type {MessageEvent} */ (event).data)));
  source.addEventListener("error", () => {
    logger.warn("run stream closed", { runId });
    finish(null);
  });
  return () => finish(null);
}
'''
