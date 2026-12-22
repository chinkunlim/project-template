"""Templates for backups, export/import and preferences of `--with db` projects (SPEC-003 R5.2).

Purpose:
    Backup with a restore drill and encrypted off-site copy, full JSON export/import, server-side
    preferences. `__PKG__` is replaced with the package name.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

BACKUP_PY = '''"""Backups of the SQLite database: copy, restore drill, encrypted off-site copy (SPEC-003 R5.2).

- `backup()` uses SQLite's online backup API, so it is consistent even while the app is running.
- `restore()` writes a backup back with the same API (never by copying files over a live database).
- `drill()` restores a backup into a temporary database and checks it: a backup is only trusted
  after a drill passed.
- `encrypt_offsite()` writes an AES-256 copy (openssl, passphrase from `BACKUP_PASSPHRASE`) to
  `BACKUP_OFFSITE_DIR`. iCloud and other synced folders are refused: they would upload the
  unencrypted working files too.
"""

from __future__ import annotations

import logging
import sqlite3
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)
SYNCED_MARKERS = (
    "Library/Mobile Documents",
    "iCloud Drive",
    "com~apple~CloudDocs",
    "Dropbox",
    "Google Drive",
    "OneDrive",
)


def sqlite_file(database_url: str) -> Path:
    """The file behind a SQLite URL.

    Args:
        database_url: `sqlite:///<path>`.

    Returns:
        Path of the database file.

    Raises:
        ValueError: For in-memory or non-SQLite databases (use the server's own backup tools).
    """
    if not database_url.startswith("sqlite:///") or database_url.endswith(":memory:"):
        raise ValueError("只支援 SQLite 檔案；PostgreSQL 請用 pg_dump")
    return Path(database_url.removeprefix("sqlite:///"))


def refuse_synced_folder(path: Path) -> None:
    """Stop when a destination is inside iCloud or another sync service.

    Args:
        path: Destination folder.

    Raises:
        ValueError: When the folder is synced to a cloud service.
    """
    resolved = str(path.expanduser().resolve())
    if any(marker in resolved for marker in SYNCED_MARKERS):
        raise ValueError(
            f"備份不可寫到雲端同步資料夾：{resolved}（改用外接硬碟或 BACKUP_OFFSITE_DIR 的加密副本）"
        )


def _copy(source: Path, target: Path) -> None:
    """Copy one SQLite database into another with the online backup API.

    Args:
        source: Database to read.
        target: Database to write (created when missing).
    """
    with sqlite3.connect(source) as src, sqlite3.connect(target) as dst:
        src.backup(dst)


def backup(database_url: str, dest_dir: Path) -> Path:
    """Write a consistent copy of the database.

    Args:
        database_url: SQLite URL of the live database.
        dest_dir: Folder for backups (normally `DATA_DIR/backups`).

    Returns:
        Path of the backup file.
    """
    refuse_synced_folder(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    target = dest_dir / f"{sqlite_file(database_url).stem}-{stamp}.db"
    _copy(sqlite_file(database_url), target)
    logger.info("backup written: %s", target)
    return target


def restore(backup_file: Path, database_url: str) -> None:
    """Replace the live database with a backup (stop the server first).

    Args:
        backup_file: A backup that passed `drill()`.
        database_url: SQLite URL of the live database.
    """
    drill(backup_file)
    _copy(backup_file, sqlite_file(database_url))
    logger.warning("database restored from %s", backup_file)


def drill(backup_file: Path) -> dict[str, int]:
    """Restore a backup into a temporary database and check it.

    Args:
        backup_file: Backup to test.

    Returns:
        Table name -> row count.

    Raises:
        ValueError: When the integrity check fails.
    """
    with tempfile.TemporaryDirectory() as tmp:
        probe = Path(tmp) / "drill.db"
        _copy(backup_file, probe)
        with sqlite3.connect(probe) as conn:
            if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError(f"備份損壞：{backup_file}")
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            counts = {t: conn.execute(_count_sql(t)).fetchone()[0] for t in tables}
    logger.info("restore drill passed for %s: %s", backup_file, counts)
    return counts


def _count_sql(table: str) -> str:
    """Build `SELECT COUNT(*)` for one table name read from the backup itself.

    Table names cannot be bound as SQL parameters, so the name is quoted as an SQLite identifier
    (an embedded `"` is doubled); a crafted name in a backup cannot break out of the quotes.

    Args:
        table: Table name from `sqlite_master`.

    Returns:
        The SQL statement.
    """
    quoted = '"' + table.replace('"', '""') + '"'
    return "SELECT COUNT(*) FROM " + quoted  # noqa: S608 - identifier quoted above; identifiers cannot be parameters


def _openssl(args: list[str], passphrase: str) -> None:
    """Run openssl with the passphrase on standard input (never on the command line or in the environment).

    Args:
        args: Arguments after `openssl enc`.
        passphrase: Encryption passphrase.

    Raises:
        ValueError: When no passphrase is configured.
    """
    if not passphrase:
        raise ValueError("BACKUP_PASSPHRASE 沒有設定，不能建立加密副本")
    cmd = ["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", *args, "-pass", "stdin"]
    subprocess.run(cmd, check=True, input=(passphrase + "\\n").encode(), capture_output=True)


def encrypt_offsite(backup_file: Path, offsite_dir: Path, passphrase: str) -> Path:
    """Write an encrypted copy of a backup to the off-site folder.

    Args:
        backup_file: Backup to copy.
        offsite_dir: External drive or other off-site folder (not a synced cloud folder).
        passphrase: Encryption passphrase.

    Returns:
        Path of the `.enc` file.
    """
    refuse_synced_folder(offsite_dir)
    offsite_dir.mkdir(parents=True, exist_ok=True)
    target = offsite_dir / f"{backup_file.name}.enc"
    _openssl(["-in", str(backup_file), "-out", str(target)], passphrase)
    logger.info("encrypted off-site copy: %s", target)
    return target


def decrypt(encrypted: Path, target: Path, passphrase: str) -> Path:
    """Turn an off-site `.enc` copy back into a database file.

    Args:
        encrypted: The `.enc` file.
        target: Where to write the database.
        passphrase: Encryption passphrase.

    Returns:
        `target`.
    """
    _openssl(["-d", "-in", str(encrypted), "-out", str(target)], passphrase)
    return target
'''

TRANSFER_PY = '''"""Full export and import of every table as JSON (SPEC-003 R5.2).

Use it to move data to a new computer or to check what the database holds. Import replaces all
rows in one transaction: either everything is imported or nothing changes.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import DateTime, delete, insert, select
from sqlalchemy.orm import Session

from __PKG__.adapters.db import models, platform_models  # noqa: F401 - register every table
from __PKG__.adapters.db.base import Base

logger = logging.getLogger(__name__)
FORMAT_VERSION = 1


def _is_datetime(column: Any) -> bool:
    """Whether a column holds datetimes (plain `DateTime` or a type built on it, like `UTCDateTime`).

    Args:
        column: Table column.

    Returns:
        True for datetime columns.
    """
    kind = getattr(column.type, "impl", column.type)
    return isinstance(kind, DateTime)


def export_all(session: Session, target: Path) -> dict[str, int]:
    """Write every table to one JSON file.

    Args:
        session: Open session.
        target: JSON file to write.

    Returns:
        Table name -> exported rows.
    """
    tables: dict[str, list[dict[str, Any]]] = {}
    for table in Base.metadata.sorted_tables:
        rows = [dict(r) for r in session.execute(select(table)).mappings()]
        tables[table.name] = [
            {k: v.isoformat() if isinstance(v, datetime) else v for k, v in r.items()} for r in rows
        ]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps({"version": FORMAT_VERSION, "tables": tables}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    counts = {name: len(rows) for name, rows in tables.items()}
    logger.info("exported %s to %s", counts, target)
    return counts


def import_all(session: Session, source: Path) -> dict[str, int]:
    """Replace every table's rows with the ones in an export file (the caller commits).

    Args:
        session: Open session.
        source: JSON file from `export_all()`.

    Returns:
        Table name -> imported rows.

    Raises:
        ValueError: When the file has another format version.
    """
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("version") != FORMAT_VERSION:
        raise ValueError(f"匯出檔版本 {data.get('version')} 和程式的 {FORMAT_VERSION} 不同")
    for table in reversed(Base.metadata.sorted_tables):
        session.execute(delete(table))
    counts: dict[str, int] = {}
    for table in Base.metadata.sorted_tables:
        rows = data["tables"].get(table.name, [])
        dates = [c.name for c in table.columns if _is_datetime(c)]
        for row in rows:
            for name in dates:
                row[name] = datetime.fromisoformat(row[name]) if row.get(name) else row.get(name)
        if rows:
            session.execute(insert(table), rows)
        counts[table.name] = len(rows)
    logger.info("imported %s from %s", counts, source)
    return counts
'''

PREFERENCES_PY = '''"""Preferences stored on the server, so a phone and a laptop see the same settings (SPEC-003 R5.2)."""

from __future__ import annotations

import json
import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from __PKG__.adapters.db.platform_models import Preference, utc_now

logger = logging.getLogger(__name__)


class PreferenceRepository:
    """Read and write preferences."""

    def __init__(self, session: Session) -> None:
        """Bind to a session.

        Args:
            session: Open session (the caller commits).
        """
        self.session = session

    def all(self) -> dict[str, Any]:
        """Every preference.

        Returns:
            Name -> decoded value.
        """
        return {p.key: json.loads(p.value) for p in self.session.execute(select(Preference)).scalars()}

    def set(self, key: str, value: Any) -> None:
        """Create or replace one preference.

        Args:
            key: Preference name.
            value: JSON-serialisable value.
        """
        row = self.session.get(Preference, key) or Preference(key=key)
        row.value, row.updated_at = json.dumps(value, ensure_ascii=False), utc_now()
        self.session.add(row)
        logger.info("preference set: %s", key)
'''
