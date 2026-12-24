"""Undo the last framework update of a project (`update_all --revert`; third review, operations).

Purpose:
    When an update breaks a project, the fix used to be a hand-written `git revert`. `last_update()` finds
    the project's newest `chore(framework): update to vX` commit; `revert()` reverts it with a new commit
    through the project's own `agentctl commit` (history is never rewritten, nothing is pushed). Only a
    clean project is reverted, so the revert is its own diff.
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

from project_template.adapters import process

logger = logging.getLogger(__name__)

UPDATE_PREFIX = "chore(framework): update to v"


def _git(project: Path, *args: str) -> process.CompletedProcess[str]:
    """Run git in a project.

    Args:
        project: Project root.
        *args: git arguments.

    Returns:
        The finished process.
    """
    return process.run(["git", *args], cwd=project, capture_output=True, text=True, check=False)


def last_update(project: Path) -> tuple[str, str] | None:
    """The newest framework update commit of a project.

    Args:
        project: Project root.

    Returns:
        `(commit, subject)`, or None when the project has no update commit.
    """
    res = _git(project, "log", "--format=%H%x09%s", "-n", "200")
    for line in res.stdout.splitlines():
        commit, _, subject = line.partition("\t")
        if subject.startswith(UPDATE_PREFIX):
            return commit, subject
    return None


def _commit(project: Path, message: str) -> bool:
    """Commit the staged revert through the project's own `agentctl commit`.

    Args:
        project: Project root.
        message: Commit message.

    Returns:
        True when the commit was made.
    """
    reason = "rollback of a framework update"
    argv = [sys.executable, "scripts/agentctl.py", "commit", "--agent", "update_all", "--bump", "none", "--force-all"]
    argv += ["--no-issue", reason, "--no-adr", reason, "-m", message]
    return process.run(argv, cwd=project, capture_output=True, text=True, check=False).returncode == 0


def revert(project: Path) -> str:
    """Revert the project's newest framework update with a new local commit.

    Args:
        project: Project root.

    Returns:
        Status text for the summary table.
    """
    found = last_update(project)
    if found is None:
        return "⏭️ 沒有框架更新的 commit"
    if _git(project, "status", "--porcelain").stdout.strip():
        return "⏭️ 略過：有未 commit 的修改，先 commit 再還原"
    commit, subject = found
    res = _git(project, "revert", "--no-commit", commit)
    if res.returncode != 0:
        _git(project, "revert", "--abort")
        logger.warning("revert failed in %s: %s", project, res.stderr.strip()[-200:])
        return f"⚠️ 無法自動還原 {commit[:8]}（之後的修改改到同一些檔案）；請手動處理"
    if not _commit(project, f"revert(framework): undo {subject.removeprefix('chore(framework): ')}"):
        _git(project, "revert", "--abort")
        return "⚠️ 還原後的 commit 失敗（看 pre-commit 訊息），已放棄還原"
    logger.info("reverted %s in %s", commit[:8], project)
    return f"✅ 已還原 {subject.removeprefix('chore(framework): ')}（新 commit，未推送）"
