"""Fleet health for the hub: how far behind, CI colour, stuck, lifecycle (SPEC-022 R5).

Purpose:
    The third review found that a stuck project (gemini sat on v3.21.1 for a day) and red CI on main
    (video-studio, wk13) were only noticed by hand. `health()` adds four facts to each overview row and
    `problem_first()` sorts rows that need attention to the top. It only reads: fixing stays with
    `update_all` (`--only`, `--revert`, lifecycle).
"""
from __future__ import annotations

import logging
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from project_template.adapters import github_ci, process
from project_template.config.settings import TEMPLATE_ROOT
from project_template.services.fleet_select import AUTOSAVE_PREFIXES, dirty_paths, lifecycle

logger = logging.getLogger(__name__)
VERSION_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")


def release_versions(template: Path = TEMPLATE_ROOT) -> list[tuple[int, int, int]]:
    """The template's release versions, from its `vX.Y.Z` tags.

    Args:
        template: Template repository.

    Returns:
        Sorted version tuples.
    """
    res = process.run(["git", "tag", "--list", "v*"], cwd=template, capture_output=True, text=True, check=False)
    found = [VERSION_RE.match(tag.strip()) for tag in res.stdout.splitlines()]
    return sorted(tuple(int(part) for part in m.groups()) for m in found if m)  # type: ignore[misc]


def version_lag(version: str, releases: list[tuple[int, int, int]]) -> int:
    """How many template releases a project is behind.

    Args:
        version: The project's framework version (`3.21.1`).
        releases: `release_versions()`.

    Returns:
        The number of releases newer than the project's version (0 when unknown or current).
    """
    parts = VERSION_RE.match(f"v{version}")
    if not parts:
        return 0
    mine = tuple(int(p) for p in parts.groups())
    return len([r for r in releases if r > mine])


def stuck(project: Path) -> str:
    """Why a project cannot be updated as it is.

    Args:
        project: Project root.

    Returns:
        `autosave` (only conversation autosaves uncommitted), `changes` (other uncommitted files) or "".
    """
    paths = dirty_paths(project) or []
    if not paths:
        return ""
    return "autosave" if all(p.startswith(AUTOSAVE_PREFIXES) for p in paths) else "changes"


def health(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Add `version_lag`, `ci`, `stuck` and `lifecycle` to overview rows (CI is asked in parallel).

    Args:
        rows: `overview()` rows; rows whose folder is gone are left as they are.

    Returns:
        The same rows, extended.
    """
    releases = release_versions()
    present = [r for r in rows if r.get("exists")]
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda r: github_ci.latest(Path(r["path"])) if r.get("remote") else "none", present))
    for row, ci in zip(present, results, strict=True):
        project = Path(row["path"])
        row.update(version_lag=version_lag(str(row.get("version", "")), releases), ci=ci, stuck=stuck(project),
                   lifecycle=lifecycle(project) or "active")
    logger.info("fleet health rows=%d", len(present))
    return rows


def problem_first(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sort rows that need attention first: red CI, stuck, behind; then by name.

    Args:
        rows: Rows from `health()`.

    Returns:
        A new sorted list.
    """
    def needs(row: dict[str, Any]) -> int:
        """Rank a row: 0 needs attention, 1 fine.

        Args:
            row: One overview row.

        Returns:
            The rank.
        """
        bad = row.get("ci") == "failure" or row.get("stuck") or row.get("version_lag", 0) > 0
        return 0 if bad and row.get("lifecycle", "active") == "active" else 1

    return sorted(rows, key=lambda r: (needs(r), str(r.get("name", "")).lower()))
