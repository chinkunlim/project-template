"""Running external commands (git, uv, agentctl, project servers) for the services layer (SPEC-022 R3).

Purpose:
    RULE-ARCH-001 keeps the services layer free of direct I/O: it decides, an adapter does. Services used to
    call `subprocess` themselves in eleven modules. They now call this module, which is the one place
    external commands are started: every command is logged (program and working folder, never the full
    argument list, which can hold paths or secrets), and tests can replace `run` / `Popen` in one spot.
    The names mirror `subprocess`, so call sites read the same.
"""
from __future__ import annotations

import logging
import subprocess
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

PIPE = subprocess.PIPE
STDOUT = subprocess.STDOUT
DEVNULL = subprocess.DEVNULL
CompletedProcess = subprocess.CompletedProcess
CalledProcessError = subprocess.CalledProcessError
TimeoutExpired = subprocess.TimeoutExpired
Process = subprocess.Popen  # the type of a started command (for annotations)


def _program(argv: Any) -> str:
    """The program name of a command, for the log.

    Args:
        argv: The command (list or string).

    Returns:
        The first word's file name.
    """
    first = argv[0] if isinstance(argv, (list, tuple)) and argv else str(argv).split(" ", 1)[0]
    return Path(str(first)).name


def run(argv: Any, **kwargs: Any) -> subprocess.CompletedProcess[Any]:
    """Run a command to completion (same arguments as `subprocess.run`).

    Args:
        argv: The command.
        **kwargs: `subprocess.run` options (`cwd`, `capture_output`, `text`, `check`, `timeout`, `env`…).

    Returns:
        The finished process.
    """
    logger.debug("run %s cwd=%s", _program(argv), kwargs.get("cwd", "."))
    return subprocess.run(argv, **kwargs)  # noqa: S603  # the services build these argument lists themselves


def Popen(argv: Any, **kwargs: Any) -> subprocess.Popen[Any]:  # noqa: N802  # mirrors subprocess.Popen
    """Start a command and return at once (same arguments as `subprocess.Popen`).

    Args:
        argv: The command.
        **kwargs: `subprocess.Popen` options.

    Returns:
        The running process.
    """
    logger.debug("start %s cwd=%s", _program(argv), kwargs.get("cwd", "."))
    return subprocess.Popen(argv, **kwargs)  # noqa: S603  # the services build these argument lists themselves
