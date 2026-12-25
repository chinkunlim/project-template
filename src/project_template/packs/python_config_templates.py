#!/usr/bin/env python3
"""Starter Python configuration and logging text templates.

Purpose:
    Keeps `packs/python_pack.py` concise while storing the full starter source
    templates for `config/settings.py` and `config/logging_setup.py` (`pyproject.toml` lives in
    `packs/pyproject_template.py`).
"""

from __future__ import annotations

PYTHON_VERSION = "3.11"

PY_SETTINGS = '''"""Configuration layer: the ONLY layer allowed to read environment variables.

Loads settings once at startup into an immutable `AppConfig` so every other layer
receives plain values instead of touching `os.environ`.

Data lives OUTSIDE the project folder: `DATA_DIR` (default `../../projects-data/{dist}`) holds
input/, output/, needs_review/, state/, db/ and logs/. The project folder only holds code,
docs and small test fixtures. A relative `DATA_DIR` is resolved from the project folder (never
from the current working directory), so the project and its data can be moved together.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATA_DIR = "../../projects-data/{dist}"


def resolve_data_dir(raw: str) -> Path:
    """Turn a `DATA_DIR` value into an absolute path.

    Args:
        raw: Value from `.env`; relative paths are relative to the project folder, `~` is expanded.

    Returns:
        The absolute data folder.
    """
    path = Path(raw.strip()).expanduser()
    return path if path.is_absolute() else (PROJECT_ROOT / path).resolve()


# Keys whose project `.env` value beats an inherited environment variable. `DATA_DIR` is a common
# name (e.g. Open WebUI's `export DATA_DIR=...` in ~/.zshrc) and must never point a project elsewhere.
PROJECT_FILE_WINS = ("DATA_DIR",)


def load_dotenv_file(path: Path) -> None:
    """Load `KEY=value` lines from a `.env` file.

    Variables that are already set win (so `LOG_LEVEL=DEBUG uv run ...` works), except the keys in
    `PROJECT_FILE_WINS`, where the project's own `.env` always wins.

    Args:
        path: The `.env` file (missing files are ignored).
    """
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            key, value = key.strip(), value.strip().strip("\\"'")
            if key in PROJECT_FILE_WINS and value:
                os.environ[key] = value
            else:
                os.environ.setdefault(key, value)


@dataclass(frozen=True)
class AppConfig:
    """Immutable application settings.

    Attributes:
        app_env: Deployment environment name, e.g. `development` or `production`.
        log_level: Logging level name, e.g. `INFO` or `DEBUG`.
        log_to_file: Also write `<data_dir>/logs/app.log` and `errors.log` (default on; tests turn it off).
        timeout_seconds: Timeout for outgoing API calls.
        ollama_base_url: Local Ollama endpoint (always 127.0.0.1, never localhost / 0.0.0.0).
        data_dir: Root folder for all data, outside the project folder.
        credentials_dir: Credential files (`~/.config/{dist}/`, permission 700; tests use a temp folder).{extra_attr_docs}
    """

    app_env: str = "development"
    log_level: str = "INFO"
    log_to_file: bool = True
    timeout_seconds: int = 15
    ollama_base_url: str = "http://127.0.0.1:11434"
    data_dir: Path = resolve_data_dir(DEFAULT_DATA_DIR)
    credentials_dir: Path = Path.home() / ".config" / "{dist}"{extra_fields}

    @property
    def input_dir(self) -> Path:
        """Folder with files waiting to be processed.

        Returns:
            `<data_dir>/input`.
        """
        return self.data_dir / "input"

    @property
    def output_dir(self) -> Path:
        """Folder for produced results.

        Returns:
            `<data_dir>/output`.
        """
        return self.data_dir / "output"

    @property
    def needs_review_dir(self) -> Path:
        """Quarantine for failed or low-confidence items (batches never stop for them).

        Returns:
            `<data_dir>/needs_review`.
        """
        return self.data_dir / "needs_review"

    @property
    def state_dir(self) -> Path:
        """Folder for progress / resume state.

        Returns:
            `<data_dir>/state`.
        """
        return self.data_dir / "state"

    @property
    def logs_dir(self) -> Path:
        """Folder for log files.

        Returns:
            `<data_dir>/logs`.
        """
        return self.data_dir / "logs"

    @property
    def reports_dir(self) -> Path:
        """Folder for generated reports and screenshots.

        Returns:
            `<data_dir>/reports`.
        """
        return self.data_dir / "reports"

    @property
    def runs_db(self) -> Path:
        """Run-status database of long jobs (progress, heartbeat, stuck detection; SPEC-005).

        Returns:
            `<data_dir>/runs/runs.db`.
        """
        return self.data_dir / "runs" / "runs.db"

    @property
    def backups_dir(self) -> Path:
        """Folder for database backups.

        Returns:
            `<data_dir>/backups`.
        """
        return self.data_dir / "backups"

    @property
    def resources_dir(self) -> Path:
        """Folder for the JSON stores of generated resources (`agentctl resource new`).

        Returns:
            `<data_dir>/resources`.
        """
        return self.data_dir / "resources"


def _csv(value: str) -> tuple[str, ...]:
    """Split a comma-separated setting.

    Args:
        value: Raw text such as `a, b`.

    Returns:
        The non-empty, stripped items.
    """
    return tuple(item.strip() for item in value.split(",") if item.strip())


def _flag(value: str) -> bool:
    """Interpret an environment flag.

    Args:
        value: Raw text such as `1`, `true`, `yes`.

    Returns:
        True for 1 / true / yes / on (case-insensitive).
    """
    return value.strip().lower() in ("1", "true", "yes", "on")


def secure_local_files(credentials_dir: Path) -> None:
    """Tighten permissions of secrets on every start: `.env` and `secrets.env` 600, credential folder 700.

    Args:
        credentials_dir: Folder holding credential files (created when missing).
    """
    env_file = PROJECT_ROOT / ".env"
    if env_file.is_file() and env_file.stat().st_mode & 0o077:
        env_file.chmod(0o600)
        logger.info("tightened .env permissions to 600")
    credentials_dir.mkdir(parents=True, exist_ok=True)
    secrets_file = credentials_dir / "secrets.env"
    if secrets_file.is_file() and secrets_file.stat().st_mode & 0o077:
        secrets_file.chmod(0o600)
        logger.info("tightened secrets.env permissions to 600")
    if credentials_dir.stat().st_mode & 0o077:
        credentials_dir.chmod(0o700)
        logger.info("tightened credential folder permissions to 700")


def require_setting(name: str) -> str:
    """Read a required secret such as an API key; never fall back to a hard-coded default.

    Args:
        name: Environment variable name, e.g. `SERVICE_API_KEY`.

    Returns:
        The non-empty value.

    Raises:
        RuntimeError: When the setting is missing, naming the variable to add to `secrets.env`.
    """
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"缺少設定 {{name}}：請寫進 ~/.config/{dist}/secrets.env（不放 .env、不給預設值）")
    return value


def load_config() -> AppConfig:
    """Read and validate configuration from `.env`, `~/.config/{dist}/secrets.env` and environment variables.

    `APP_SKIP_DOTENV=1` (set by the test isolation guard in `tests/__init__.py`) skips the real `.env`.

    Returns:
        A populated `AppConfig`.

    Raises:
        ValueError: When a numeric setting is not an integer.
    """
    skip_files = _flag(os.environ.get("APP_SKIP_DOTENV", ""))
    if not skip_files:
        load_dotenv_file(PROJECT_ROOT / ".env")
    raw_credentials = os.environ.get("CREDENTIALS_DIR", "").strip()
    credentials_dir = Path(raw_credentials or Path.home() / ".config" / "{dist}").expanduser()
    if not skip_files:  # API keys and tokens live outside the project (ADR-018): grep -r never reaches them
        load_dotenv_file(credentials_dir / "secrets.env")
    secure_local_files(credentials_dir)
    data_dir = resolve_data_dir(os.environ.get("DATA_DIR", DEFAULT_DATA_DIR))
    logger.debug("config loaded data_dir=%s", data_dir)
    return AppConfig(
        app_env=os.environ.get("APP_ENV", "development").strip(),
        log_level=os.environ.get("LOG_LEVEL", "INFO").strip().upper(),
        log_to_file=_flag(os.environ.get("LOG_TO_FILE", "true")),
        timeout_seconds=int(os.environ.get("API_TIMEOUT_SECONDS", "15")),
        ollama_base_url=os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").strip().rstrip("/"),
        data_dir=data_dir,
        credentials_dir=credentials_dir,
        **_extra_settings(data_dir),
    )


def _extra_settings(data_dir: Path) -> dict[str, Any]:
    """Settings that belong to the chosen add-ons (kept apart so `load_config` stays short).

    Args:
        data_dir: Resolved `DATA_DIR` (the default database lives under it).

    Returns:
        Keyword arguments for `AppConfig` (empty when no add-on has settings).

    Raises:
        ValueError: When a numeric setting is not an integer.
    """
    return {extra_return}
'''

PY_LOGGING = '''\"\"\"Logging setup shared by every entrypoint, built for tracing one run or one request.

Every line looks like
    2026-10-20 09:15:02,481 INFO    [3f9a1c2e] app.services.greeting:create_greeting:24 - greeting user='Ann'
so you can see when, how serious, which run / request, and exactly which function and line.

- Run id: one short id per process run (`setup_logging()` creates it); inside an HTTP request
  the request id (`X-Request-ID`) replaces it. Trace one run: `grep 3f9a1c2e app.log`.
- Files (with `LOG_TO_FILE=true`, outside the project in `<DATA_DIR>/logs/`):
    `app.log`    : everything at `LOG_LEVEL` and above (5 MB x 5 rotated files)
    `errors.log` : WARNING and above only, for a quick look at what went wrong
- Console output goes to stderr, so a CLI's real output on stdout stays clean.
- Uncaught exceptions and Python warnings are written to the log with their traceback.
\"\"\"

from __future__ import annotations

import contextvars
import logging
import os
import re
import sys
import uuid
from logging.handlers import RotatingFileHandler
from pathlib import Path
from types import TracebackType

logger = logging.getLogger(__name__)
LOG_FORMAT = "%(asctime)s %(levelname)-7s [%(run_id)s] %(name)s:%(funcName)s:%(lineno)d - %(message)s"
_RUN_ID: contextvars.ContextVar[str] = contextvars.ContextVar("run_id", default="-")


def new_run_id() -> str:
    \"\"\"Create a short random id for a run or a request.

    Returns:
        Eight hexadecimal characters.
    \"\"\"
    return uuid.uuid4().hex[:8]


def set_run_id(value: str) -> contextvars.Token[str]:
    \"\"\"Use `value` as the id on every log line of the current context (e.g. one HTTP request).

    Args:
        value: Run or request id.

    Returns:
        Token for `reset_run_id()`.
    \"\"\"
    return _RUN_ID.set(value)


def reset_run_id(token: contextvars.Token[str]) -> None:
    \"\"\"Restore the id that was active before `set_run_id()`.

    Args:
        token: Token returned by `set_run_id()`.
    \"\"\"
    _RUN_ID.reset(token)


class RunIdFilter(logging.Filter):
    \"\"\"Attach the current run / request id to every log record.\"\"\"

    def filter(self, record: logging.LogRecord) -> bool:
        \"\"\"Add `record.run_id`.

        Args:
            record: Log record being emitted.

        Returns:
            Always True (nothing is filtered out).
        \"\"\"
        record.run_id = _RUN_ID.get()
        return True


_TOKENS = re.compile(
    r"AIza[0-9A-Za-z_-]{20,}|[0-9]{8,10}:AA[0-9A-Za-z_-]{30,}|gh[opsu]_[0-9A-Za-z]{20,}|github_pat_[0-9A-Za-z_]{20,}"
    r"|(?<![A-Za-z0-9])sk-(?:ant-|proj-)?[0-9A-Za-z_-]{20,}|(?:AKIA|ASIA)[0-9A-Z]{16}|xox[abposr]-[0-9A-Za-z-]{10,}"
)
_SECRET_QUERY = re.compile(r"(?i)([?&](?:api_?key|key|token|access_token|secret|password|sig)=)[^&\\s'\\"]+")
_BEARER = re.compile(r"(?i)(bearer\\s+)[A-Za-z0-9._~+/=-]{8,}")
_ASSIGNED = re.compile(r"(?i)\\b((?:api[_-]?key|token|secret|password|passwd|pwd)\\s*[=:]\\s*)(\\S+)")
_URL_USERINFO = re.compile(r"(?i)\\b([a-z][a-z0-9+.-]*://)[^/\\s:@]+:[^/\\s@]+@")
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}")


def _mask_assigned(match: re.Match[str]) -> str:
    \"\"\"Mask the value of a `key=value` secret, leaving `Authorization: Bearer` to the Bearer rule.

    Args:
        match: An `_ASSIGNED` match.

    Returns:
        The replacement text.
    \"\"\"
    return match.group(0) if match.group(2).lower().startswith("bearer") else match.group(1) + "***"


def redact(text: str) -> str:
    \"\"\"Mask credentials and e-mail addresses before a log line is written (SPEC-003 R2.6, RULE-CORE-012).

    Args:
        text: Log message.

    Returns:
        The message with token formats, URL query secrets and passwords, Bearer tokens, `key=value`
        secrets and e-mail addresses masked.
    \"\"\"
    text = _URL_USERINFO.sub(r"\\1***@", text)
    text = _BEARER.sub(r"\\1***", _SECRET_QUERY.sub(r"\\1***", _TOKENS.sub("***", text)))
    text = _ASSIGNED.sub(_mask_assigned, text)
    return _EMAIL.sub("[EMAIL]", text)


class RedactFilter(logging.Filter):
    \"\"\"Mask tokens in every log line, including uvicorn's HTTP access log.\"\"\"

    def filter(self, record: logging.LogRecord) -> bool:
        \"\"\"Replace the record's message with its redacted form.

        Args:
            record: Log record being emitted.

        Returns:
            Always True (nothing is filtered out).
        \"\"\"
        message = record.getMessage()
        cleaned = redact(message)
        if cleaned != message:
            record.msg, record.args = cleaned, None
        return True


def _log_uncaught(exc_type: type[BaseException], exc: BaseException, tb: TracebackType | None) -> None:
    \"\"\"Write an uncaught exception with its traceback to the log (Ctrl-C is left alone).

    Args:
        exc_type: Exception class.
        exc: Exception instance.
        tb: Traceback.
    \"\"\"
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc, tb)
        return
    logging.getLogger("uncaught").critical("uncaught exception", exc_info=(exc_type, exc, tb))


def _rotating(path: Path, max_mb: int, backups: int) -> RotatingFileHandler:
    \"\"\"Create a size-limited UTF-8 log file handler.

    Args:
        path: Log file path.
        max_mb: Size in MB before the file is rotated.
        backups: Number of old files to keep (`app.log.1` ...).

    Returns:
        The file handler.
    \"\"\"
    return RotatingFileHandler(path, maxBytes=max_mb * 1_000_000, backupCount=backups, encoding="utf-8")


def setup_logging(level: str = "INFO", log_dir: Path | None = None) -> str:
    \"\"\"Configure the root logger once per process and start a new run id.

    Args:
        level: Logging level name such as `DEBUG`, `INFO` or `WARNING`; unknown names fall back to `INFO`.
        log_dir: When given, also write `app.log` and `errors.log` there (outside the project).

    Returns:
        The run id written on every line of this run.
    \"\"\"
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if log_dir is not None:
        log_dir.mkdir(parents=True, exist_ok=True)
        errors = _rotating(log_dir / "errors.log", max_mb=2, backups=3)
        errors.setLevel(logging.WARNING)
        handlers += [_rotating(log_dir / "app.log", max_mb=5, backups=5), errors]
    formatter = logging.Formatter(LOG_FORMAT)
    for handler in handlers:
        handler.setFormatter(formatter)
        handler.addFilter(RunIdFilter())
        handler.addFilter(RedactFilter())
    logging.basicConfig(level=getattr(logging, level.upper(), logging.INFO), handlers=handlers, force=True)
    logging.captureWarnings(True)
    sys.excepthook = _log_uncaught
    run_id = new_run_id()
    _RUN_ID.set(run_id)
    python = sys.version.split()[0]
    logger.info("run started pid=%s python=%s log_dir=%s", os.getpid(), python, log_dir)
    return run_id
'''
