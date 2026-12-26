"""Write one row per release into the template's fleet update log (ISSUE-079).

Purpose:
    `docs/FLEET_UPDATE_LOG.md` records which projects got each framework release. It was written by hand
    and fell four releases behind, so `update_all --apply` now adds the row itself: the projects that
    were updated, and the ones skipped or left with problems in the notes column. A later batch of the
    same release joins that row, and update_all commits the file locally so the template stays clean
    (ISSUE-080, user decision).
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Protocol

from project_template.adapters.storage.fileio import atomic_write

logger = logging.getLogger(__name__)


class PlanLike(Protocol):
    """What the log needs from an update plan (`update_all.ProjectPlan`)."""

    path: Path
    status: str


def _cell(text: str) -> str:
    """Make text safe inside a Markdown table cell.

    Args:
        text: Any text.

    Returns:
        The text with `|` and line breaks replaced.
    """
    return text.replace("|", "／").replace("\n", " ").strip()


def _merge(cell: str, items: list[str], sep: str, empty: str) -> str:
    """Add items to a cell's list, keeping the order and skipping ones already there.

    Args:
        cell: Current cell text.
        items: Items to add.
        sep: Separator between items.
        empty: The cell's text when it lists nothing.

    Returns:
        The merged cell text.
    """
    current = [x for x in cell.strip().split(sep) if x and x != empty]
    merged = current + [x for x in items if x not in current]
    return sep.join(merged) or empty


def _split(plans: Sequence[PlanLike]) -> tuple[list[str], list[str]]:
    """Sort a batch into updated projects and notes for the rest.

    Args:
        plans: Every project's plan with its final status.

    Returns:
        `(updated names, "<project>：<status>" notes)`; up-to-date projects are left out.
    """
    updated: list[str] = []
    others: list[str] = []
    for plan in plans:
        if plan.status.startswith("✅"):
            updated.append(_cell(plan.path.name))
        elif plan.status and plan.status != "已是最新":
            others.append(_cell(f"{plan.path.name}：{plan.status}"))
    return updated, others


def _row_index(lines: list[str], version: str) -> int | None:
    """Find the row of one version.

    Args:
        lines: Log lines.
        version: Version without `v`.

    Returns:
        Its index, or None.
    """
    for index, line in enumerate(lines):
        if f"| v{version} |" in line:
            return index
    return None


def _merged_row(line: str, updated: list[str], others: list[str]) -> str | None:
    """Merge a later batch into an existing version row.

    Args:
        line: The existing row.
        updated: Projects updated in this batch.
        others: `<project>：<status>` notes for the rest of this batch.

    Returns:
        The new row, or None when the row is not a log row or nothing changes.
    """
    cells = line.split("|")
    if len(cells) < 8:
        return None
    merged = _merge(cells[4], updated, "、", "（無）")
    done = set(merged.split("、"))
    kept = [x for x in cells[6].strip().split("；") if x.split("：")[0] not in done]  # updated later: no longer "other"
    new_others = _merge("；".join(kept), [x for x in others if x.split("：")[0] not in done], "；", "-")
    if (f" {merged} ", f" {new_others} ") == (cells[4], cells[6]):
        return None
    cells[4], cells[6] = f" {merged} ", f" {new_others} "
    return "|".join(cells)


def add_row(log: Path, version: str, plans: Sequence[PlanLike], day: str | None = None) -> bool:
    """Add the row for one release, or merge a later batch of the same release into it (ISSUE-080).

    Args:
        log: `docs/FLEET_UPDATE_LOG.md`.
        version: Framework version the projects were updated to (without `v`).
        plans: Every project's plan with its final status.
        day: Date `YYYY-MM-DD`; defaults to today.

    Returns:
        True when the log changed; False when the file is missing or already lists everything.
    """
    if not log.is_file():
        return False
    updated, others = _split(plans)
    lines = log.read_text(encoding="utf-8").rstrip("\n").split("\n")
    index = _row_index(lines, version)
    new_row = (f"| {day or date.today().isoformat()} | v{version} | 見 CHANGELOG.md v{version} | "
               f"{'、'.join(updated) or '（無）'} | 待使用者同意 | {'；'.join(others) or '-'} |")
    row = new_row if index is None else _merged_row(lines[index], updated, others)
    if row is None:
        return False
    if index is None:
        lines.append(row)
    else:
        lines[index] = row
    atomic_write(log, "\n".join(lines) + "\n")
    logger.info("fleet log row for v%s now lists %d updated in this run", version, len(updated))
    return True
