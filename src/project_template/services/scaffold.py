"""New-project bootstrapper: one command creates the standard structure for any project.

Purpose:
    Every new project starts with the same folders, documents, agent rules and tools,
    so you (and every AI agent) always know where things are:
      - `AGENTS.md` + `.agents/project.toml`  : rules and per-project settings (single source of truth)
      - Agent entry files                     : CLAUDE.md, GEMINI.md, Cursor/Windsurf/Copilot rules
      - `.agents/handoff/` + `.agents/tasks/`  : handoff board and task cards between agents
      - `docs/` skeleton                      : sessions, adr, known-issues, specs, architecture, standards
      - `.agents/bin/` + `.agents/hooks/`     : framework scripts (commit, closeout, doctor, ...) and git hooks
      - `scripts/agentctl.py`                 : the single entry point (the rest of `scripts/` is the project's)
      - `.agents/skills/`                     : core + stack-specific skills (optional ones on request)
      - `.github/workflows/ci.yml`            : CI running the same checks and tests on every push / PR
      - `.github/dependabot.yml`              : weekly update PRs for actions and packages
      - Language starter code                 : python / node / gas / go / rust / generic / mobile (Expo)
      - git repo with a version-controlled pre-commit hook (`core.hooksPath .agents/hooks`)

Usage:
    `scripts/init_project.py` (command line, see `entrypoints/init_cli.py`), the web page and
    the MCP server call `scaffold_project()`.
"""

from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from project_template.adapters.storage.fileio import atomic_write
from project_template.config.framework import (
    FRAMEWORK_VERSION,
    build_agents_md,
    debt_lib,
    dod_checklist,
    framework_file_map,
    install_files,
    load_catalog,
    scale_lib,
    select_skills,
    set_framework_table,
    template_source,
    write_lock,
)
from project_template.config.settings import TEMPLATE_ROOT, env_flag, env_value, env_without
from project_template.packs.docs_templates import docs_skeleton
from project_template.packs.language_packs import generate_stack_files
from project_template.packs.project_docs import (
    build_changelog_md,
    build_changelog_readme,
    build_handoff_md,
    build_readme_md,
)
from project_template.packs.security_pack import security_files
from project_template.packs.stack_config import (
    ADDON_CHOICES,
    STACK_CHOICES,
    build_ci_workflow,
    build_dependabot,
    build_env_example,
    build_gitignore,
    build_project_toml,
    data_dir_setting,
    experimental_parts,
    project_settings,
)
from project_template.services.web_launcher import allocate_http_port

__all__ = ["ADDON_CHOICES", "DEFAULT_DESCRIPTION", "SCALE_CHOICES", "STACK_CHOICES", "ScaffoldOptions", "dod_checklist",
           "scaffold_project", "skill_catalog"]
SCALE_CHOICES = scale_lib.SCALES

logger = logging.getLogger(__name__)

DEFAULT_DESCRIPTION = "AI-assisted software project with standard structure and agent handoff."


@dataclass(frozen=True)
class ScaffoldOptions:
    """Parameters controlling how a new project is scaffolded.

    Attributes:
        stack: One of `STACK_CHOICES` (`both` / `all` are aliases for python + add-ons).
        addons: Add-ons from `ADDON_CHOICES`.
        description: One-line project description.
        extra_skills: Optional skills to add on top of core and stack skills.
        timezone: IANA time zone for GAS; detected from this computer when omitted.
        license_kind: `MIT` writes a LICENSE file; `none` (default) grants no license.
        init_git_repo: Initialise git, set `core.hooksPath` and make the first commit.
        force: Allow scaffolding into a non-empty folder (no automatic commit then).
        data_dir: Explicit data folder; None defaults to `../../projects-data/<name>`.
        http_port: Explicit HTTP port for `--with api`; auto-allocated when None.
        scale: Project scale `feature` / `module` / `system` (ADR-006); decides the files it gets.
        framework_mode: `vendored` (framework copied in) or `external` (shared cache, SPEC-018);
            `init_project.py` defaults to `external`, direct callers keep `vendored`.
    """

    stack: str = "python"
    addons: list[str] | None = None
    description: str = DEFAULT_DESCRIPTION
    extra_skills: list[str] | None = None
    timezone: str | None = None
    license_kind: str = "none"
    init_git_repo: bool = True
    force: bool = False
    data_dir: Path | None = None
    http_port: int | None = None
    scale: str = "system"
    framework_mode: str = "vendored"


def _write_file(path: Path, content: str) -> None:
    """Write a UTF-8 text file, creating parent folders.

    Args:
        path: Destination file.
        content: Text to write.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(path, content)


def ensure_target_is_safe(target_dir: Path, force: bool) -> bool:
    """Refuse to scaffold into a non-empty directory unless `force` is set.

    Args:
        target_dir: Directory that will receive the project.
        force: Allow writing into a non-empty directory (existing files may be overwritten).

    Returns:
        True when the directory already contained files (so no automatic initial commit).

    Raises:
        FileExistsError: When the directory is not empty and `force` is False.
    """
    existing = [p for p in target_dir.iterdir() if p.name not in (".DS_Store",)] if target_dir.exists() else []
    if existing and not force:
        names = ", ".join(p.name for p in existing[:5])
        raise FileExistsError(f"Target directory is not empty ({names}...). Use --force to write into it anyway.")
    return bool(existing)


def write_project_documents(target_dir: Path, project_name: str, settings: dict[str, Any], extras: dict[str, Any]) -> None:
    """Write configuration, rule documents, CI, the handoff board and the docs skeleton.

    Args:
        target_dir: Project root directory.
        project_name: Project name.
        settings: Output of `project_settings()`.
        extras: Dict with `description`, `skills`, optional `data_dir`, and optional `http_port`.
    """
    langs = settings["languages"]
    http_port = int(extras.get("http_port") or 8000)
    files = {
        ".agents/project.toml": build_project_toml(project_name, settings, extras["description"], extras["skills"]),
        ".agents/handoff/LATEST.md": build_handoff_md(FRAMEWORK_VERSION),
        "AGENTS.md": build_agents_md(project_name, extras["description"], langs),
        "README.md": build_readme_md(project_name, extras["description"], settings),
        "CHANGELOG.md": build_changelog_md(project_name, FRAMEWORK_VERSION),
        "changelog.d/_TEMPLATE.md": build_changelog_readme(),
        ".gitignore": build_gitignore(langs),
        ".env.example": build_env_example(project_name, langs, extras.get("data_dir", ""), http_port=http_port),
        ".github/workflows/ci.yml": build_ci_workflow(settings),
        ".github/dependabot.yml": build_dependabot(settings),
        **docs_skeleton(),
        **security_files(project_name),
    }
    for rel, content in files.items():
        _write_file(target_dir / rel, content)


def detect_timezone() -> str:
    """Return this computer's IANA time zone (used for GAS `appsscript.json`).

    Returns:
        A name such as `Asia/Taipei`; `UTC` when it cannot be determined.
    """
    env_tz = env_value("TZ")
    if "/" in env_tz:
        return env_tz
    try:
        target = os.path.realpath("/etc/localtime")
    except OSError:
        logger.debug("cannot resolve /etc/localtime; using UTC")
        return "UTC"
    return target.split("zoneinfo/", 1)[1] if "zoneinfo/" in target else "UTC"


def lock_python_dependencies(target_dir: Path) -> None:
    """Create `uv.lock` so every computer installs exactly the same versions.

    Skipped (with a hint) when uv is missing or offline; set `TEMPLATE_SKIP_UV_LOCK=1`
    to skip on purpose (used by the template's own tests).

    Args:
        target_dir: Project root directory.
    """
    if not (target_dir / "pyproject.toml").exists() or env_flag("TEMPLATE_SKIP_UV_LOCK"):
        return
    uv = shutil.which("uv")
    if not uv:
        logger.warning("⚠️ 找不到 uv：請安裝 uv（https://docs.astral.sh/uv/）後執行 `uv lock`。")
        return
    res = subprocess.run([uv, "lock"], cwd=target_dir, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        logger.warning("⚠️ `uv lock` 未完成（可能離線），之後在專案內執行 `uv lock`：%s", res.stderr.strip()[:200])


def run_generators(target_dir: Path) -> None:
    """Run the initial generators: agent entry files and the directory tree.

    Args:
        target_dir: Project root directory.

    Raises:
        subprocess.CalledProcessError: When a generator fails.
    """
    for script in ("sync_agent_adapters.py", "update_tree.py"):
        subprocess.run([sys.executable, str(target_dir / ".agents" / "bin" / script)], cwd=target_dir, check=True, capture_output=True)


def init_git(target_dir: Path, initial_commit: bool) -> None:
    """Create the git repository, activate the versioned hooks, and make the first commit.

    Args:
        target_dir: Project root directory.
        initial_commit: Create the `chore(init)` commit (skipped for pre-existing folders).
    """
    if not (target_dir / ".git").exists():
        subprocess.run(["git", "init", "-b", "main"], cwd=target_dir, check=False, capture_output=True)
    subprocess.run(["git", "config", "core.hooksPath", ".agents/hooks"], cwd=target_dir, check=False, capture_output=True)
    if not initial_commit:
        return
    subprocess.run(["git", "add", "-A"], cwd=target_dir, check=False, capture_output=True)
    message = (
        f"chore(init): scaffold project v0.1.0 (framework v{FRAMEWORK_VERSION}) [agent:init_project]\n\n"
        "Agent: init_project\nVersion: v0.1.0\nCo-Authored-By: init_project <agent+init_project@local>"
    )
    res = subprocess.run(["git", "commit", "-m", message], cwd=target_dir, check=False, capture_output=True, text=True)
    if res.returncode != 0:
        logger.warning("⚠️ 初始 commit 未完成（請檢查 git user.name / user.email）：%s", res.stderr.strip()[:200])


def framework_cache_root() -> Path:
    """Folder holding one framework copy per version, the same place `scripts/agentctl.py` looks.

    Returns:
        `AGENTCTL_CACHE`, or `~/.cache/agentctl` (SPEC-009 R2.2).
    """
    return Path(env_value("AGENTCTL_CACHE") or Path.home() / ".cache" / "agentctl")


def template_matches_tag(template_root: Path, version: str) -> bool:
    """Whether the template's `.agents/bin` and `.agents/lib` equal tag `v<version>` (no changes, no extra files).

    Args:
        template_root: The template repository.
        version: Framework version.

    Returns:
        True only when git reports no difference and no untracked files there (False also when the tag is missing).
    """
    parts = [".agents/bin", ".agents/lib"]
    same = subprocess.run(
        ["git", "diff", "--quiet", f"v{version}", "--", *parts], cwd=template_root, capture_output=True, check=False
    )
    extra = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard", "--", *parts],
        cwd=template_root, capture_output=True, text=True, check=False,
    )
    return same.returncode == 0 and extra.returncode == 0 and not extra.stdout.strip()


def seed_framework_cache(template_root: Path, version: str, cache: Path) -> bool:
    """Copy the template's own framework into the shared cache when it equals tag `v<version>` (SPEC-018 R4).

    Args:
        template_root: The template repository.
        version: Framework version the new project locks.
        cache: Cache root (`<cache>/<version>` is filled).

    Returns:
        True when the cache now holds that version; False when the template's framework differs
        from the tag (changed or untracked files, or no such tag), so it must be fetched instead.
    """
    dest = cache / version
    if (dest / "bin" / "agentctl.py").is_file():
        return True
    if not template_matches_tag(template_root, version):
        logger.info("framework cache not seeded: template differs from v%s", version)
        return False
    stage = cache / f".{version}-seed-{os.getpid()}"
    shutil.rmtree(stage, ignore_errors=True)
    for part in ("bin", "lib"):
        shutil.copytree(template_root / ".agents" / part, stage / part, ignore=shutil.ignore_patterns("__pycache__"))
    try:
        stage.rename(dest)
    except OSError as exc:  # another process filled it first
        logger.info("framework cache already filled by another process: %s", exc)
        shutil.rmtree(stage, ignore_errors=True)
    logger.info("framework cache seeded version=%s", version)
    return (dest / "bin" / "agentctl.py").is_file()


def use_external_framework(target_dir: Path) -> bool:
    """Move a freshly scaffolded project to the external framework mode, or keep it vendored (SPEC-018 R3-R5).

    Args:
        target_dir: Project root, before its first commit.

    Returns:
        True when the project is now external; False when the framework could not be found (it stays vendored).
    """
    seed_framework_cache(TEMPLATE_ROOT, FRAMEWORK_VERSION, framework_cache_root())
    env = env_without("AGENTCTL_PROJECT_ROOT", "AGENTCTL_FRAMEWORK_DIR")
    res = subprocess.run(
        [sys.executable, "scripts/agentctl.py", "framework", "mode", "external", "--yes"],
        cwd=target_dir, env=env, capture_output=True, text=True, check=False,
    )
    if res.returncode == 0:
        logger.info("new project uses the external framework mode target=%s", target_dir)
        return True
    reason = (res.stderr.strip().splitlines() or ["未知原因"])[-1][:200]
    hint = "之後可執行 python3 scripts/agentctl.py framework mode external --yes"
    logger.warning("⚠️ 取不到框架 v%s（%s），這個專案先用 vendored；%s", FRAMEWORK_VERSION, reason, hint)
    return False


def _write_private_dotenv(target_dir: Path, data_value: str) -> None:
    """Write untracked `.env` when `DATA_DIR` points to an external drive.

    Args:
        target_dir: Project root directory.
        data_value: Absolute POSIX path for `DATA_DIR`.
    """
    example = (target_dir / ".env.example").read_text(encoding="utf-8")
    _write_file(target_dir / ".env", re.sub(r"^DATA_DIR=.*$", f"DATA_DIR={data_value}", example, flags=re.M))


def _resolve_options(options: ScaffoldOptions | None, kwargs: dict[str, Any]) -> ScaffoldOptions:
    """Merge an explicit `ScaffoldOptions` instance with legacy keyword overrides.

    Args:
        options: Pre-built `ScaffoldOptions` object, or None.
        kwargs: Legacy keyword fields accepted by `scaffold_project()`.

    Returns:
        Effective `ScaffoldOptions` instance.
    """
    base = options or ScaffoldOptions()
    return replace(base, **kwargs) if kwargs else base


def _attach_web_metadata(project_name: str, target_dir: Path, settings: dict[str, Any], requested_port: int | None) -> int:
    """Allocate a non-colliding HTTP port and set `[web]` metadata when `api` add-on is active.

    Args:
        project_name: Project name.
        target_dir: Resolved project root directory.
        settings: Mutable settings dictionary from `project_settings()`.
        requested_port: Optional caller-specified port override.

    Returns:
        Effective HTTP port (8000 when `api` is not enabled).
    """
    if "api" not in settings["addons"]:
        return 8000
    http_port = allocate_http_port(target_dir.parent, requested_port)
    dist = re.sub(r"[^a-z0-9-]+", "-", project_name.lower()).strip("-") or "app"
    settings["web_port"] = http_port
    settings["web_command"] = ["uv", "run", f"{dist}-server"]
    return http_port


def record_debt_ceilings(target_dir: Path, source_roots: list[str]) -> None:
    """Start `[quality.ceilings]` at the generated code's own debt counts (SPEC-003 R6.3).

    Args:
        target_dir: Project root directory.
        source_roots: `[architecture] source_roots` of the project.
    """
    counts = debt_lib.count_project(target_dir, [target_dir / r for r in source_roots])
    toml = target_dir / ".agents" / "project.toml"
    lines = ["", "[quality.ceilings]", "# Technical debt that may only go down (SPEC-003 R6.3): lower a number when the count drops"]
    lines += [f"{kind} = {counts[kind]}" for kind in debt_lib.KINDS]
    atomic_write(toml, toml.read_text(encoding="utf-8").rstrip("\n") + "\n" + "\n".join(lines) + "\n")
    logger.debug("debt ceilings for %s: %s", target_dir, counts)


def _finalize_scaffold(
    target_dir: Path,
    project_name: str,
    opts: ScaffoldOptions,
    state: dict[str, Any],
) -> list[str]:
    """Install framework files, generate stack templates, lock deps, run sync, and init git.

    Args:
        target_dir: Resolved project root directory.
        project_name: Project name.
        opts: Resolved `ScaffoldOptions`.
        state: Mutable dict holding `settings`, `http_port`, and `pre_existing` flag.

    Returns:
        Installed skill names.
    """
    settings, http_port, pre_existing = state["settings"], int(state["http_port"]), bool(state["pre_existing"])
    skills = select_skills(load_catalog(TEMPLATE_ROOT), settings["languages"], opts.extra_skills or [])
    data_value, shareable = data_dir_setting(target_dir, project_name, opts.data_dir)
    extras = {"description": opts.description, "skills": skills, "data_dir": data_value if shareable else "", "http_port": http_port}
    write_project_documents(target_dir, project_name, settings, extras)
    if not shareable:
        _write_private_dotenv(target_dir, data_value)
    installed = install_files(target_dir, framework_file_map(TEMPLATE_ROOT, skills))
    scale_lib.add_missing_files(target_dir, sorted(scale_lib.required_files(target_dir, {}, settings["scale"])), project_name)
    plan_template = target_dir / ".agents" / "skills" / "multi-role-plan" / "assets" / "_PLAN_TEMPLATE.md"
    if plan_template.is_file():  # SPEC-003 R4.7: projects may edit their own copy
        _write_file(target_dir / "docs" / "plans" / "_PLAN_TEMPLATE.md", plan_template.read_text(encoding="utf-8"))
    stack_opts = {"description": opts.description, "timezone": opts.timezone or detect_timezone(), "license": opts.license_kind, "http_port": str(http_port)}
    generate_stack_files(target_dir, project_name, settings, stack_opts)
    write_lock(target_dir, TEMPLATE_ROOT, FRAMEWORK_VERSION, skills, installed)
    set_framework_table(target_dir, mode="vendored", source=template_source(TEMPLATE_ROOT))  # SPEC-009 R2.1, R2.6
    record_debt_ceilings(target_dir, settings["source_roots"])
    lock_python_dependencies(target_dir)
    run_generators(target_dir)
    _place_framework_and_commit(target_dir, opts, pre_existing)
    return skills


def _place_framework_and_commit(target_dir: Path, opts: ScaffoldOptions, pre_existing: bool) -> None:
    """Switch to the external framework when asked (before the first commit), then set up git.

    Args:
        target_dir: Project root.
        opts: Scaffold options (`framework_mode`, `init_git_repo`).
        pre_existing: The folder existed before, so no first commit is made.
    """
    if opts.framework_mode == "external":
        use_external_framework(target_dir)
    if opts.init_git_repo:
        init_git(target_dir, initial_commit=not pre_existing)


def scaffold_project(
    target_dir: Path,
    project_name: str,
    options: ScaffoldOptions | None = None,
    **kwargs: Any,
) -> list[str]:
    """Create a complete project in `target_dir`.

    Args:
        target_dir: Destination folder (created when missing; must be empty unless `force`).
        project_name: Project name used in documents and package names.
        options: `ScaffoldOptions` bundling stack, add-ons, skills, timezone, git, data dir, and port.
        kwargs: Legacy keyword overrides matching `ScaffoldOptions` fields.

    Returns:
        Installed skill names.

    Raises:
        FileExistsError: When `target_dir` is not empty and `force` is False.
        ValueError: When an unknown skill is requested.
    """
    opts = _resolve_options(options, kwargs)
    target_dir = target_dir.resolve()
    pre_existing = ensure_target_is_safe(target_dir, opts.force)
    settings = project_settings(project_name, opts.stack, opts.addons)
    experimental = experimental_parts(opts.stack, opts.addons)
    if experimental:  # ADR-021: available but unmaintained
        logger.warning("⚠️ 實驗性、未維護的模組：%s（ADR-021；沒有專案在用，出問題不擋發版）", "、".join(experimental))
    settings["scale"] = scale_lib.validate(opts.scale)
    http_port = _attach_web_metadata(project_name, target_dir, settings, opts.http_port)
    target_dir.mkdir(parents=True, exist_ok=True)
    return _finalize_scaffold(
        target_dir,
        project_name,
        opts,
        {"settings": settings, "http_port": http_port, "pre_existing": pre_existing},
    )


def skill_catalog() -> list[tuple[str, dict[str, Any]]]:
    """List the template's skills, grouped by tier.

    Returns:
        `(name, metadata)` pairs sorted by tier, then name.
    """
    return sorted(load_catalog(TEMPLATE_ROOT).items(), key=lambda kv: (kv[1].get("tier", ""), kv[0]))
