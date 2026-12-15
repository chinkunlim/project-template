"""Safe file writes shared by every layer that writes files (SPEC-005 R1, RULE-CODE-035, RULE-SEC-027).

- `atomic_write`: write a temporary file next to the target, fsync, then `os.replace` it over the
  target. Readers see the old or the new content, never half of it; a failure leaves the original.
- `file_lock`: a cross-process lock (`fcntl.flock`) with a timeout. The operating system releases
  it when the holder dies; the lock file records the holder's PID and start time so a timeout can
  say who holds it, and a lock left by a dead process is taken over with a warning.
- `RunLock`: only one run of a named job at a time; a second run fails at once.

Standard library only; macOS and Linux (no Windows locks, SPEC-005 out of scope).
"""

from __future__ import annotations

import contextlib
import fcntl
import json
import logging
import os
import secrets
import stat
import time
from collections.abc import Iterator
from pathlib import Path
from typing import IO, Any

logger = logging.getLogger(__name__)


class LockTimeout(TimeoutError):
    """The lock was not free within the timeout; the message names the holder."""


class AlreadyRunning(RuntimeError):
    """Another run of the same job holds its `RunLock`."""


def atomic_write(path: Path, data: str | bytes, encoding: str = "utf-8") -> None:
    """Replace `path` with `data` in one step (readers never see a half-written file).

    Args:
        path: Target file; its folder must exist.
        data: Text (encoded with `encoding`) or bytes.
        encoding: Encoding for text data.

    Raises:
        Exception: Whatever writing raised; the original file is unchanged and the temp file removed.
    """
    path = Path(path)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{secrets.token_hex(4)}.tmp")
    done = False
    try:
        payload = data if isinstance(data, bytes) else data.encode(encoding)
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        if path.exists():  # keep the original permissions (a 600 file stays private)
            os.chmod(tmp, stat.S_IMODE(path.stat().st_mode))
        os.replace(tmp, path)
        done = True
    finally:
        if not done:  # the original is untouched; remove our partial temp file and let the error through
            tmp.unlink(missing_ok=True)
            logger.warning("atomic write failed path=%s", path.name)
    logger.debug("atomic write done path=%s bytes=%d", path.name, len(payload))


def lock_path(path: Path) -> Path:
    """The lock file used for `path`.

    Args:
        path: File being protected.

    Returns:
        `<file>.lock` next to it.
    """
    path = Path(path)
    return path.with_name(f"{path.name}.lock")


def _holder(handle: IO[str]) -> dict[str, Any]:
    """Read who holds (or last held) a lock.

    Args:
        handle: Open lock file.

    Returns:
        `{"pid", "since"}`, or {} when empty or unreadable.
    """
    handle.seek(0)
    try:
        data = json.loads(handle.read() or "{}")
    except ValueError:
        logger.warning("unreadable lock record; treating the lock as unowned")
        return {}
    return data if isinstance(data, dict) else {}


def _alive(pid: int) -> bool:
    """Whether a process exists.

    Args:
        pid: Process id.

    Returns:
        True when it is running (or not ours to signal).
    """
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        logger.debug("pid=%d is not running", pid)
        return False
    except PermissionError:
        logger.debug("pid=%d runs as another user", pid)
        return True
    return True


def _acquire(handle: IO[str], name: str, timeout: float, poll: float) -> None:
    """Wait for the lock on an open lock file.

    Args:
        handle: Open lock file.
        name: Protected file name (for the error message).
        timeout: Seconds to wait; 0 tries once.
        poll: Seconds between tries.

    Raises:
        LockTimeout: When the lock is still held after `timeout`; names the holder.
    """
    deadline = time.monotonic() + timeout
    while True:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            logger.debug("lock busy name=%s; retrying until the timeout", name)
            if time.monotonic() >= deadline:
                break
        time.sleep(poll)
    holder = _holder(handle)
    held = time.time() - float(holder.get("since", time.time()))
    who = holder.get("pid", "?")
    raise LockTimeout(f"{name} 的鎖等了 {timeout:g} 秒仍被占用：PID {who} 已持有 {held:.0f} 秒")


def _record(handle: IO[str], data: dict[str, Any] | None) -> None:
    """Replace the holder record in the lock file.

    Args:
        handle: Open lock file (held by us).
        data: New record, or None to clear it.
    """
    handle.seek(0)
    handle.truncate()
    if data:
        handle.write(json.dumps(data))
    handle.flush()


@contextlib.contextmanager
def file_lock(
    path: Path, timeout: float = 10.0, poll: float = 0.05, lock_file: Path | None = None
) -> Iterator[None]:
    """Hold an exclusive cross-process lock for `path` (RULE-CODE-071: every lock has a timeout).

    Args:
        path: File being protected (the lock is `<file>.lock`).
        timeout: Seconds to wait; 0 tries once.
        poll: Seconds between tries.
        lock_file: Where to keep the lock (default `<file>.lock` next to it); use a folder outside
            the repository when the file lives in someone else's project.

    Yields:
        Nothing; the lock is held inside the `with` block.

    Raises:
        LockTimeout: When the lock is still held after `timeout`; names the holder.
    """
    target = Path(lock_file) if lock_file else lock_path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "a+", encoding="utf-8") as handle:
        _acquire(handle, Path(path).name, timeout, poll)
        previous = _holder(handle)
        if previous.get("pid") and not _alive(int(previous["pid"])):
            logger.warning(
                "taking over a lock left by pid=%s (no longer running) path=%s", previous["pid"], target.name
            )
        _record(handle, {"pid": os.getpid(), "since": time.time()})
        try:
            yield
        finally:  # clear our record, so only a holder that died leaves one behind
            _record(handle, None)
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


class RunLock:
    """Only one run of a named job at a time (RULE-CODE-072).

    Example:
        with RunLock("nightly-import", data_dir / "locks"):
            run_the_import()
    """

    def __init__(self, name: str, directory: Path) -> None:
        """Prepare the lock.

        Args:
            name: Job name, also the lock file name.
            directory: Folder for lock files (under `DATA_DIR`).
        """
        self.name = name
        self.directory = Path(directory)
        self._context: contextlib.AbstractContextManager[None] | None = None

    def __enter__(self) -> RunLock:
        """Take the lock or fail at once.

        Returns:
            This lock.

        Raises:
            AlreadyRunning: When another run holds it.
        """
        self.directory.mkdir(parents=True, exist_ok=True)
        self._context = file_lock(self.directory / f"{self.name}.run", timeout=0)
        try:
            self._context.__enter__()
        except LockTimeout as exc:
            raise AlreadyRunning(f"工作 {self.name} 已經在執行：{str(exc).split('：', 1)[-1]}") from None
        logger.info("run lock taken job=%s", self.name)
        return self

    def __exit__(self, *exc: object) -> None:
        """Release the lock.

        Args:
            *exc: Exception details from the `with` block (not suppressed).
        """
        if self._context is not None:
            self._context.__exit__(None, None, None)
        logger.info("run lock released job=%s", self.name)
