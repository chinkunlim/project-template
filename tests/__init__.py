"""Template test package with the TEST ISOLATION GUARD (SPEC-003 R2.4), template variant.

Lets `unittest discover -s tests -t .` import tests as `tests.<module>`, and blocks network
connections to anything except 127.0.0.1 / ::1 / localhost; child processes get `UV_OFFLINE=1` and never inherit `ALLOW_PUSH` (ISSUE-058).

Unlike the guard generated into new projects (`packs/security_pack.PY_TEST_GUARD`), this one does
NOT export `DATA_DIR`, `APP_SKIP_DOTENV`, `APP_ENV` or `LOG_TO_FILE`: the template's tests run
scaffolded projects as subprocesses, and those must behave exactly like a fresh project. Each test
creates its own temporary folders instead.
"""

from __future__ import annotations

import logging
import os
import socket
from typing import Any

logger = logging.getLogger(__name__)
LOCAL_HOSTS = {"127.0.0.1", "::1", "localhost"}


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

# Child processes are not covered by the socket guard above: make uv fail at once instead of
# downloading Python or packages for minutes (ISSUE-024, SPEC-010 R17). Everything the tests need is
# already in uv's cache; a test that needs the network must say so and mock it.
os.environ["UV_OFFLINE"] = "1"
# ISSUE-058: consent a shell granted (`ALLOW_PUSH=1 agentctl release ship`) must not leak into the tests that
# check pushes are refused without it; each test that needs consent sets it on its own command.
os.environ.pop("ALLOW_PUSH", None)
