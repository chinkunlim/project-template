"""Extra `AppConfig` fields that add-ons put into the generated `config/settings.py`.

Purpose:
    Each add-on contributes `(attribute docs, field definitions, loads from the environment)`.
    The API platform and data platform fields come from their packs (one source with their
    `.env.example` lines); `{http_port}` is replaced with the project's port.
"""
from __future__ import annotations

import logging

from project_template.packs.api_platform_pack import SETTINGS_DOCS, SETTINGS_FIELDS, SETTINGS_LOADS
from project_template.packs.db_platform_pack import SETTINGS_DB

logger = logging.getLogger(__name__)

EXTRA_SETTINGS = {
    "api": (
        "\n        http_host: Address the HTTP server binds to (127.0.0.1 only; never 0.0.0.0).\n        http_port: HTTP server port."
        "\n        http_allowed_hosts: Extra accepted Host names, e.g. host.docker.internal (Docker)."
        "\n        http_allowed_origins: Web pages that may call the API (Open WebUI: http://127.0.0.1:8080)." + SETTINGS_DOCS,
        '\n    http_host: str = "127.0.0.1"\n    http_port: int = {http_port}'
        '\n    http_allowed_hosts: tuple[str, ...] = ()\n    http_allowed_origins: tuple[str, ...] = ("http://127.0.0.1:8080",)' + SETTINGS_FIELDS,
        '\n        http_host=os.environ.get("HTTP_HOST", "127.0.0.1").strip(),\n        http_port=int(os.environ.get("HTTP_PORT", "{http_port}")),'
        '\n        http_allowed_hosts=_csv(os.environ.get("HTTP_ALLOWED_HOSTS", "")),'
        '\n        http_allowed_origins=_csv(os.environ.get("HTTP_ALLOWED_ORIGINS", "http://127.0.0.1:8080")),' + SETTINGS_LOADS,
    ),
    "ollama": (
        "\n        ollama_model: Local model name, e.g. `qwen2.5`.\n        ollama_timeout_seconds: Timeout for one model call.",
        '\n    ollama_model: str = "qwen2.5"\n    ollama_timeout_seconds: int = 120',
        '\n        ollama_model=os.environ.get("OLLAMA_MODEL", "qwen2.5").strip(),'
        '\n        ollama_timeout_seconds=int(os.environ.get("OLLAMA_TIMEOUT_SECONDS", "120")),',
    ),
    "db": (
        "\n        database_url: SQLAlchemy URL; SQLite file `<data_dir>/db/app.db` by default." + SETTINGS_DB[0],
        '\n    database_url: str = "sqlite://"' + SETTINGS_DB[1],
        '\n        database_url=os.environ.get("DATABASE_URL", "").strip() or f"sqlite:///{data_dir / \'db\' / \'app.db\'}",' + SETTINGS_DB[2],
    ),
}
