#!/usr/bin/env python3
"""Security baseline files every new project starts with (SPEC-003 phase 2).

Purpose:
    Day-one security checklist for `new_project` (R2.1, R2.3, R2.4, R2.8): `Brewfile` with
    gitleaks, the project `.gitleaks.toml` and the Python test isolation guard
    `tests/__init__.py`. The `.gitignore` entries live in `stack_files.GITIGNORE_COMMON`; `.env`
    permissions are tightened by `agentctl doctor --fix` and again by `config.settings` at startup.
    `SECURITY.md` depends on the project scale and visibility, so it comes from
    `.agents/lib/scale_templates/` (`scale.required_files`).
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

BREWFILE = """# System tools for this project (check: `agentctl doctor`; install: `brew bundle --file Brewfile`).
# gitleaks: pre-push scan of outgoing commits for secrets and personal data (SPEC-003 R2.1)
brew "gitleaks"
"""

GITLEAKS_TOML = """# Project gitleaks config (SPEC-003 R2.1). The framework rules live in .agents/lib/gitleaks-base.toml;
# add project-only rules or allowlists below. Confirmed false positives: fingerprint in .gitleaksignore.
[extend]
path = ".agents/lib/gitleaks-base.toml"
"""

PY_TEST_GUARD = '''"""Test package with the TEST ISOLATION GUARD (SPEC-003 R2.4). Keep this file.

`python -m unittest discover -s tests -t .` imports this package before any test module, so
every test run:
    - points `DATA_DIR` and `CREDENTIALS_DIR` at a fresh temporary folder (real data and
      credentials are never read or written);
    - sets `APP_SKIP_DOTENV=1`, so `config.settings` never reads the real `.env`;
    - sets `APP_ENV=test` and `LOG_TO_FILE=false`;
    - blocks network connections to anything except 127.0.0.1 / ::1 / localhost. A test that
      needs a remote service must use a recorded fixture or a mock.
"""

from __future__ import annotations

import atexit
import logging
import os
import shutil
import socket
import tempfile
from typing import Any

logger = logging.getLogger(__name__)
LOCAL_HOSTS = {"127.0.0.1", "::1", "localhost"}
_TMP = tempfile.mkdtemp(prefix="tests-isolated-")
atexit.register(shutil.rmtree, _TMP, True)
os.environ.update(
    {
        "DATA_DIR": os.path.join(_TMP, "data"),
        "CREDENTIALS_DIR": os.path.join(_TMP, "credentials"),
        "APP_SKIP_DOTENV": "1",
        "APP_ENV": "test",
        "LOG_TO_FILE": "false",
    }
)


class ExternalNetworkBlocked(ConnectionRefusedError):
    """Raised when a test tries to reach a host other than this computer.

    An `OSError` subclass, so `socket.create_connection` and HTTP clients close the socket as usual.
    """


def _check_address(sock: socket.socket, address: Any) -> None:
    """Refuse non-local IP connections.

    Args:
        sock: Socket being connected.
        address: Target address; `(host, port, ...)` for IP sockets.

    Raises:
        ExternalNetworkBlocked: When the host is not 127.0.0.1 / ::1 / localhost.
    """
    if sock.family in (socket.AF_INET, socket.AF_INET6) and isinstance(address, tuple):
        if str(address[0]) not in LOCAL_HOSTS:
            logger.warning("blocked external connection in tests host=%s", address[0])
            raise ExternalNetworkBlocked(f"tests may not connect to {address[0]}: use a fixture or mock")


_REAL_CONNECT = socket.socket.connect
_REAL_CONNECT_EX = socket.socket.connect_ex


def _guarded_connect(self: socket.socket, address: Any) -> None:
    """`socket.connect` that only allows local hosts.

    Args:
        self: Socket being connected.
        address: Target address.
    """
    _check_address(self, address)
    _REAL_CONNECT(self, address)


def _guarded_connect_ex(self: socket.socket, address: Any) -> int:
    """`socket.connect_ex` that only allows local hosts.

    Args:
        self: Socket being connected.
        address: Target address.

    Returns:
        The error indicator of the real `connect_ex`.
    """
    _check_address(self, address)
    return _REAL_CONNECT_EX(self, address)


socket.socket.connect = _guarded_connect  # type: ignore[method-assign]
socket.socket.connect_ex = _guarded_connect_ex  # type: ignore[method-assign]
'''


GITLEAKSIGNORE = """# Confirmed false positives of the pre-push secret scan (gitleaks), one per line:
#   <commit>:<file>:<rule>:<line>   (the fingerprint printed by the scan)
# Only for values you have checked are NOT real secrets (test samples, examples). Write why above each line.
# A real secret is never ignored: remove it from history and revoke it (docs/standards/security/baseline.md).
"""


def security_files(project_name: str) -> dict[str, str]:
    """Return the security baseline files of a new project.

    Args:
        project_name: Project name (for the log line).

    Returns:
        Mapping of repo-relative path -> file content.
    """
    logger.debug("security baseline files for %s", project_name)
    return {
        "Brewfile": BREWFILE,
        ".gitleaks.toml": GITLEAKS_TOML,
        ".gitleaksignore": GITLEAKSIGNORE,
    }
