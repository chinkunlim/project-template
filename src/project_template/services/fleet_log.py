"""Write one row per release into the template's fleet update log (ISSUE-079).

Purpose:
    `docs/FLEET_UPDATE_LOG.md` records which projects got each framework release. It was written by hand
    and fell four releases behind, so `update_all --apply` now adds the row itself: the projects that
    were updated, and the ones skipped or left with problems in the notes column.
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


def add_row(log: Path, version: str, plans: Sequence[PlanLike], day: str | None = None) -> bool:
    """Append the row for one release unless the log already has it.

    Args:
        log: `docs/FLEET_UPDATE_LOG.md`.
        version: Framework version the projects were updated to (without `v`).
        plans: Every project's plan with its final status.
        day: Date `YYYY-MM-DD`; defaults to today.

    Returns:
        True when a row was added; False when the file is missing or already lists the version.
    """
    if not log.is_file():
        return False
    text = log.read_text(encoding="utf-8")
    if f"| v{version} |" in text:
        return False
    updated = [p.path.name for p in plans if p.status.startswith("✅")]
    others = [f"{p.path.name}：{p.status}" for p in plans if p.status and not p.status.startswith("✅")
              and p.status != "已是最新"]
    row = (f"| {day or date.today().isoformat()} | v{version} | 見 CHANGELOG.md v{version} | "
           f"{_cell('、'.join(updated) or '（無）')} | 待使用者同意 | {_cell('；'.join(others) or '-')} |")
    atomic_write(log, text.rstrip("\n") + "\n" + row + "\n")
    logger.info("fleet log row added for v%s (%d updated)", version, len(updated))
    return True
