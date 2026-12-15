"""Merge duplicate open feedback from every tracked project into one list (SPEC-003 R4.9 step 5, S53).

Purpose:
    Projects keep their own `docs/TEMPLATE_FEEDBACK.md`. Over time several of them ask for the
    same thing. This reads every `待決定` row, groups rows that are clearly the same (same source
    and similar title, or very similar title) by program, marks borderline pairs as "needs a
    judgement", suggests where each group belongs, and writes one report. It never edits a
    project: the user decides on the report, then the existing `update_feedback_status`
    (with confirm) writes the statuses back.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

from project_template.adapters.storage.fileio import atomic_write
from project_template.services.feedback import Suggestion, find_feedback_files, is_open, read_suggestions

logger = logging.getLogger(__name__)

SAME_TITLE = 0.8  # titles this similar are the same suggestion
SAME_SOURCE_TITLE = 0.55  # enough when the source is also the same
BORDERLINE = 0.45  # below the bar but close enough for a person or model to look at
DESTINATIONS = (
    (("skill", "流程", "步驟"), "skill"),
    (("選用", "pwa", "ipad", "pencil", "簡報", "github pages"), "選用模組"),
    (("檢查", "hook", "check", "擋下", "自動"), "母版規範（寫成檢查）"),
)


@dataclass
class Group:
    """Suggestions that ask for the same thing.

    Attributes:
        items: The rows, first one is the representative.
        borderline: Titles of other groups that are close but not merged (need a judgement).
    """

    items: list[Suggestion]
    borderline: list[str] = field(default_factory=list)


def title_of(item: Suggestion) -> str:
    """Comparable title of a suggestion.

    Args:
        item: One feedback row.

    Returns:
        Lower-case text before the first `：`, without numbers like `[TF-003]` and Markdown marks.
    """
    text = re.sub(r"\[TF-\d+\]|\*\*|`", "", item.text)
    return re.sub(r"\s+", "", text.split("：", 1)[0].split(":", 1)[0]).lower()


def same(a: Suggestion, b: Suggestion) -> tuple[bool, float]:
    """Decide whether two rows are the same suggestion.

    Args:
        a: First row.
        b: Second row.

    Returns:
        `(is_same, title_similarity)`.
    """
    ratio = SequenceMatcher(None, title_of(a), title_of(b)).ratio()
    same_source = bool(a.source.strip()) and re.sub(r"\s", "", a.source) == re.sub(r"\s", "", b.source)
    return ratio >= SAME_TITLE or (same_source and ratio >= SAME_SOURCE_TITLE), ratio


def group(items: list[Suggestion]) -> list[Group]:
    """Group duplicate rows (greedy, in date order).

    Args:
        items: Open suggestions from all projects.

    Returns:
        Groups, largest first.
    """
    groups: list[Group] = []
    for item in sorted(items, key=lambda s: (s.date, s.project)):
        scored = [(g, *same(g.items[0], item)) for g in groups]
        match = next((g for g, is_same, _r in scored if is_same), None)
        if match:
            match.items.append(item)
            continue
        new = Group([item])
        for g, _s, ratio in scored:
            if ratio >= BORDERLINE:
                new.borderline.append(g.items[0].text[:40])
        groups.append(new)
    return sorted(groups, key=lambda g: -len(g.items))


def destination(text: str) -> str:
    """Suggested home for a suggestion (the user decides).

    Args:
        text: Suggestion text.

    Returns:
        `母版規範`, `母版規範（寫成檢查）`, `選用模組` or `skill`.
    """
    lower = text.lower()
    return next((dest for words, dest in DESTINATIONS if any(w in lower for w in words)), "母版規範")


def render(groups: list[Group], scanned: int) -> str:
    """Markdown report of the consolidated list.

    Args:
        groups: Output of `group()`.
        scanned: Number of projects read.

    Returns:
        Report text.
    """
    total = sum(len(g.items) for g in groups)
    lines = [f"# 回饋整合清單（{date.today().isoformat()}）", "",
             f"掃描 {scanned} 個專案的待決定回饋 {total} 條，整合成 {len(groups)} 項。本清單不修改任何專案；",
             "決定後用 `update_feedback_status`（需 confirm）回寫各專案的狀態。", "",
             "| # | 建議 | 來源專案 | 建議去處 | 需要判斷 |", "|---|---|---|---|---|"]
    for n, g in enumerate(groups, 1):
        sources = "、".join(f"`{s.project}`（{s.date}）" for s in g.items)
        judge = "可能和：" + "；".join(g.borderline) if g.borderline else ""
        lines.append(f"| {n} | {g.items[0].text.replace('|', '／')} | {sources} | {destination(g.items[0].text)} | {judge} |")
    return "\n".join(lines) + "\n"


def consolidate(roots: list[Path], depth: int, out_dir: Path, registered: bool = True) -> tuple[Path, int, int]:
    """Read every project's open feedback and write the consolidated report.

    Args:
        roots: Folders that contain projects (registered projects are added).
        depth: How many folder levels below each root a project may sit.
        out_dir: Report folder, normally `DATA_DIR/reports`.
        registered: Also read projects registered in the template (`.local/projects.json`).

    Returns:
        `(report path, open rows, groups)`.
    """
    files = find_feedback_files(roots, depth, registered=registered)
    items = [s for f in files for s in read_suggestions(f) if is_open(s)]
    groups = group(items)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"feedback-consolidation-{date.today().isoformat()}.md"
    atomic_write(path, render(groups, len(files)))
    logger.info("feedback consolidated: %d rows -> %d groups (%s)", len(items), len(groups), path)
    return path, len(items), len(groups)
