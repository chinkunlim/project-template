"""Progress, heartbeat and stuck detection for long jobs (SPEC-005 R2, RULE-CODE-070, RULE-CODE-072).

Each run gets a `run_id` (the same id the logs carry) and a row in `DATA_DIR/runs/runs.db`:
phase, progress n/total, a one-line message, the last heartbeat and the expected duration. A run
with no heartbeat for `max(3 x interval, 2 x expected_seconds)` is "possibly stuck".
`agentctl runs` reads the same database; the `schema_version` row tells it whether it understands it.

Example:
    plan = RunPlan("nightly-import", total=120, expected_seconds=1800)
    run = start_run(data_dir / "runs" / "runs.db", plan)
    run.step("download", n=1, message="第 1 份")
    run.finish(ok=True)

Standard library only (sqlite3, WAL mode).
"""

from __future__ import annotations

import logging
import re
import sqlite3
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

SCHEMA_VERSION = 1
Clock = Callable[[], float]
_LONG_TOKEN_RE = re.compile(r"\b[A-Za-z0-9_\-]{32,}\b")
# Same rules as `.agents/lib/redaction.py` (ISSUE-067), written out here:
# this file is copied into every project
_TOKENS_RE = re.compile(
    r"AIza[0-9A-Za-z_-]{20,}|[0-9]{8,10}:AA[0-9A-Za-z_-]{30,}"
    r"|gh[opsu]_[0-9A-Za-z]{20,}|github_pat_[0-9A-Za-z_]{20,}"
    r"|(?<![A-Za-z0-9])sk-(?:ant-|proj-)?[0-9A-Za-z_-]{20,}"
    r"|(?:AKIA|ASIA)[0-9A-Z]{16}|xox[abposr]-[0-9A-Za-z-]{10,}"
)
_BEARER_RE = re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]{8,}")
_ASSIGNED_RE = re.compile(r"(?i)\b((?:api[_-]?key|token|key|secret|password|passwd|pwd|auth)\s*[=:]\s*)(\S+)")
_URL_USERINFO_RE = re.compile(r"(?i)\b([a-z][a-z0-9+.-]*://)[^/\s:@]+:[^/\s@]+@")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY, name TEXT NOT NULL, status TEXT NOT NULL, phase TEXT NOT NULL DEFAULT '',
    progress INTEGER, total INTEGER, message TEXT NOT NULL DEFAULT '',
    started_at REAL NOT NULL, heartbeat_at REAL NOT NULL, ended_at REAL,
    expected_seconds REAL, interval_seconds REAL NOT NULL
);
"""
COLUMNS = (
    "run_id",
    "name",
    "status",
    "phase",
    "progress",
    "total",
    "message",
    "started_at",
    "heartbeat_at",
    "ended_at",
    "expected_seconds",
    "interval_seconds",
)


def _mask_assigned(match: re.Match[str]) -> str:
    """Mask the value of a `key=value` secret, leaving `Authorization: Bearer` to the Bearer rule.

    Args:
        match: A `_ASSIGNED_RE` match.

    Returns:
        The replacement text.
    """
    return match.group(0) if match.group(2).lower().startswith("bearer") else match.group(1) + "***"


def redact(text: str) -> str:
    """Mask things that look like secrets before they are stored (RULE-CODE-075).

    Args:
        text: A message meant for people.

    Returns:
        The message with token formats, Bearer tokens, `key=value` secrets, URL passwords, e-mail
        addresses and any other 32+ character token masked (ISSUE-067).
    """
    text = _URL_USERINFO_RE.sub(r"\1***@", text)
    text = _BEARER_RE.sub(r"\1***", _TOKENS_RE.sub("***", text))
    text = _ASSIGNED_RE.sub(_mask_assigned, text)
    return _LONG_TOKEN_RE.sub("***", _EMAIL_RE.sub("[EMAIL]", text))


def connect(db: Path) -> sqlite3.Connection:
    """Open (and create) the runs database.

    Args:
        db: `DATA_DIR/runs/runs.db`.

    Returns:
        A connection with rows as dicts-by-name.
    """
    db.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(_SCHEMA)
    version = (str(SCHEMA_VERSION),)
    conn.execute("INSERT OR IGNORE INTO meta (key, value) VALUES ('schema_version', ?)", version)
    return conn


def stuck_after(row: dict[str, Any]) -> float:
    """Seconds without a heartbeat after which a run counts as possibly stuck (RULE-CODE-072).

    Args:
        row: A run row.

    Returns:
        `max(3 x interval, 2 x expected_seconds)`.
    """
    return max(3 * float(row["interval_seconds"]), 2 * float(row["expected_seconds"] or 0))


@dataclass
class Run:
    """One run of a job; every method also refreshes the heartbeat."""

    db: Path
    run_id: str
    clock: Clock

    def _update(self, **fields: Any) -> None:
        """Write fields and the heartbeat.

        Args:
            **fields: Column values.
        """
        fields["heartbeat_at"] = self.clock()
        names = ", ".join(f"{k} = ?" for k in fields)
        with connect(self.db) as conn:
            conn.execute(f"UPDATE runs SET {names} WHERE run_id = ?", (*fields.values(), self.run_id))  # noqa: S608  # guard: allow[UnsafeExec] 欄位名稱是程式內固定的，值用 ? 參數

    def step(self, phase: str, n: int | None = None, message: str = "") -> None:
        """Record the current step.

        Args:
            phase: Step name, e.g. `download`.
            n: Items done so far (progress n/total).
            message: One sentence for people (secrets are masked).
        """
        fields: dict[str, Any] = {"phase": phase, "message": redact(message)}
        if n is not None:
            fields["progress"] = n
        self._update(**fields)
        logger.info("run step run=%s phase=%s progress=%s", self.run_id, phase, n)

    def beat(self) -> None:
        """Say "still alive" without changing the step."""
        self._update()

    def finish(self, ok: bool = True, message: str = "") -> None:
        """Mark the run as done or failed.

        Args:
            ok: Whether it succeeded.
            message: Closing sentence (secrets are masked).
        """
        status = "done" if ok else "failed"
        self._update(status=status, ended_at=self.clock(), message=redact(message))
        logger.info("run end run=%s status=%s", self.run_id, status)


@dataclass(frozen=True)
class RunPlan:
    """What a job promises about itself.

    Attributes:
        name: Job name.
        total: Number of items, when known.
        expected_seconds: Normal duration, used by stuck detection.
        interval_seconds: How often the job promises a heartbeat.
    """

    name: str
    total: int | None = None
    expected_seconds: float | None = None
    interval_seconds: float = 5.0


_INSERT = (
    "INSERT INTO runs (run_id, name, status, progress, total, started_at, heartbeat_at,"
    " expected_seconds, interval_seconds) VALUES (?, ?, 'running', 0, ?, ?, ?, ?, ?)"
)


def start_run(db: Path, plan: RunPlan, clock: Clock = time.time) -> Run:
    """Register a new run.

    Args:
        db: `DATA_DIR/runs/runs.db`.
        plan: Job name, total, expected duration and heartbeat interval.
        clock: Time source (tests pass a fake clock).

    Returns:
        The run, with a new `run_id`.
    """
    run_id, now = uuid.uuid4().hex[:8], clock()
    values = (run_id, plan.name, plan.total, now, now, plan.expected_seconds, plan.interval_seconds)
    with connect(db) as conn:
        conn.execute(_INSERT, values)
    logger.info("run start run=%s name=%s total=%s", run_id, plan.name, plan.total)
    return Run(db, run_id, clock)


def _with_state(row: sqlite3.Row, now: float) -> dict[str, Any]:
    """A row as a dict plus the `stuck` flag.

    Args:
        row: Database row.
        now: Current time.

    Returns:
        The run with `stuck`.
    """
    data = {k: row[k] for k in COLUMNS}
    data["stuck"] = data["status"] == "running" and now - float(data["heartbeat_at"]) > stuck_after(data)
    return data


def list_runs(db: Path, limit: int = 20, now: float | None = None) -> list[dict[str, Any]]:
    """Most recent runs first.

    Args:
        db: `DATA_DIR/runs/runs.db`.
        limit: How many.
        now: Current time (default: the real clock).

    Returns:
        Run dicts with `stuck`.
    """
    current = time.time() if now is None else now
    with connect(db) as conn:
        rows = conn.execute("SELECT * FROM runs ORDER BY started_at DESC LIMIT ?", (limit,)).fetchall()
    return [_with_state(r, current) for r in rows]


def get_run(db: Path, run_id: str, now: float | None = None) -> dict[str, Any] | None:
    """One run.

    Args:
        db: `DATA_DIR/runs/runs.db`.
        run_id: The run's id.
        now: Current time (default: the real clock).

    Returns:
        The run dict with `stuck`, or None.
    """
    with connect(db) as conn:
        row = conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
    return _with_state(row, time.time() if now is None else now) if row else None
