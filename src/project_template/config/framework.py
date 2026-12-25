"""The framework library (`.agents/lib`) as seen by the template's own code.

Purpose:
    `framework_install`, `project_config` and `agents_md` live in `.agents/lib` because every project receives
    them. Importing them through this module guarantees `.agents/lib` is on `sys.path` first
    (`settings` adds it), whatever order the importing module's imports are sorted in.
"""
# ruff: noqa: I001 - the import order below is the point of this module
from __future__ import annotations

from project_template.config import settings as _settings  # noqa: F401 - puts .agents/lib on sys.path

from framework_install import (  # noqa: E402
    framework_file_map,
    install_files,
    load_catalog,
    select_skills,
    set_framework_table,
    template_source,
    write_lock,
)
from project_config import FRAMEWORK_VERSION, parse_toml  # noqa: E402
import debt as debt_lib  # noqa: E402
from agents_md import build_agents_md  # noqa: E402
import scale as scale_lib  # noqa: E402
from dod import checklist as dod_checklist  # noqa: E402
import redaction  # noqa: E402
import review_roles  # noqa: E402

__all__ = ["FRAMEWORK_VERSION", "build_agents_md", "debt_lib", "dod_checklist", "framework_file_map", "install_files", "load_catalog", "parse_toml",
           "redaction", "review_roles", "scale_lib", "select_skills", "set_framework_table", "template_source", "write_lock"]
