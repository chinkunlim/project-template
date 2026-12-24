"""Which projects update_all touches: autosave-only changes, project lifecycle, --only / --exclude.

Purpose:
    update_all skips projects with uncommitted changes so every update is its own diff. Two cases are not
    the user's work and must not keep a project stuck: conversation autosave records under `docs/history/`
    (ISSUE-059), and projects the user paused or archived (`[project] lifecycle`). `select_projects` applies
    the CLI's `--only` / `--exclude`.
"""
from __future__ import annotations

import logging
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Any

from project_template.adapters import process

logger = logging.getLogger(__name__)

__all__ = ["ACTIVE_LIFECYCLES", "AUTOSAVE_PREFIXES", "commit_autosaves", "dirty_paths", "is_dirty", "lifecycle", "only_autosaves", "select_projects"]

AUTOSAVE_PREFIXES = ("docs/history/",)  # written by the PreCompact / SessionEnd autosave hook (SPEC-011)
ACTIVE_LIFECYCLES = ("", "active")


def is_dirty(path: Path) -> bool:
    """Tell whether a git working tree has uncommitted changes.

    Args:
        path: Repository root.

    Returns:
        True when `git status --porcelain` lists anything (or the folder is not a git repo).
    """
    paths = dirty_paths(path)
    return paths is None or bool(paths)


def dirty_paths(path: Path) -> list[str] | None:
    """The uncommitted paths of a git working tree.

    Args:
        path: Repository root.

    Returns:
        Repo-relative paths (an untracked folder ends with `/`), or None when the folder is not a git repo.
    """
    argv = ["git", "status", "--porcelain", "--untracked-files=all"]  # list files, not a collapsed `docs/` (ISSUE-063)
    res = process.run(argv, cwd=path, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        return None
    lines = [line for line in res.stdout.splitlines() if line.strip()]
    return [line[3:].strip().strip('"') for line in lines]


def only_autosaves(path: Path) -> bool:
    """Whether every uncommitted file is a conversation autosave record (ISSUE-059).

    Args:
        path: Repository root.

    Returns:
        True when something is uncommitted and all of it is below `AUTOSAVE_PREFIXES`.
    """
    paths = dirty_paths(path) or []
    return bool(paths) and all(p.startswith(AUTOSAVE_PREFIXES) for p in paths)


def lifecycle(project: Path) -> str:
    """The project's `[project] lifecycle` (`active` when unset): `paused` / `archived` are never updated.

    Args:
        project: Project root directory.

    Returns:
        The lifecycle text in lower case ("" when unset or unreadable).
    """
    try:
        data = tomllib.loads((project / ".agents" / "project.toml").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        logger.warning("lifecycle unreadable in %s: %s", project, exc)
        return ""
    return str(data.get("project", {}).get("lifecycle", "")).strip().lower()


def select_projects(projects: list[Path], only: list[str] | None, exclude: list[str] | None) -> list[Path]:
    """Keep the projects named by `--only` and drop those named by `--exclude` (folder names or paths).

    Args:
        projects: Tracked project folders.
        only: Names to keep; None or empty keeps all.
        exclude: Names to drop.

    Returns:
        The selected folders, in the same order.
    """
    def named(project: Path, names: list[str]) -> bool:
        """Whether a project matches one of the names.

        Args:
            project: Project folder.
            names: Folder names or paths.

        Returns:
            True on a match.
        """
        return any(n in (project.name, str(project)) or Path(n).expanduser().resolve() == project for n in names)

    picked = [p for p in projects if not only or named(p, only)]
    return [p for p in picked if not exclude or not named(p, exclude)]


def commit_autosaves(project: Path, commit: bool, agentctl: Callable[..., Any], is_dirty: Callable[[Path], bool]) -> str:
    """Commit a project's autosave records on their own before the framework update (ISSUE-059).

    Args:
        project: Project root directory.
        commit: The update may commit (`--no-commit` leaves the project alone instead).
        agentctl: Runs the project's own `scripts/agentctl.py` and returns the completed process.
        is_dirty: Tells whether the project still has uncommitted changes.

    Returns:
        "" when the records were committed and the tree is clean, else the status explaining why not.
    """
    if not commit:
        return "⏭️ 略過：只有對話自動存檔未提交，--no-commit 時不更新（先提交 docs/history/）"
    reason = "conversation autosave records"
    message = "docs(history): save the conversation records an autosave left uncommitted"
    args = ["commit", "--agent", "update_all", "--bump", "none", "--paths", *AUTOSAVE_PREFIXES]
    saved = agentctl(project, *args, "--no-issue", reason, "--no-adr", reason, "-m", message)
    if saved.returncode != 0 or is_dirty(project):
        logger.warning("autosave commit failed in %s", project)
        return "⚠️ 對話自動存檔提交失敗，未更新（在專案內提交 docs/history/ 後再更新）"
    logger.info("autosave records committed in %s", project)
    return ""
