"""Move an existing project into a new folder built from this template, keeping git history.

Purpose:
    Old projects should end up with the same structure, rules and tools as new ones.
    This tool prepares that move safely; the actual code changes are done afterwards by
    agents, batch by batch, with the `legacy-migration` skill:
      1. Clone the old repository into the new folder (git history is kept; the old
         project itself is never modified).
      2. `git mv` every old file into `legacy/` and commit, so `git log --follow` / blame
         still work after files are moved again.
      3. Apply the template (AGENTS.md, docs/, scripts/, skills, starter layout, hooks).
      4. Write `docs/migration/MIGRATION.md`: file inventory with suggested locations,
         ordered batches, dependency conversion commands, risks and completion criteria.
      5. Create one task card per batch and commit everything.
    An old folder that is not a git repository is copied into `legacy/` instead
    (secrets, virtualenvs and `node_modules` are never copied).

Modes (Flask projects):
    maintain (default) : the old project is finished; Flask stays allowed, only structure and
                         standards are brought up to date.
    develop            : the project will keep growing; every Flask route must be rewritten
                         to FastAPI (`flask` becomes a forbidden import, a conversion batch is
                         added, and `--verify` requires Flask to be gone).
    Switch later with `python3 scripts/agentctl.py migration --develop`.

Usage:
    `scripts/migrate_project.py` (see `entrypoints/migrate_cli.py`), the web page and the MCP
    server call `migrate()`.
"""

from __future__ import annotations

import logging
import re
import shutil
import sys
from pathlib import Path, PurePosixPath
from typing import Any

from project_template.adapters import process
from project_template.adapters.storage.fileio import atomic_write
from project_template.config.logging_setup import FILE_ONLY
from project_template.packs.common import slugify_package_name, write_file
from project_template.packs.migration_plan import (
    BATCH_TITLES,
    PlanContext,
    build_entries,
    data_moves,
    dependency_commands,
    env_keys,
    find_risks,
    group_batches,
    is_data_path,
    render_migration_md,
)
from project_template.packs.stack_config import data_dir_setting
from project_template.services.scaffold import ScaffoldOptions, scaffold_project

AGENT = "migrate_project"
COPY_IGNORE = shutil.ignore_patterns(
    ".git", ".venv", "venv", "env", "node_modules", "__pycache__", "*.pyc", ".DS_Store", "dist", "build",
    ".env", ".env.*", "*.pem", "*.key", ".clasprc.json", ".pytest_cache", ".mypy_cache", ".ruff_cache",
)
TRAILERS = f"Agent: {AGENT}\nCo-Authored-By: {AGENT} <agent+{AGENT}@local>"
logger = logging.getLogger(__name__)


def git(cwd: Path, *args: str, check: bool = True) -> str:
    """Run git in `cwd`.

    Args:
        cwd: Working directory.
        *args: Arguments after `git`.
        check: Raise `RuntimeError` on a non-zero exit code.

    Returns:
        Trimmed standard output.

    Raises:
        RuntimeError: When the command fails and `check` is True.
    """
    logger.debug("git %s (cwd=%s)", " ".join(args[:3]), cwd)
    res = process.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        level = logging.ERROR if check else logging.DEBUG
        logger.log(level, "git %s exit=%s: %s", " ".join(args[:3]), res.returncode, res.stderr.strip()[:300], extra=FILE_ONLY)
    if check and res.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {res.stderr.strip()}")
    return str(res.stdout).strip()


def is_repo_root(folder: Path) -> bool:
    """Tell whether `folder` is the top level of a git repository.

    Args:
        folder: Folder to inspect.

    Returns:
        True when `git rev-parse --show-toplevel` points at `folder`.
    """
    top = git(folder, "rev-parse", "--show-toplevel", check=False)
    return bool(top) and Path(top).resolve() == folder.resolve()


def detect_python_libraries(old: Path) -> set[str]:
    """Read normalised package names from the old project's dependency files.

    Args:
        old: Old project folder.

    Returns:
        Lower-case names with `_` → `-` (e.g. `flask`, `flask-sqlalchemy`, `alembic`).
    """
    text = ""
    for name in ("requirements.txt", "requirements-dev.txt", "pyproject.toml", "Pipfile", "setup.py"):
        path = old / name
        text += path.read_text(encoding="utf-8", errors="replace").lower() + "\n" if path.exists() else ""
    return {m.replace("_", "-") for m in re.findall(r"[a-z0-9][a-z0-9_.-]*", text)}


def detect_stack(old: Path, mode: str = "maintain") -> tuple[str, list[str]]:
    """Guess the base stack and add-ons from the old project's files.

    Args:
        old: Old project folder.
        mode: `maintain` or `develop`; develop-mode Flask projects get the FastAPI add-on.

    Returns:
        Tuple of base stack and add-ons (`web`, `gas`, `api`, `db`).
    """
    def has(pattern: str) -> bool:
        """Check whether any file outside dependency folders matches a glob.

        Args:
            pattern: Glob relative to the old project.

        Returns:
            True when at least one file matches.
        """
        return any("node_modules" not in p.parts and ".venv" not in p.parts for p in old.rglob(pattern))

    python = has("*.py") or (old / "requirements.txt").exists() or (old / "pyproject.toml").exists()
    gas = has("appsscript.json") or has("*.gs")
    web = has("*.html") or has("*.css")
    libs = detect_python_libraries(old)
    uses_db = bool(libs & {"sqlalchemy", "flask-sqlalchemy", "alembic", "flask-migrate"}) or (old / "alembic.ini").exists()
    api = "fastapi" in libs or ("flask" in libs and mode == "develop")
    if python:
        flags = (("web", web and not gas and "flask" not in libs), ("gas", gas), ("api", api), ("db", uses_db))
        return "python", [a for a, on in flags if on]
    if gas:
        return "gas", []
    return ("node", []) if (old / "package.json").exists() else ("generic", ["web"] if web else [])


def clone_with_history(old: Path, target: Path) -> dict[str, Any]:
    """Clone the old repository and move its files into `legacy/` (one commit).

    Args:
        old: Old repository root (must have no uncommitted changes).
        target: New project folder (must not exist yet).

    Returns:
        Source info: `path`, `origin`, `commit`, `history`.

    Raises:
        RuntimeError: When the old repository has uncommitted changes or git fails.
    """
    if git(old, "status", "--porcelain"):
        logger.warning("old project %s has uncommitted changes; migration stopped", old, extra=FILE_ONLY)
        raise RuntimeError("舊專案有未 commit 的修改，請先 commit 或 stash（未 commit 的內容不會被搬過去）。")
    origin = git(old, "remote", "get-url", "origin", check=False)
    logger.info("git clone %s -> %s", old, target)
    git(target.parent, "clone", "--quiet", "--no-hardlinks", str(old), str(target))
    git(target, "remote", "remove", "origin")
    if origin:
        git(target, "remote", "add", "origin", origin)
    commit = git(target, "rev-parse", "--short", "HEAD")
    data_paths = drop_data_files(target)
    (target / "legacy").mkdir()
    for entry in sorted(p.name for p in target.iterdir() if p.name not in (".git", "legacy")):
        git(target, "mv", "-k", entry, f"legacy/{entry}")
    logger.info("git mv %d entries into legacy/ (cloned at %s, %d data files dropped), committing",
                len(list((target / "legacy").iterdir())), commit, len(data_paths))
    git(target, "commit", "--no-verify", "-q", "-m", f"chore(migrate): move existing project into legacy/, data excluded [agent:{AGENT}]\n\n{TRAILERS}")
    return {"path": str(old), "origin": origin, "commit": commit, "history": "kept", "data_paths": data_paths}


def drop_data_files(target: Path) -> list[str]:
    """Remove tracked data files from the new clone (index and working copy).

    The old project keeps the only copy; `MIGRATION.md` lists how to copy it to DATA_DIR.

    Args:
        target: New project root (fresh clone).

    Returns:
        Old-project paths that were classified as data.
    """
    data_paths = [p for p in git(target, "ls-files").splitlines() if is_data_path(p)]
    for chunk_start in range(0, len(data_paths), 200):
        chunk = data_paths[chunk_start:chunk_start + 200]
        git(target, "rm", "-q", "--cached", "--", *chunk)
        for rel in chunk:
            (target / rel).unlink(missing_ok=True)
    for folder in sorted({PurePosixPath(p).parts[0] for p in data_paths}, reverse=True):
        path = target / folder
        if path.is_dir() and not any(p.is_file() for p in path.rglob("*")):
            shutil.rmtree(path)
    return data_paths


def copy_without_history(old: Path, target: Path) -> dict[str, Any]:
    """Copy a non-git project into `legacy/` (secrets and environments are skipped).

    Args:
        old: Old project folder.
        target: New project folder (must not exist yet).

    Returns:
        Source info: `path`, `origin`, `commit`, `history`.
    """
    data_paths = sorted(
        p.relative_to(old).as_posix() for p in old.rglob("*")
        if p.is_file() and is_data_path(p.relative_to(old).as_posix()) and not {".git", ".venv", "node_modules"} & set(p.parts)
    )
    logger.info("copy %s -> %s/legacy (not a git repo root: no history)", old, target)
    shutil.copytree(old, target / "legacy", ignore=lambda folder, names: skip_on_copy(old, Path(folder), names))
    git(target, "init", "-q", "-b", "main")
    return {"path": str(old), "origin": "", "commit": "", "history": "none", "data_paths": data_paths}


def skip_on_copy(old: Path, folder: Path, names: list[str]) -> set[str]:
    """Decide which entries `copytree` skips: secrets, environments and all data.

    Args:
        old: Old project root.
        folder: Folder being copied.
        names: Entry names inside `folder`.

    Returns:
        Names to skip.
    """
    skipped = set(COPY_IGNORE(str(folder), names))
    return skipped | {n for n in names if is_data_path((folder / n).relative_to(old).as_posix())}


def batch_paths(items: list[Any]) -> list[str]:
    """Collect the target folders of a batch for its task card.

    Args:
        items: Entries of one batch.

    Returns:
        Sorted folder paths (falls back to `legacy`).
    """
    folders = {e.target.split("（")[0].split(" ")[0] for e in items}
    return sorted(f for f in folders if "/" in f) or ["legacy"]


def create_batch_tasks(target: Path, batches: list[tuple[str, list[Any]]]) -> list[tuple[str, str, list[Any]]]:
    """Create one open task card per batch with `agent_task.py`.

    Args:
        target: New project root.
        batches: Output of `group_batches()`.

    Returns:
        `(batch, task_id, entries)` triples.
    """
    result = []
    for idx, (batch, items) in enumerate(batches, start=1):
        targets = batch_paths(items) if items else ["src"]
        title = f"遷移批次 {idx}：{BATCH_TITLES[batch]}"
        out = process.run(
            [sys.executable, ".agents/bin/agent_task.py", "create", title, "--paths", *targets, "legacy"],
            cwd=target, capture_output=True, text=True, check=True,
        ).stdout
        task_id = next((w.strip("`") for w in out.split() if w.strip("`").startswith("TASK-")), "TASK-?")
        result.append((batch, task_id, items))
    return result


def write_plan(target: Path, source: dict[str, Any]) -> int:
    """Inventory `legacy/`, create batch tasks and write `MIGRATION.md`.

    Args:
        target: New project root.
        source: Output of `clone_with_history()` / `copy_without_history()` plus `mode` and `uses_flask`.

    Returns:
        Number of legacy files.
    """
    tracked = git(target, "ls-files", "legacy", check=False).splitlines()
    files = tracked or sorted(p.relative_to(target).as_posix() for p in (target / "legacy").rglob("*") if p.is_file())
    ctx = PlanContext(pkg=slugify_package_name(target.name), uses_flask=source["uses_flask"] == "yes", mode=source["mode"])
    entries = build_entries(target, files, ctx)
    grouped = group_batches(entries)
    if ctx.uses_flask and ctx.mode == "develop" and not any(b == "flask" for b, _ in grouped):
        grouped.append(("flask", []))
    batches = create_batch_tasks(target, grouped)
    legacy = target / "legacy"
    data_dir = source.get("data_dir") or data_dir_setting(target, target.name)[0]  # relative to the new project
    risks = find_risks(target, entries)
    if source.get("data_paths") and source["history"] == "kept":
        risks.append(
            f"🟡 舊的 git 歷史仍含 {len(source['data_paths'])} 個資料檔（repo 體積大、可能有著作權資料）："
            "若要推送到 GitHub，先評估用 `git filter-repo` 清除歷史中的資料檔。"
        )
    extras = {
        "batches": batches, "deps": dependency_commands(legacy), "env_keys": env_keys(legacy), "risks": risks,
        "data_moves": data_moves(source.get("data_paths", []), source["path"], data_dir),
    }
    write_file(target / "docs" / "migration" / "MIGRATION.md", render_migration_md(source, entries, extras))
    return len(entries)


def set_forbidden_imports(target: Path, entries: list[str]) -> None:
    """Replace `[project_rules] forbidden_imports` in `.agents/project.toml`.

    Args:
        target: New project root.
        entries: New list (e.g. `[]` to allow Flask in maintain mode).
    """
    toml = target / ".agents" / "project.toml"
    value = "[" + ", ".join(f'"{e}"' for e in entries) + "]"
    text = re.sub(r"^forbidden_imports = .*$", lambda _m: f"forbidden_imports = {value}", toml.read_text(encoding="utf-8"), flags=re.M)
    atomic_write(toml, text)


def commit_all(target: Path, message: str) -> None:
    """Stage everything and commit (the versioned pre-commit hook runs).

    Args:
        target: New project root.
        message: Commit subject.

    Raises:
        RuntimeError: When the commit fails.
    """
    logger.info("git commit in %s: %s", target, message)
    git(target, "add", "-A")
    git(target, "commit", "-q", "-m", f"{message} [agent:{AGENT}]\n\n{TRAILERS}")


def _prepare_source(old: Path, target: Path, mode: str) -> dict[str, Any]:
    """Clone or copy `old` into `target/legacy/` and attach Flask detection flags.

    Args:
        old: Old project root folder.
        target: Newly created target project folder.
        mode: Migration mode (`maintain` or `develop`).

    Returns:
        Source metadata dictionary consumed by `write_plan()`.
    """
    if is_repo_root(old):
        source = clone_with_history(old, target)
    else:
        target.mkdir()
        source = copy_without_history(old, target)
    source.update({"mode": mode, "uses_flask": "yes" if "flask" in detect_python_libraries(old) else "no"})
    return source


def migrate(old: Path, target: Path, options: dict[str, Any]) -> int:
    """Run the whole preparation.

    Args:
        old: Old project folder.
        target: New project folder (must not exist).
        options: `stack`, `addons`, `name`, `skills`, `mode` (`maintain` / `develop`).

    Returns:
        Number of legacy files in the plan.

    Raises:
        FileExistsError: When `target` already exists.
        RuntimeError: When git operations fail.
    """
    if target.exists():
        logger.warning("migrate stopped: target already exists %s", target, extra=FILE_ONLY)
        raise FileExistsError(f"目標資料夾已存在：{target}")
    logger.info("migrate start %s -> %s options=%s", old, target, options)
    target.parent.mkdir(parents=True, exist_ok=True)
    mode = options.get("mode") or "maintain"
    detected_stack, detected_addons = detect_stack(old, mode)
    stack = options.get("stack") or detected_stack
    addons = options.get("addons") if options.get("addons") is not None else detected_addons
    source = _prepare_source(old, target, mode)
    project_name = options.get("name") or target.name
    scaffold_opts = ScaffoldOptions(
        stack=stack, addons=addons, extra_skills=sorted({"legacy-migration", *options.get("skills", [])}),
        init_git_repo=True, force=True, data_dir=options.get("data_dir"),
    )
    scaffold_project(target, project_name, scaffold_opts)
    source["data_dir"] = data_dir_setting(target, project_name, options.get("data_dir"))[0]
    if mode == "maintain":
        set_forbidden_imports(target, [])
    count = write_plan(target, source)
    process.run([sys.executable, ".agents/bin/update_tree.py"], cwd=target, capture_output=True, check=False)
    commit_all(target, f"chore(migrate): apply project template and migration plan ({count} legacy files)")
    logger.info("migrate done %s: stack=%s addons=%s mode=%s legacy_files=%d", target, stack, addons, mode, count)
    return count
