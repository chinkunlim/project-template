"""Data platform for `--with db` projects: platform tables, backups, export, jobs, scheduler (SPEC-003 R5.2, R5.3).

Purpose:
    Writes the modules from `db_platform_templates` and a test that exercises them: UTC
    timestamps, SQLite defaults, idempotency keys, server-side preferences, backup with a
    restore drill (and the refusal of iCloud folders), export/import, retention, the job queue
    with retries and the single scheduler.
"""
from __future__ import annotations

import logging
from pathlib import Path

from project_template.packs.db_platform_templates import (
    JOBS_PY,
    PLATFORM_MODELS_PY,
    PLATFORM_REVISION,
    RETENTION_PY,
    TYPES_PY,
)
from project_template.packs.db_runtime_templates import DATA_CLI_PY, DATA_HTTP_PY, SCHEDULER_PY
from project_template.packs.db_storage_templates import BACKUP_PY, PREFERENCES_PY, TRANSFER_PY

logger = logging.getLogger(__name__)

SQLITE_PRAGMAS = '''

def apply_sqlite_pragmas(engine: Engine) -> None:
    """Turn on the SQLite defaults for every new connection (SPEC-003 R5.2).

    WAL lets readers work while one writer writes; `busy_timeout` waits instead of failing with
    "database is locked"; foreign keys are enforced; `synchronous=NORMAL` is safe with WAL.

    Args:
        engine: A SQLite engine.
    """

    @event.listens_for(engine, "connect")
    def _on_connect(dbapi_connection: Any, _record: Any) -> None:
        """Run the PRAGMAs on a new connection.

        Args:
            dbapi_connection: The sqlite3 connection.
            _record: Pool record (unused).
        """
        cursor = dbapi_connection.cursor()
        for pragma in ("journal_mode=WAL", "busy_timeout=5000", "foreign_keys=ON", "synchronous=NORMAL"):
            cursor.execute(f"PRAGMA {{pragma}}")  # guard: allow[UnsafeExec] PRAGMA 不能參數化，值固定
        cursor.close()
'''

DATA_PLATFORM_TEST = '''"""Tests for the data platform: UTC, SQLite defaults, idempotency, preferences, backups, export, jobs.

@spec SPEC-003 S14
"""

from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import text

from __PKG__.adapters.db import backup as backups
from __PKG__.adapters.db.base import Base
from __PKG__.adapters.db.jobs import JobRepository
from __PKG__.adapters.db.platform_models import Job
from __PKG__.adapters.db.session import create_db_engine, make_session_factory, session_scope
from __PKG__.adapters.db.transfer import export_all, import_all
from __PKG__.adapters.db.types import UTCDateTime
from __PKG__.config.settings import AppConfig
from __PKG__.entrypoints.composition import Container
from __PKG__.entrypoints.http.app import create_app
from __PKG__.entrypoints.scheduler import Scheduler, daily

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


class DataPlatformTest(unittest.TestCase):
    """Behaviour of the generated data platform."""

    def setUp(self) -> None:
        """A file database in a temporary folder with every table created."""
        self.tmp = tempfile.TemporaryDirectory()
        self.url = f"sqlite:///{Path(self.tmp.name) / 'db' / 'app.db'}"
        self.engine = create_db_engine(self.url)
        Base.metadata.create_all(self.engine)
        self.factory = make_session_factory(self.engine)

    def tearDown(self) -> None:
        """Close the database and delete the folder."""
        self.engine.dispose()
        self.tmp.cleanup()

    def test_sqlite_defaults(self) -> None:
        """WAL, busy_timeout and foreign keys are on."""
        with self.engine.connect() as conn:
            self.assertEqual(conn.execute(text("PRAGMA journal_mode")).scalar(), "wal")
            self.assertEqual(conn.execute(text("PRAGMA foreign_keys")).scalar(), 1)
            self.assertEqual(conn.execute(text("PRAGMA busy_timeout")).scalar(), 5000)

    def test_utc_type(self) -> None:
        """Naive datetimes are refused; values come back in UTC."""
        column = UTCDateTime()
        with self.assertRaises(ValueError):
            column.process_bind_param(datetime(2026, 1, 1), self.engine.dialect)
        local = datetime(2026, 1, 1, 20, 0, tzinfo=timezone(timedelta(hours=8)))
        self.assertEqual(column.process_bind_param(local, self.engine.dialect), NOW)

    def test_idempotency_key_replays_the_first_answer(self) -> None:
        """The same key returns the stored answer; a key reused elsewhere is 409."""
        app = create_app(AppConfig(app_env="test"), self.factory)
        client = TestClient(app, base_url="http://127.0.0.1:8000")
        key = {"Idempotency-Key": "k-1"}
        first = client.post("/greetings", json={"user_name": "Ann"}, headers=key)
        again = client.post("/greetings", json={"user_name": "Ann"}, headers=key)
        self.assertEqual(again.json(), first.json())
        self.assertEqual(again.headers.get("idempotent-replay"), "true")
        self.assertEqual(len(client.get("/greetings").json()), 1)
        self.assertEqual(client.put("/preferences/theme", json={"value": 1}, headers=key).status_code, 409)

    def test_preferences_on_the_server(self) -> None:
        """A preference written by one client is read by another."""
        app = create_app(AppConfig(app_env="test"), self.factory)
        TestClient(app, base_url="http://127.0.0.1:8000").put("/preferences/theme", json={"value": "dark"})
        other = TestClient(app, base_url="http://127.0.0.1:8000")
        self.assertEqual(other.get("/preferences").json(), {"theme": "dark"})

    def test_backup_drill_restore_and_icloud_refusal(self) -> None:
        """A backup passes the drill and restores; synced folders are refused."""
        with session_scope(self.factory) as session:
            JobRepository(session).enqueue("x")
        copy = backups.backup(self.url, Path(self.tmp.name) / "backups")
        self.assertEqual(backups.drill(copy)["jobs"], 1)
        with session_scope(self.factory) as session:
            session.query(Job).delete()
        backups.restore(copy, self.url)
        with session_scope(self.factory) as session:
            self.assertEqual(session.query(Job).count(), 1)
        icloud = Path.home() / "Library" / "Mobile Documents" / "com~apple~CloudDocs" / "x"
        with self.assertRaises(ValueError):
            backups.backup(self.url, icloud)

    def test_export_import_round_trip(self) -> None:
        """Export then import gives the same rows."""
        with session_scope(self.factory) as session:
            JobRepository(session).enqueue("x", {"n": 1})
        target = Path(self.tmp.name) / "export.json"
        with session_scope(self.factory) as session:
            export_all(session, target)
            session.query(Job).delete()
        with session_scope(self.factory) as session:
            self.assertEqual(import_all(session, target)["jobs"], 1)
        with session_scope(self.factory) as session:
            self.assertEqual(session.query(Job).one().payload, \'{"n": 1}\')

    def test_jobs_retry_with_cooldown_then_fail(self) -> None:
        """A failing job retries after a growing cooldown and stops after max_attempts."""
        calls: list[int] = []

        def broken(_payload: dict[str, object]) -> None:
            """Always fail.

            Args:
                _payload: Unused.
            """
            calls.append(1)
            raise RuntimeError("boom")

        scheduler = Scheduler(self.factory, handlers={"x": broken}, max_attempts=2, cooldown_seconds=60)
        with session_scope(self.factory) as session:
            JobRepository(session).enqueue("x", run_at=NOW)
        self.assertEqual(scheduler.tick(NOW), 1)
        self.assertEqual(scheduler.tick(NOW + timedelta(seconds=30)), 0)  # cooling down
        self.assertEqual(scheduler.tick(NOW + timedelta(seconds=61)), 1)
        with session_scope(self.factory) as session:
            self.assertEqual(session.query(Job).one().status, "failed")
        self.assertEqual(len(calls), 2)

    def test_planner_and_crash_recovery(self) -> None:
        """A daily planner enqueues once; a job left running is re-queued at start."""
        done: list[int] = []
        scheduler = Scheduler(self.factory, handlers={"p": lambda _p: done.append(1)}, planners=[daily("p")])
        scheduler.tick(NOW)
        scheduler.tick(NOW + timedelta(hours=1))
        self.assertEqual(len(done), 1)
        with session_scope(self.factory) as session:
            session.add(Job(kind="p", status="running", updated_at=NOW - timedelta(hours=2)))
        self.assertEqual(scheduler.recover(NOW), 1)

    def test_container_exposes_the_factory(self) -> None:
        """The composition root carries the session factory to every entry point."""
        self.assertIs(Container(AppConfig(app_env="test"), self.factory).session_factory, self.factory)


if __name__ == "__main__":
    unittest.main()
'''

FAKES_PY = '''"""Fakes of the project's adapters for fast tests; `test_contracts.py` keeps them honest (SPEC-003 R5.7).

A fake must behave like the real adapter for everything the services rely on. Each fake here has
a contract test that runs the same steps against the fake and the real adapter and compares the
results, so a test that passes with the fake also holds for the real thing.
"""

from __future__ import annotations

import logging

from __PKG__.domain.models import GreetingResult

logger = logging.getLogger(__name__)


class FakeGreetingRepository:
    """In-memory stand-in for `adapters.db.repository.GreetingRepository`."""

    def __init__(self) -> None:
        """Start empty."""
        self.rows: list[tuple[int, str, GreetingResult]] = []

    def add(self, user_name: str, result: GreetingResult) -> int:
        """Store a greeting.

        Args:
            user_name: Name that was greeted.
            result: The greeting.

        Returns:
            New id.
        """
        new_id = len(self.rows) + 1
        self.rows.append((new_id, user_name, result))
        return new_id

    def recent(self, limit: int = 20, environment: str = "") -> list[GreetingResult]:
        """Newest greetings first.

        Args:
            limit: Maximum number of rows.
            environment: Environment copied into the results.

        Returns:
            Greetings.
        """
        newest = sorted(self.rows, key=lambda row: -row[0])[:limit]
        return [GreetingResult(message=r.message, environment=environment) for _i, _u, r in newest]
'''

CONTRACT_TEST = '''"""Contract tests: the fake and the real repository give the same answers (SPEC-003 R5.7).

Add one test per fake in `tests/fakes.py`; external-service fakes get the same treatment against
recorded fixtures of the real service.
"""

from __future__ import annotations

import unittest

from __PKG__.adapters.db.base import Base
from __PKG__.adapters.db.repository import GreetingRepository
from __PKG__.adapters.db.session import create_db_engine, make_session_factory, session_scope
from __PKG__.domain.models import GreetingResult
from __PKG__.domain.protocols import GreetingRepositoryProtocol
from tests.fakes import FakeGreetingRepository


def scenario(repo: GreetingRepositoryProtocol) -> list[list[GreetingResult]]:
    """Steps the services rely on.

    Args:
        repo: Real or fake repository.

    Returns:
        What the steps observed.
    """
    for name in ("Ann", "Bob", "Cy"):
        repo.add(name, GreetingResult(message=f"Hello, {name}!", environment="test"))
    return [repo.recent(limit=2, environment="test"), repo.recent(environment="x")]


class GreetingRepositoryContractTest(unittest.TestCase):
    """The fake repository behaves like the database repository."""

    def test_same_results(self) -> None:
        """Same steps, same observations."""
        engine = create_db_engine("sqlite://")
        Base.metadata.create_all(engine)
        with session_scope(make_session_factory(engine)) as session:
            real = scenario(GreetingRepository(session))
        self.assertEqual(scenario(FakeGreetingRepository()), real)


if __name__ == "__main__":
    unittest.main()
'''

DB_GUIDE_EXTRA = """
## 資料平台（SPEC-003 R5.2、R5.3）

- **SQLite 預設值**：每個連線都開 WAL、`busy_timeout=5000`、外鍵與 `synchronous=NORMAL`（`adapters/db/session.py`）。
- **時間一律 UTC**：時間欄位用 `UTCDateTime`，不接受沒有時區的值；畫面上再換成使用者的時區。
- **冪等鍵**：會改資料的請求帶 `Idempotency-Key`，重送時回傳第一次的結果，不會做兩次。
- **偏好設定存在伺服器**：`GET /preferences`、`PUT /preferences/{key}`，每台裝置看到一樣的設定。
- **備份**：`uv run python -m {pkg}.entrypoints.data_cli backup` 用 SQLite 線上備份 API 寫到 `DATA_DIR/backups/`，並立刻做還原演練；設定 `BACKUP_OFFSITE_DIR` 與 `BACKUP_PASSPHRASE` 會另存 AES-256 加密副本。**不可寫到 iCloud 或其他雲端同步資料夾**（程式會拒絕）。
- **還原**：先停伺服器，再 `data_cli restore <備份檔>`（先演練、再用備份 API 寫回，不直接覆蓋檔案）。
- **匯出／匯入**：`data_cli export <檔案.json>`、`data_cli import <檔案.json>`（整批取代，失敗就全部不變）。
- **保留政策**：`RETENTION_DAYS`（0 = 永久保留）；過期資料由排程器每天清除，要清哪些表寫在 `adapters/db/retention.py`。
- **背景工作**：只有一個排程器（`entrypoints/scheduler.py`，隨伺服器啟動）。規劃（planner 只排工作）和執行（handler 做事）分開；失敗會在冷卻後重試，超過上限標為 failed；當機時卡在 running 的工作，下次啟動會放回佇列。
"""

SETTINGS_DB = (
    "\n        retention_days: Keep project data this many days; 0 keeps it forever."
    "\n        backup_offsite_dir: Folder for encrypted off-site backups (not a synced cloud folder)."
    "\n        backup_passphrase: Passphrase for the encrypted copies (from `.env` only).",
    '\n    retention_days: int = 0\n    backup_offsite_dir: str = ""\n    backup_passphrase: str = ""',
    '\n        retention_days=int(os.environ.get("RETENTION_DAYS", "0")),'
    '\n        backup_offsite_dir=os.environ.get("BACKUP_OFFSITE_DIR", "").strip(),'
    '\n        backup_passphrase=os.environ.get("BACKUP_PASSPHRASE", "").strip(),',
)
ENV_LINES = [
    "# Keep data this many days (0 = forever); finished jobs and old idempotency keys are always cleaned",
    "RETENTION_DAYS=0",
    "# Encrypted off-site backups: an external drive, never iCloud / Dropbox / Google Drive folders",
    "BACKUP_OFFSITE_DIR=",
    "BACKUP_PASSPHRASE=",
]


def _write(path: Path, content: str) -> None:
    """Write a UTF-8 file, creating parent folders.

    Args:
        path: Destination.
        content: Text.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def scaffold_db_platform(target_dir: Path, pkg: str, with_api: bool) -> None:
    """Write the data platform modules (HTTP parts and the scheduler only with `api`).

    Args:
        target_dir: Project root.
        pkg: Package name.
        with_api: Whether the project has the HTTP API (and so the composition root).
    """
    db = target_dir / "src" / pkg / "adapters" / "db"
    files = {
        db / "types.py": TYPES_PY, db / "platform_models.py": PLATFORM_MODELS_PY, db / "jobs.py": JOBS_PY,
        db / "retention.py": RETENTION_PY, db / "backup.py": BACKUP_PY, db / "transfer.py": TRANSFER_PY,
        db / "preferences.py": PREFERENCES_PY,
        target_dir / "alembic" / "versions" / "20260101_0002_platform_tables.py": PLATFORM_REVISION,
    }
    if with_api:
        entry = target_dir / "src" / pkg / "entrypoints"
        files |= {entry / "http" / "data_platform.py": DATA_HTTP_PY, entry / "scheduler.py": SCHEDULER_PY,
                  entry / "data_cli.py": DATA_CLI_PY, target_dir / "tests" / "test_data_platform.py": DATA_PLATFORM_TEST}
    files |= {target_dir / "tests" / "fakes.py": FAKES_PY, target_dir / "tests" / "test_contracts.py": CONTRACT_TEST}
    for path, text in files.items():
        _write(path, text.replace("__PKG__", pkg))
    guide = target_dir / "alembic" / "DB.md"
    if guide.is_file():
        guide.write_text(guide.read_text(encoding="utf-8") + DB_GUIDE_EXTRA.replace("{pkg}", pkg), encoding="utf-8")
    logger.debug("data platform written for %s (api=%s)", pkg, with_api)
