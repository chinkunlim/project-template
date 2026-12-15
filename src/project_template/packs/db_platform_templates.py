"""Templates for the data platform tables and job queue of `--with db` projects (SPEC-003 R5.2, R5.3).

Purpose:
    UTC timestamp type, platform tables (idempotency keys, preferences, jobs) with their migration,
    the job queue with retries and cooldown, and retention. `__PKG__` is replaced with the package name.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

TYPES_PY = '''"""Column types: timestamps are always stored and returned as timezone-aware UTC (SPEC-003 R5.2)."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, cast

from sqlalchemy import DateTime
from sqlalchemy.engine import Dialect
from sqlalchemy.types import TypeDecorator

logger = logging.getLogger(__name__)


class UTCDateTime(TypeDecorator[datetime]):
    """A DateTime column that refuses naive values and always returns UTC.

    SQLite has no time zones, so a naive value read back is UTC by definition of this type.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        """Convert to UTC before writing.

        Args:
            value: Timezone-aware datetime (or None).
            dialect: Database dialect (unused).

        Returns:
            The value in UTC.

        Raises:
            ValueError: When the value has no time zone.
        """
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("時間必須帶時區（請用 datetime.now(timezone.utc)）")
        return value.astimezone(timezone.utc)

    def process_result_value(self, value: Any, dialect: Dialect) -> datetime | None:
        """Mark values read back as UTC.

        Args:
            value: Stored value.
            dialect: Database dialect (unused).

        Returns:
            Timezone-aware UTC datetime (or None).
        """
        if value is None:
            return None
        moment = cast(datetime, value)
        return (
            moment.replace(tzinfo=timezone.utc) if moment.tzinfo is None else moment.astimezone(timezone.utc)
        )
'''

PLATFORM_MODELS_PY = '''"""Platform tables every project gets: idempotency keys, preferences, job queue (SPEC-003 R5.2, R5.3)."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from __PKG__.adapters.db.base import Base
from __PKG__.adapters.db.types import UTCDateTime

logger = logging.getLogger(__name__)


def utc_now() -> datetime:
    """Current time in UTC.

    Returns:
        Timezone-aware datetime.
    """
    return datetime.now(timezone.utc)


class IdempotencyRecord(Base):
    """The stored answer to a request sent with an `Idempotency-Key` header.

    Attributes:
        key: The client's key.
        method: HTTP method of the first request.
        path: Path of the first request.
        status_code: Status that was answered.
        body: Body that was answered.
        created_at: When it was stored (UTC).
    """

    __tablename__ = "idempotency_keys"

    key: Mapped[str] = mapped_column(String(200), primary_key=True)
    method: Mapped[str] = mapped_column(String(10), nullable=False)
    path: Mapped[str] = mapped_column(String(500), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)


class Preference(Base):
    """One user preference, kept on the server so every device sees the same settings.

    Attributes:
        key: Preference name.
        value: JSON text.
        updated_at: Last change (UTC).
    """

    __tablename__ = "preferences"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)


class Job(Base):
    """One unit of background work.

    Attributes:
        id: Primary key.
        kind: Handler name.
        payload: JSON text passed to the handler.
        status: `queued`, `running`, `done` or `failed`.
        attempts: How many times it has started.
        next_run_at: Earliest time it may run (UTC).
        last_error: Message of the last failure.
        created_at: When it was queued (UTC).
        updated_at: Last status change (UTC).
    """

    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String(50), nullable=False)
    payload: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="queued", index=True)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    next_run_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    last_error: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
'''

JOBS_PY = '''"""Job queue on the database: plan work, then run it with retries and cooldown (SPEC-003 R5.3).

Planning (`enqueue`) and running (`claim_next` → `finish` / `fail`) are separate steps. A failed
job waits `cooldown_seconds * 2^(attempts-1)` before the next try and stops after `max_attempts`.
Jobs left `running` by a crash are put back in the queue at start-up (`recover_stuck`). Only the
single scheduler (`entrypoints/scheduler.py`) claims jobs, so no row locking is needed.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from __PKG__.adapters.db.platform_models import Job, utc_now

logger = logging.getLogger(__name__)
OPEN = ("queued", "running")


@dataclass(frozen=True)
class JobInfo:
    """A claimed job.

    Attributes:
        id: Job id.
        kind: Handler name.
        payload: Decoded payload.
        attempts: Attempts so far, this one included.
    """

    id: int
    kind: str
    payload: dict[str, Any]
    attempts: int


class JobRepository:
    """Queue operations on the `jobs` table."""

    def __init__(self, session: Session) -> None:
        """Bind to a session.

        Args:
            session: Open SQLAlchemy session (the caller commits).
        """
        self.session = session

    def enqueue(
        self, kind: str, payload: dict[str, Any] | None = None, run_at: datetime | None = None
    ) -> int:
        """Add a job.

        Args:
            kind: Handler name.
            payload: JSON-serialisable data for the handler.
            run_at: Earliest run time; now when omitted.

        Returns:
            The job id.
        """
        job = Job(kind=kind, payload=json.dumps(payload or {}), next_run_at=run_at or utc_now())
        self.session.add(job)
        self.session.flush()
        logger.info("job queued id=%s kind=%s", job.id, kind)
        return job.id

    def has_open(self, kind: str) -> bool:
        """Whether a job of this kind is queued or running (planners use it to avoid duplicates).

        Args:
            kind: Handler name.

        Returns:
            True when one exists.
        """
        stmt = select(Job.id).where(Job.kind == kind, Job.status.in_(OPEN)).limit(1)
        return self.session.execute(stmt).first() is not None

    def claim_next(self, now: datetime) -> JobInfo | None:
        """Mark the next due job as running.

        Args:
            now: Current time (UTC).

        Returns:
            The job, or None when nothing is due.
        """
        stmt = (
            select(Job)
            .where(Job.status == "queued", Job.next_run_at <= now)
            .order_by(Job.next_run_at, Job.id)
        )
        job = self.session.execute(stmt.limit(1)).scalar_one_or_none()
        if job is None:
            return None
        job.status, job.attempts, job.updated_at = "running", job.attempts + 1, now
        self.session.flush()
        return JobInfo(job.id, job.kind, json.loads(job.payload), job.attempts)

    def finish(self, job_id: int, now: datetime) -> None:
        """Mark a job done.

        Args:
            job_id: Job id.
            now: Current time (UTC).
        """
        job = self.session.get(Job, job_id)
        if job is not None:
            job.status, job.updated_at, job.last_error = "done", now, ""

    def fail(self, job_id: int, error: str, now: datetime, limits: tuple[int, int]) -> str:
        """Record a failure: retry after a growing cooldown, or give up.

        Args:
            job_id: Job id.
            error: What went wrong (no secrets).
            now: Current time (UTC).
            limits: `(max_attempts, cooldown_seconds)`.

        Returns:
            The new status: `queued` (will retry) or `failed`.
        """
        max_attempts, cooldown = limits
        job = self.session.get(Job, job_id)
        if job is None:
            return "failed"
        job.last_error, job.updated_at = error[:2000], now
        if job.attempts >= max_attempts:
            job.status = "failed"
        else:
            job.status, job.next_run_at = (
                "queued",
                now + timedelta(seconds=cooldown * 2 ** (job.attempts - 1)),
            )
        logger.warning("job %s failed (attempt %s): %s -> %s", job_id, job.attempts, error[:200], job.status)
        return job.status

    def recover_stuck(self, now: datetime, stuck_after_seconds: int) -> int:
        """Put jobs left running by a crash back in the queue.

        Args:
            now: Current time (UTC).
            stuck_after_seconds: Running longer than this counts as stuck.

        Returns:
            How many were recovered.
        """
        limit = now - timedelta(seconds=stuck_after_seconds)
        stuck = (
            self.session.execute(select(Job).where(Job.status == "running", Job.updated_at < limit))
            .scalars()
            .all()
        )
        for job in stuck:
            job.status, job.updated_at = "queued", now
        if stuck:
            logger.warning("recovered %d stuck jobs", len(stuck))
        return len(stuck)
'''

RETENTION_PY = '''"""Data retention: delete rows older than `RETENTION_DAYS` (SPEC-003 R5.2).

`RETENTION_COLUMNS` lists which tables are cleaned and by which timestamp; edit it for the
project's own tables. Finished jobs and old idempotency keys are always cleaned. `RETENTION_DAYS=0`
(the default) keeps everything except those two.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.orm import Session

from __PKG__.adapters.db.models import GreetingRecord
from __PKG__.adapters.db.platform_models import IdempotencyRecord, Job

logger = logging.getLogger(__name__)

IDEMPOTENCY_DAYS = 2


def purge(session: Session, now: datetime, retention_days: int) -> dict[str, int]:
    """Delete expired rows.

    Args:
        session: Open session (the caller commits).
        now: Current time (UTC).
        retention_days: Keep project data this many days; 0 keeps it forever.

    Returns:
        Table name -> deleted rows.
    """
    counts: dict[str, int] = {}
    old_keys = now - timedelta(days=IDEMPOTENCY_DAYS)
    counts["idempotency_keys"] = _delete(
        session, delete(IdempotencyRecord).where(IdempotencyRecord.created_at < old_keys)
    )
    if retention_days > 0:
        cutoff = now - timedelta(days=retention_days)
        counts["greetings"] = _delete(
            session, delete(GreetingRecord).where(GreetingRecord.created_at < cutoff)
        )
        finished = Job.status.in_(("done", "failed"))
        counts["jobs"] = _delete(session, delete(Job).where(finished, Job.updated_at < cutoff))
    logger.info("retention purge: %s", counts)
    return counts


def _delete(session: Session, statement: object) -> int:
    """Run one DELETE and return how many rows it removed.

    Args:
        session: Open session.
        statement: A `delete()` statement.

    Returns:
        Deleted rows.
    """
    result = session.execute(statement)  # type: ignore[call-overload]
    return int(getattr(result, "rowcount", 0) or 0)
'''

PLATFORM_REVISION = '''"""Create the platform tables: idempotency_keys, preferences, jobs.

Revision ID: 0002
Revises: 0001
Create Date: 2026-01-01 00:00:01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    """Create the three platform tables."""
    op.create_table(
        "idempotency_keys",
        sa.Column("key", sa.String(length=200), primary_key=True),
        sa.Column("method", sa.String(length=10), nullable=False),
        sa.Column("path", sa.String(length=500), nullable=False),
        sa.Column("status_code", sa.Integer(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "preferences",
        sa.Column("key", sa.String(length=100), primary_key=True),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "jobs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("kind", sa.String(length=50), nullable=False),
        sa.Column("payload", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("next_run_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_error", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_jobs_status", "jobs", ["status"])


def downgrade() -> None:
    """Drop the platform tables."""
    op.drop_index("ix_jobs_status", table_name="jobs")
    op.drop_table("jobs")
    op.drop_table("preferences")
    op.drop_table("idempotency_keys")
'''
