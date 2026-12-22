"""Server-sent events for the hub's background job (SPEC-016, ROADMAP R-23).

Purpose:
    The hub page used to poll `GET /api/job` every 0.7 s and download up to 400 log lines each time.
    `job_event_stream()` sends the whole job once, then only the new output lines, and `end` when
    the job stops running, so `GET /api/job/events` can stream it. The current job is read through
    a function and time is injected, so tests need neither a server nor real time.
"""
from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from project_template.services.template_service import Job, job_view

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StreamTiming:
    """How the stream waits.

    Attributes:
        sleep: Waits the given seconds (`time.sleep` in the server).
        interval: Seconds between two reads of the job.
        keepalive: Seconds without output after which a `: keepalive` line is sent.
        clock: Monotonic clock in seconds.
    """

    sleep: Callable[[float], None] = time.sleep
    interval: float = 0.5
    keepalive: float = 15.0
    clock: Callable[[], float] = time.monotonic


def _event(kind: str, data: object) -> str:
    """Format one server-sent event.

    Args:
        kind: Event name (`job`, `lines` or `end`).
        data: JSON-serializable payload.

    Returns:
        The event text, ending with a blank line.
    """
    return f"event: {kind}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"


def job_event_stream(current: Callable[[], Job | None], timing: StreamTiming) -> Iterator[str]:
    """Stream the current job: full state once, then new lines, then `end`.

    Args:
        current: Returns the current or last job (None before the first job).
        timing: Waiting and clock settings.

    Yields:
        Event texts; a different job id sends that job's full state again.
    """
    seen_id, seen_lines, quiet_since = -1, 0, timing.clock()
    while True:
        job = current()
        if job is None or job.state != "running":
            yield _event("end", job_view(job))
            logger.info("job stream ended id=%s", job.id if job else None)
            return
        if job.id != seen_id:
            seen_id, seen_lines, quiet_since = job.id, len(job.log), timing.clock()
            yield _event("job", job_view(job))
        elif len(job.log) > seen_lines:
            new, seen_lines, quiet_since = job.log[seen_lines:], len(job.log), timing.clock()
            yield _event("lines", {"id": job.id, "state": job.state, "lines": new})
        elif timing.clock() - quiet_since >= timing.keepalive:
            quiet_since = timing.clock()
            yield ": keepalive\n\n"
        timing.sleep(timing.interval)
