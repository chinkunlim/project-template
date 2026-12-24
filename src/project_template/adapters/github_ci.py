"""The latest GitHub Actions result of a project, read with the `gh` CLI (SPEC-022 R5).

Purpose:
    The hub's fleet view shows whether each project's CI is green. `latest()` asks `gh run list` in the
    project folder with a time limit and keeps the answer in memory for ten minutes, so opening the page
    does not wait on the network every time. Nothing is written to disk and no token is read here: `gh`
    uses its own login.
"""
from __future__ import annotations

import json
import logging
import shutil
import time
from pathlib import Path

from project_template.adapters import process

logger = logging.getLogger(__name__)

CACHE_SECONDS = 600
TIMEOUT_SECONDS = 10
_CACHE: dict[str, tuple[float, str]] = {}


def latest(project: Path, now: float | None = None) -> str:
    """The newest CI run's result for a project.

    Args:
        project: Project root (its git remote names the GitHub repository).
        now: Current time (tests pass one to check the cache).

    Returns:
        `success`, `failure`, `cancelled`, `running`, `none` (no runs) or `unknown` (no `gh`, no remote,
        not logged in, or the call timed out).
    """
    key = str(project.resolve())
    moment = time.monotonic() if now is None else now
    cached = _CACHE.get(key)
    if cached and moment - cached[0] < CACHE_SECONDS:
        return cached[1]
    result = _ask(project)
    _CACHE[key] = (moment, result)
    return result


def _ask(project: Path) -> str:
    """Call `gh run list` once.

    Args:
        project: Project root.

    Returns:
        The result word (see `latest`).
    """
    if shutil.which("gh") is None:
        return "unknown"
    argv = ["gh", "run", "list", "--limit", "1", "--json", "status,conclusion"]
    try:
        res = process.run(argv, cwd=project, capture_output=True, text=True, check=False, timeout=TIMEOUT_SECONDS)
    except (process.TimeoutExpired, OSError) as exc:
        logger.warning("gh run list failed in %s: %s", project.name, exc)
        return "unknown"
    return _result(res.stdout) if res.returncode == 0 else "unknown"


def _result(stdout: str) -> str:
    """Turn `gh run list --json status,conclusion` output into one word.

    Args:
        stdout: The JSON text.

    Returns:
        `running` for an unfinished run, its conclusion when finished, `none` without runs, `unknown` otherwise.
    """
    try:
        runs = json.loads(stdout or "[]")
    except ValueError:
        logger.warning("gh run list returned text that is not JSON")
        return "unknown"
    if not runs:
        return "none"
    run = runs[0]
    return "running" if run.get("status") != "completed" else str(run.get("conclusion") or "unknown")
