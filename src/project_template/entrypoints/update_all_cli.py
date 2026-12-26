"""Command line for updating every project's framework at once (`python3 scripts/update_all.py`).

Purpose:
    Previews by default; with `--apply` asks once, then updates every clean project and commits
    the ones without conflicts whose `agentctl check` passes, or fails only on the project's own code
    (listed in its ROADMAP, SPEC-013). Nothing is pushed.

    Without folders it works on every tracked project: the folder that contains the template plus the
    registered projects (`.local/projects.json`) elsewhere. With folders it scans only those, unless
    `--registered` is given too.

Usage:
    python3 scripts/update_all.py                      # preview only (template's folder + registered projects)
    python3 scripts/update_all.py --apply              # asks once, then updates
    python3 scripts/update_all.py ~/work --registered --apply --yes --no-commit
    python3 scripts/update_all.py --only video-studio wk13 --apply   # 或 --exclude；lifecycle = paused／archived 的專案永遠略過
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from project_template.config.logging_setup import FILE_ONLY, run_command
from project_template.config.settings import TEMPLATE_ROOT
from project_template.services import fleet_log, fleet_rollback
from project_template.services.fleet_select import is_dirty, select_projects
from project_template.services.update_all import (
    DEFAULT_ROOT,
    ProjectPlan,
    agentctl,
    apply,
    classify,
    preview,
    render_table,
    tracked_projects,
)

logger = logging.getLogger(__name__)


def confirm(count: int) -> bool:
    """Ask the user once before changing projects.

    Args:
        count: Number of projects that will be updated.

    Returns:
        True when the user typed `y`.
    """
    try:
        return input(f"\n要更新以上 {count} 個專案嗎？(y/N) ").strip().lower() == "y"
    except EOFError:
        logger.debug("no input available (EOF); treating as no")
        return False


def main(argv: list[str] | None = None) -> int:
    """Preview (default) or apply the framework update for every project.

    Args:
        argv: Command-line arguments; defaults to `sys.argv[1:]`.

    Returns:
        0 on success, 1 when the template has uncommitted changes or an update failed.
    """
    return run_command("update_all", _main, argv)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    """Parse CLI options for batch framework update.

    Args:
        argv: Arguments list or None for `sys.argv[1:]`.

    Returns:
        Parsed CLI namespace.
    """
    parser = argparse.ArgumentParser(description="一次更新所有專案的框架（預設只預覽）")
    parser.add_argument("roots", nargs="*", help=f"放專案的資料夾（預設：母版所在的資料夾 {DEFAULT_ROOT}＋登記清單）")
    parser.add_argument("--registered", action="store_true", help="指定資料夾時，也加入登記清單中的專案（.local/projects.json）")
    parser.add_argument("--depth", type=int, default=3, help="專案最多在幾層子資料夾內（預設 3）")
    parser.add_argument("--apply", action="store_true", help="真的更新（預設只預覽）")
    parser.add_argument("--yes", action="store_true", help="不再詢問確認（搭配 --apply）")
    parser.add_argument("--no-commit", action="store_true", help="更新後不自動 commit")
    parser.add_argument("--only", nargs="+", metavar="專案", help="只處理這些專案（資料夾名稱或路徑）")
    parser.add_argument("--exclude", nargs="+", metavar="專案", help="不處理這些專案（資料夾名稱或路徑）")
    parser.add_argument("--revert", action="store_true", help="還原各專案最近一次框架更新（預覽；加 --apply 用新 commit 還原，不推送）")
    return parser.parse_args(argv)


def _revert(projects: list[Path], apply_it: bool) -> int:
    """Preview or undo each project's newest framework update (`--revert`).

    Args:
        projects: Selected project folders.
        apply_it: Revert (new local commits); False only lists what would be reverted.

    Returns:
        1 when a revert failed, else 0.
    """
    print(f"# 還原框架更新{'' if apply_it else '預覽'}（{len(projects)} 個專案）\n")
    failed = False
    for project in projects:
        found = fleet_rollback.last_update(project)
        if not apply_it:
            print(f"{project.name}: {found[1] + '（' + found[0][:8] + '）' if found else '沒有框架更新的 commit'}")
            continue
        status = fleet_rollback.revert(project)
        failed = failed or status.startswith("⚠️")
        print(f"{project.name}: {status}")
    if not apply_it:
        print("\n👉 確認後執行：python3 scripts/update_all.py --revert --apply（可加 --only 專案）")
    return 1 if failed else 0


def _main(argv: list[str] | None) -> int:
    """Do the work of `main()` (logging is already set up).

    Args:
        argv: Arguments to parse; None = `sys.argv[1:]`.

    Returns:
        Process exit code.
    """
    args = _parse_args(argv)
    if is_dirty(TEMPLATE_ROOT):
        logger.warning("update_all stopped: template has uncommitted changes", extra=FILE_ONLY)
        print("❌ 母版有未 commit 的修改：先 commit 母版，專案才能記錄拿到的是哪個版本。", file=sys.stderr)
        return 1
    roots = [Path(r) for r in args.roots] or [DEFAULT_ROOT]
    found = tracked_projects(roots, args.depth, registered=args.registered or not args.roots)
    projects = select_projects(found, args.only, args.exclude)
    if args.revert:
        return _revert(projects, args.apply)
    plans = [preview(p) for p in projects]
    ready = classify(plans)
    logger.info("update_all %d projects, %d ready, apply=%s", len(projects), len(ready), args.apply)
    print(f"# 框架更新{'' if args.apply else '預覽'}（{len(projects)} 個專案，{len(ready)} 個可更新）\n")
    print(render_table(plans))
    for p in plans:
        for rel in p.files["removed"]:
            print(f"🗑️ `{p.path.name}`：{rel} 已不在母版（更新時沒改過的刪除，改過的封存到 .agents/retired/）")
    if not args.apply or not ready:
        if ready:
            print("\n👉 確認後執行：python3 scripts/update_all.py --apply")
        return 0
    if not args.yes and not confirm(len(ready)):
        print("已取消，沒有修改任何專案。")
        return 0
    return _apply_all(plans, ready, commit=not args.no_commit)


def _apply_all(plans: list[ProjectPlan], ready: list[ProjectPlan], commit: bool) -> int:
    """Update the ready projects, print the result and add the fleet log row (ISSUE-079).

    Args:
        plans: Every project's plan (for the summary table and the log).
        ready: The projects to update.
        commit: Commit in each project when it is safe.

    Returns:
        1 when any update failed, else 0.
    """
    for p in ready:
        p.status = apply(p, commit=commit)
        print(f"{p.path.name}: {p.status}")
    print("\n" + render_table(plans))
    _record_fleet(ready[0].target, plans)
    return 1 if any(p.status.startswith("❌") for p in ready) else 0


def _record_fleet(version: str, plans: list[ProjectPlan]) -> None:
    """Write the fleet log row and commit it locally in the template (ISSUE-080, user decision; never pushed).

    Args:
        version: Framework version the projects were updated to.
        plans: Every project's plan with its final status.
    """
    if not fleet_log.add_row(TEMPLATE_ROOT / "docs" / "FLEET_UPDATE_LOG.md", version, plans):
        return
    message = f"docs(fleet): record the v{version} update"
    res = agentctl(TEMPLATE_ROOT, "commit", "--agent", "update_all", "--bump", "none",
                   "--paths", "docs/FLEET_UPDATE_LOG.md", "-m", message)
    done = "並在母版本機 commit（未推送）" if res.returncode == 0 else "，但母版 commit 失敗：請手動 commit"
    print(f"\n📝 已在 docs/FLEET_UPDATE_LOG.md 記錄 v{version}{done}；推送結果之後再補")
