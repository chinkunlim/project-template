"""Templates for the HTTP data pieces, the scheduler and the data CLI of `--with db` projects (SPEC-003 R5.2, R5.3).

Purpose:
    Idempotency middleware and preference routes, the single background scheduler, and the data
    commands (backup, drill, restore, export, import). `__PKG__` is replaced with the package name.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

DATA_HTTP_PY = '''"""HTTP pieces of the data platform: idempotency keys and server-side preferences (SPEC-003 R5.2).

Send `Idempotency-Key: <uuid>` with a POST/PUT/PATCH/DELETE: if the same key comes again (a
retry after a timeout, a double click), the first answer is replayed instead of doing the work
twice. Reusing a key for another request is 409.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from typing import Any, cast

from fastapi import APIRouter, FastAPI, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session, sessionmaker
from starlette.responses import StreamingResponse

from __PKG__.adapters.db.platform_models import IdempotencyRecord
from __PKG__.adapters.db.preferences import PreferenceRepository
from __PKG__.adapters.db.session import session_scope
from __PKG__.entrypoints.composition import Container
from __PKG__.entrypoints.http.errors import error_response

logger = logging.getLogger(__name__)
UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}
KEY_REUSED = "這個 Idempotency-Key 已經用在別的請求"


class PreferenceIn(BaseModel):
    """Body of `PUT /preferences/{key}`.

    Attributes:
        value: Any JSON value.
    """

    value: Any


def replay(factory: sessionmaker[Session], key: str, request: Request) -> Response | None:
    """The stored answer for a key, a 409 when the key was used elsewhere, or None when it is new.

    Args:
        factory: Session factory.
        key: The `Idempotency-Key` value.
        request: Incoming request.

    Returns:
        A response to send instead of running the route, or None.
    """
    with session_scope(factory) as session:
        seen = session.get(IdempotencyRecord, key)
        if seen is None:
            return None
        if (seen.method, seen.path) != (request.method, request.url.path):
            return error_response(409, KEY_REUSED, "conflict", "每個動作用新的 key")
        headers = {"Idempotent-Replay": "true"}
        return Response(seen.body, seen.status_code, media_type="application/json", headers=headers)


async def remember(
    factory: sessionmaker[Session], key: str, request: Request, response: Response
) -> Response:
    """Store the answer of a new key and return an equivalent response.

    Args:
        factory: Session factory.
        key: The `Idempotency-Key` value.
        request: The request that was answered.
        response: The route's response (streaming).

    Returns:
        A response with the same status, headers and body.
    """
    stream = cast(StreamingResponse, response)  # call_next always answers with a streaming response
    body = b"".join([c if isinstance(c, bytes) else str(c).encode() async for c in stream.body_iterator])
    if response.status_code < 500:
        record = IdempotencyRecord(
            key=key,
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            body=body.decode("utf-8", "replace"),
        )
        with session_scope(factory) as session:
            session.add(record)
    headers = {k: v for k, v in response.headers.items() if k.lower() != "content-length"}
    return Response(body, response.status_code, headers=headers, media_type=response.media_type)


def add_idempotency(app: FastAPI, factory: sessionmaker[Session]) -> None:
    """Replay the stored answer when an `Idempotency-Key` is sent again.

    Args:
        app: The FastAPI application.
        factory: Session factory for the `idempotency_keys` table.
    """

    @app.middleware("http")
    async def idempotency(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        """Store or replay the answer of an unsafe request with a key.

        Args:
            request: Incoming request.
            call_next: The rest of the stack.

        Returns:
            The replayed or the new response.
        """
        key = request.headers.get("idempotency-key", "").strip()
        if not key or request.method not in UNSAFE:
            return await call_next(request)
        stored = replay(factory, key, request)
        if stored is not None:
            return stored
        return await remember(factory, key, request, await call_next(request))


def preferences_router(factory: sessionmaker[Session]) -> APIRouter:
    """`GET /preferences` and `PUT /preferences/{key}`.

    Args:
        factory: Session factory.

    Returns:
        Router.
    """
    router = APIRouter(prefix="/preferences", tags=["preferences"])

    @router.get("")
    def read_preferences() -> dict[str, Any]:
        """Every preference.

        Returns:
            Name -> value.
        """
        with session_scope(factory) as session:
            return PreferenceRepository(session).all()

    @router.put("/{key}")
    def write_preference(key: str, body: PreferenceIn) -> dict[str, Any]:
        """Set one preference.

        Args:
            key: Preference name.
            body: The value.

        Returns:
            `{key: value}`.
        """
        with session_scope(factory) as session:
            PreferenceRepository(session).set(key, body.value)
        return {key: body.value}

    return router


def install_data_platform(app: FastAPI, container: Container) -> None:
    """Add idempotency keys and preference routes.

    Args:
        app: The FastAPI application.
        container: Shared objects (its session factory is used).
    """
    if container.session_factory is None:
        return
    add_idempotency(app, container.session_factory)
    app.include_router(preferences_router(container.session_factory))
'''

SCHEDULER_PY = '''"""The single background scheduler: plan jobs, run due jobs, recover after a crash (SPEC-003 R5.3).

One scheduler per server process (started by `http/server.py`). Each tick first runs the
planners (they only enqueue work), then runs due jobs one by one through their handlers.
Failures retry with a growing cooldown up to `max_attempts`; jobs left running by a crash are
re-queued when the scheduler starts. Tests call `tick()` directly instead of starting the thread.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from __PKG__.adapters.db.jobs import JobInfo, JobRepository
from __PKG__.adapters.db.platform_models import utc_now
from __PKG__.adapters.db.retention import purge
from __PKG__.adapters.db.session import session_scope
from __PKG__.entrypoints.composition import Container

logger = logging.getLogger(__name__)
Handler = Callable[[dict[str, Any]], None]
Planner = Callable[[datetime, JobRepository], None]


@dataclass
class Scheduler:
    """Plans and runs background jobs.

    Attributes:
        factory: Session factory.
        handlers: Job kind -> function that does the work.
        planners: Functions that enqueue work when it is due.
        interval: Seconds between ticks.
        max_attempts: Tries before a job is marked failed.
        cooldown_seconds: Wait before the first retry (doubles each time).
        stuck_after_seconds: A job running longer than this after a crash is re-queued.
    """

    factory: sessionmaker[Session]
    handlers: dict[str, Handler]
    planners: list[Planner] = field(default_factory=list)
    interval: float = 30.0
    max_attempts: int = 3
    cooldown_seconds: int = 60
    stuck_after_seconds: int = 900
    _stop: threading.Event = field(default_factory=threading.Event)

    def plan(self, now: datetime) -> None:
        """Run every planner (they only enqueue).

        Args:
            now: Current time (UTC).
        """
        with session_scope(self.factory) as session:
            repo = JobRepository(session)
            for planner in self.planners:
                planner(now, repo)

    def run_due(self, now: datetime, limit: int = 10) -> int:
        """Run up to `limit` due jobs.

        Args:
            now: Current time (UTC).
            limit: Most jobs to run in this tick.

        Returns:
            How many jobs ran.
        """
        ran = 0
        while ran < limit:
            with session_scope(self.factory) as session:
                job = JobRepository(session).claim_next(now)
            if job is None:
                break
            self._run_one(job, now)
            ran += 1
        return ran

    def _run_one(self, job: JobInfo, now: datetime) -> None:
        """Run one claimed job and record the outcome.

        Args:
            job: The claimed job.
            now: Current time (UTC).
        """
        try:
            self.handlers[job.kind](job.payload)
        except Exception as exc:  # noqa: BLE001 - any handler error is recorded and retried
            logger.exception("job %s (%s) failed", job.id, job.kind)
            with session_scope(self.factory) as session:
                limits = (self.max_attempts, self.cooldown_seconds)
                JobRepository(session).fail(job.id, f"{type(exc).__name__}: {exc}", now, limits)
            return
        with session_scope(self.factory) as session:
            JobRepository(session).finish(job.id, now)

    def tick(self, now: datetime | None = None) -> int:
        """Plan, then run due jobs.

        Args:
            now: Current time; real UTC time when omitted.

        Returns:
            How many jobs ran.
        """
        moment = now or utc_now()
        self.plan(moment)
        return self.run_due(moment)

    def recover(self, now: datetime | None = None) -> int:
        """Re-queue jobs left running by a crash.

        Args:
            now: Current time; real UTC time when omitted.

        Returns:
            How many jobs were re-queued.
        """
        with session_scope(self.factory) as session:
            return JobRepository(session).recover_stuck(now or utc_now(), self.stuck_after_seconds)

    def start(self) -> threading.Thread:
        """Recover stuck jobs, then tick every `interval` seconds in a daemon thread.

        Returns:
            The thread.
        """
        self.recover()

        def loop() -> None:
            """Tick until stopped; a failing tick is logged and the loop goes on."""
            while not self._stop.wait(self.interval):
                try:
                    self.tick()
                except Exception:  # noqa: BLE001 - keep the scheduler alive
                    logger.exception("scheduler tick failed")

        thread = threading.Thread(target=loop, name="scheduler", daemon=True)
        thread.start()
        logger.info("scheduler started interval=%ss", self.interval)
        return thread

    def stop(self) -> None:
        """Ask the loop to end."""
        self._stop.set()


def daily(kind: str, payload: dict[str, Any] | None = None) -> Planner:
    """A planner that enqueues `kind` at most once a day.

    Args:
        kind: Job kind.
        payload: Payload for the job.

    Returns:
        Planner function.
    """
    state: dict[str, datetime] = {}

    def planner(now: datetime, repo: JobRepository) -> None:
        """Enqueue when the last run is a day old and no job of this kind is open.

        Args:
            now: Current time (UTC).
            repo: Job repository.
        """
        last = state.get("last")
        if (last is None or now - last >= timedelta(days=1)) and not repo.has_open(kind):
            repo.enqueue(kind, payload, run_at=now)
            state["last"] = now

    return planner


def default_scheduler(container: Container) -> Scheduler:
    """The project's scheduler: add handlers and planners here.

    Args:
        container: Shared objects (settings and session factory).

    Returns:
        A scheduler with the daily retention purge.

    Raises:
        ValueError: When the project has no database.
    """
    if container.session_factory is None:
        raise ValueError("排程器需要資料庫（--with db）")
    factory, days = container.session_factory, container.config.retention_days

    def run_purge(_payload: dict[str, Any]) -> None:
        """Delete expired rows.

        Args:
            _payload: Unused.
        """
        with session_scope(factory) as session:
            purge(session, utc_now(), days)

    return Scheduler(factory, handlers={"purge": run_purge}, planners=[daily("purge")])
'''

DATA_CLI_PY = '''"""Data commands: backup, restore drill, restore, encrypted off-site copy, export, import (SPEC-003 R5.2).

Usage:
    uv run python -m __PKG__.entrypoints.data_cli backup            # DATA_DIR/backups/<db>-<time>.db + drill
    uv run python -m __PKG__.entrypoints.data_cli drill <file>
    uv run python -m __PKG__.entrypoints.data_cli restore <file>    # stop the server first
    uv run python -m __PKG__.entrypoints.data_cli export <file.json>
    uv run python -m __PKG__.entrypoints.data_cli import <file.json>
`backup` also writes an encrypted copy to BACKUP_OFFSITE_DIR when it and BACKUP_PASSPHRASE are set.
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from __PKG__.adapters.db import backup as backups
from __PKG__.adapters.db.session import session_scope
from __PKG__.adapters.db.transfer import export_all, import_all
from __PKG__.config.logging_setup import setup_logging
from __PKG__.entrypoints.composition import compose

logger = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    """Run one data command.

    Args:
        argv: Arguments; `sys.argv[1:]` when omitted.

    Returns:
        Process exit code.
    """
    parser = argparse.ArgumentParser(description="資料備份、還原演練、匯出與匯入")
    parser.add_argument("command", choices=["backup", "drill", "restore", "export", "import"])
    parser.add_argument("file", nargs="?", default="", help="備份檔或匯出檔")
    args = parser.parse_args(argv)
    container = compose()
    config = container.config
    setup_logging(config.log_level, config.logs_dir if config.log_to_file else None)
    if args.command == "backup":
        target = backups.backup(config.database_url, config.backups_dir)
        print(f"✅ 備份：{target}；還原演練：{backups.drill(target)}")
        if config.backup_offsite_dir:
            offsite = backups.encrypt_offsite(
                target, Path(config.backup_offsite_dir), config.backup_passphrase
            )
            print(f"✅ 加密副本：{offsite}")
        return 0
    if not args.file:
        parser.error("這個指令需要檔案路徑")
    path = Path(args.file).expanduser()
    if args.command == "drill":
        print(f"✅ 還原演練通過：{backups.drill(path)}")
    elif args.command == "restore":
        backups.restore(path, config.database_url)
        print(f"✅ 已從 {path} 還原")
    elif container.session_factory is not None:
        with session_scope(container.session_factory) as session:
            counts = export_all(session, path) if args.command == "export" else import_all(session, path)
        print(f"✅ {args.command}：{counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''
