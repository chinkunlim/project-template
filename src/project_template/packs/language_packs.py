#!/usr/bin/env python3
"""Starter-file generation entry point used by `services/scaffold.py`.

Purpose:
    Dispatches a base stack plus add-ons to the individual packs and re-exports the
    config builders, so callers only import from this module.

Packs:
    python_pack.py : Python 3.11 via uv (src/<pkg>/..., tests/, CLI, logging, ruff)
    web_pack.py    : `web/` plain HTML + CSS + JS (add-on)
    gas_pack.py    : Google Apps Script with Node tests and project-local clasp (stack or `gas/` add-on)
    mobile_pack.py : Expo (React Native + TypeScript) app for Android and iOS (`mobile/` add-on)
    other_packs.py : Node.js (with a shared logger module), generic
    go_pack.py     : Go (log/slog)
    rust_pack.py   : Rust (log crate)
    stack_config.py: stacks/add-ons -> project.toml, .gitignore, .env.example, CI workflow
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from project_template.packs.api_extras_pack import build_web_contracts_test
from project_template.packs.common import detect_node_toolchain, slugify_package_name, write_file
from project_template.packs.dx_pack import scaffold_dx_files
from project_template.packs.evals_pack import scaffold_evals_pack
from project_template.packs.gas_pack import scaffold_gas_pack
from project_template.packs.go_pack import scaffold_go_pack
from project_template.packs.mobile_pack import scaffold_mobile_pack
from project_template.packs.other_packs import scaffold_generic_pack, scaffold_node_pack
from project_template.packs.python_pack import scaffold_python_pack
from project_template.packs.rust_pack import scaffold_rust_pack
from project_template.packs.web_api_pack import scaffold_web_api_tools
from project_template.packs.web_pack import scaffold_web_pack

logger = logging.getLogger(__name__)


def _scaffold_addons(target_dir: Path, project_name: str, settings: dict[str, Any], gas_options: dict[str, str]) -> None:
    """Generate files for optional add-ons (`web`, `gas`, `mobile`, `evals`) and DX helpers.

    Args:
        target_dir: Project root directory.
        project_name: Project display name.
        settings: Output of `project_settings()`.
        gas_options: Timezone, license, description and pnpm version.
    """
    addons = settings["addons"]
    pkg = slugify_package_name(project_name)
    if "web" in addons:
        scaffold_web_pack(target_dir, project_name)
        if settings["base"] == "python" and "api" not in addons:
            write_file(target_dir / "tests" / "test_web_contracts.py", build_web_contracts_test(pkg, False, False))
        if settings["base"] == "python" and "api" in addons:  # acceptance server, browser E2E, snapshots, types
            scaffold_web_api_tools(target_dir, pkg, "db" in addons)
    if "gas" in addons:
        scaffold_gas_pack(target_dir / "gas", project_name, gas_options.get("description", ""), gas_options)
    if "mobile" in addons:
        scaffold_mobile_pack(target_dir, project_name, gas_options.get("pnpm", ""))
    if "evals" in addons:
        scaffold_evals_pack(target_dir)
    dist = re.sub(r"[^a-z0-9-]+", "-", project_name.lower()).strip("-") or "app"
    names = {"pkg": pkg, "dist": dist, "license": gas_options.get("license", "none")}
    scaffold_dx_files(target_dir, settings["languages"], names)


def generate_stack_files(target_dir: Path, project_name: str, settings: dict[str, Any], options: dict[str, str]) -> None:
    """Generate the starter files for the base stack and every add-on.

    Args:
        target_dir: Project root directory.
        project_name: Project name.
        settings: Output of `project_settings()` (uses `base` and `addons`).
        options: Extra values: `description`, `timezone` (IANA name for GAS), `license`
            (`MIT` / `none`), and optional `node` / `pnpm` versions (detected when omitted).
    """
    logger.debug("generate starter files stack=%s addons=%s in %s", settings["base"], settings["addons"], target_dir)
    base, description = settings["base"], options.get("description", "")
    uses_node = base in ("node", "gas") or bool({"gas", "mobile"} & set(settings["addons"]))
    toolchain = {**detect_node_toolchain(), **{k: v for k, v in options.items() if k in ("node", "pnpm") and v}} if uses_node else {}
    gas_options = {"timezone": options.get("timezone", "UTC"), "pnpm": toolchain.get("pnpm", ""), "description": description, "license": options.get("license", "none")}
    if uses_node:
        write_file(target_dir / ".nvmrc", toolchain["node"] + "\n")
    if base == "python":
        py_opts = {"addons": settings["addons"], "http_port": options.get("http_port", "8000")}
        scaffold_python_pack(target_dir, project_name, description, py_opts)
    elif base == "node":
        scaffold_node_pack(target_dir, project_name, description, toolchain.get("pnpm", ""))
    elif base == "gas":
        scaffold_gas_pack(target_dir, project_name, description, gas_options)
    elif base == "go":
        scaffold_go_pack(target_dir, project_name)
    elif base == "rust":
        scaffold_rust_pack(target_dir, project_name, description)
    elif "mobile" in settings["addons"]:
        write_file(target_dir / "VERSION", "0.1.0\n")  # app-only project: the code lives in mobile/
    else:
        scaffold_generic_pack(target_dir, project_name)
    _scaffold_addons(target_dir, project_name, settings, gas_options)
