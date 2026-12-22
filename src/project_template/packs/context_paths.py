"""Default `[context.paths]` of a new project: the manual rules shown per folder (SPEC-010 R5).

Purpose:
    Rules only an agent can judge are listed where they apply: in the folder's generated
    `CLAUDE.md` and in `commit` / `check --changed` output (`.agents/lib/path_rules.py`).
    Tools check the rest, so each folder gets only a handful of rules.
"""

from __future__ import annotations

import json
import logging
from typing import Any

logger = logging.getLogger(__name__)

# Manual rules per folder (SPEC-010 R5): the few an agent must judge there; tools check the rest.
SERVICES_RULES = ["RULE-CODE-020", "RULE-CODE-021", "RULE-CODE-023", "RULE-CODE-026", "RULE-ARCH-001", "RULE-ARCH-008", "RULE-CODE-033"]
ADAPTERS_RULES = ["RULE-ARCH-002", "RULE-CODE-022", "RULE-CODE-081", "RULE-CODE-085"]
# RULE-WEB-002 / 023 / 034 are checked by code-review-guard (SPEC-011 R17), so they are not listed here
HTTP_RULES = ["RULE-WEB-003", "RULE-WEB-004", "RULE-WEB-006", "RULE-WEB-010", "RULE-WEB-020", "RULE-WEB-021", "RULE-WEB-024"]
DB_RULES = ["RULE-WEB-030", "RULE-WEB-032", "RULE-WEB-033", "RULE-WEB-035", "RULE-WEB-036"]
UI_RULES = ["RULE-UI-001", "RULE-UI-002", "RULE-UI-003", "RULE-UI-004", "RULE-UI-010"]


def default_context_paths(settings: dict[str, Any]) -> dict[str, list[str]]:
    """Default `[context.paths]` for a new project, by stack and add-ons (SPEC-010 R5).

    Args:
        settings: Output of `project_settings()` (`base`, `addons`, `source_roots`).

    Returns:
        Path pattern -> rule IDs; empty for stacks without a Python package.
    """
    package = next((r for r in settings.get("source_roots", []) if r.startswith("src/")), "")
    if settings.get("base") != "python" or not package:
        return {}
    addons = set(settings.get("addons", []))
    paths = {f"{package}/services/**": SERVICES_RULES, f"{package}/adapters/**": ADAPTERS_RULES}
    if "api" in addons:
        paths[f"{package}/entrypoints/**"] = HTTP_RULES
    if "db" in addons:
        paths[f"{package}/adapters/db/**"] = DB_RULES
    if "web" in addons:
        paths["web/**"] = UI_RULES
    return paths


def context_paths_toml(settings: dict[str, Any]) -> str:
    """Render the `[context.paths]` table for `.agents/project.toml`.

    Args:
        settings: Output of `project_settings()`.

    Returns:
        TOML text starting with a blank line, or "" when there is nothing to add.
    """
    paths = default_context_paths(settings)
    if not paths:
        return ""
    lines = ["", "[context.paths]", "# Path -> manual rules (or standards files) shown in nested CLAUDE.md, commit and check --changed;",
             "# add your own patterns here (a second [context.paths] table is a TOML error)"]
    lines += [f"{json.dumps(pattern)} = {json.dumps(values)}" for pattern, values in paths.items()]
    return "\n".join(lines) + "\n"
