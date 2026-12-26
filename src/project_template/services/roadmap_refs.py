"""Keep ROADMAP rows written by update_all free of record ids the project does not have (ISSUE-078).

Framework check messages may cite the template's own records (`ADR-024`); copied into a project's ROADMAP
they become broken links that fail the project's `docs check`.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)

RECORD_REF_RE = re.compile(r"\b(ADR|SPEC|ISSUE|PLAN)-(\d{3})\b")
RECORD_FOLDERS = {"ADR": "docs/adr", "SPEC": "docs/specs", "ISSUE": "docs/known-issues", "PLAN": "docs/plans"}


def drop_foreign_refs(project: Path, text: str) -> str:
    """Remove record ids the project does not have from a check message (ISSUE-078).

    Framework messages may cite the template's own records (`ADR-024`); copied into the project's ROADMAP
    they become broken links that fail `docs check`.

    Args:
        project: Project root.
        text: Message text.

    Returns:
        The text without `ADR-NNN` / `SPEC-NNN` / `ISSUE-NNN` / `PLAN-NNN` ids missing from the project, and
        without the brackets or separators they leave behind.
    """
    def keep(match: re.Match[str]) -> str:
        """Keep an id only when the project has that record.

        Args:
            match: An `RECORD_REF_RE` match.

        Returns:
            The id, or "".
        """
        folder = project / RECORD_FOLDERS[match.group(1)]
        return match.group(0) if any(folder.glob(f"{match.group(2)}-*.md")) else ""

    cleaned = RECORD_REF_RE.sub(keep, text)
    cleaned = re.sub(r"（[、,\s]*）|\([,\s]*\)", "", cleaned)
    return re.sub(r"（[、,\s]+|[、,\s]+）", lambda m: "（" if m.group(0).startswith("（") else "）", cleaned)
