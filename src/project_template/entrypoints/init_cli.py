"""Command line for creating a new project (`python3 scripts/init_project.py`).

Purpose:
    Parses the options, calls `services.scaffold.scaffold_project()`, records the project in
    the local registry and prints the next step.

Usage:
    python3 scripts/init_project.py --target ~/Desktop/projects/my_app --stack python
    python3 scripts/init_project.py --target ~/Desktop/projects/app --stack python --with web gas
    python3 scripts/init_project.py --target ~/Desktop/projects/web --stack node --skills legacy-migration
    python3 scripts/init_project.py --list-skills
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from project_template.adapters.project_registry import register as register_project
from project_template.config.logging_setup import FILE_ONLY, run_command
from project_template.packs.stack_config import ADDON_CHOICES, STACK_CHOICES
from project_template.services.scaffold import (
    DEFAULT_DESCRIPTION,
    SCALE_CHOICES,
    ScaffoldOptions,
    dod_checklist,
    scaffold_project,
    skill_catalog,
)

logger = logging.getLogger(__name__)


def print_skill_list() -> None:
    """Print the skill catalog grouped by tier."""
    for name, meta in skill_catalog():
        stacks = f" [{', '.join(meta.get('stacks', []))}]" if meta.get("stacks") else ""
        print(f"{meta.get('tier', '?'):<9} {name:<22}{stacks} — {meta.get('trigger', '')}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments.

    Args:
        argv: Arguments to parse; defaults to `sys.argv[1:]`.

    Returns:
        Parsed arguments.
    """
    parser = argparse.ArgumentParser(description="建立標準結構的新專案（文件、資料夾、Agent 規則與工具）")
    parser.add_argument("--target", help="新專案資料夾路徑")
    parser.add_argument("--name", default=None, help="專案名稱（預設為資料夾名稱）")
    parser.add_argument(
        "--stack", choices=STACK_CHOICES, default="python",
        help="主要語言（預設 python；both = python+web，all = python+web+gas，mobile = 只有手機 App）",
    )
    parser.add_argument(
        "--with", dest="addons", nargs="*", choices=ADDON_CHOICES, default=[],
        help="附加：web、gas、mobile、api（FastAPI）、db、ollama、evals",
    )
    parser.add_argument("--timezone", default=None, help="GAS 時區（預設讀取這台電腦，例如 Asia/Taipei）")
    parser.add_argument("--license", default="none", choices=["none", "MIT"], help="授權：MIT 會產生 LICENSE（預設不授權）")
    parser.add_argument("--description", default=DEFAULT_DESCRIPTION, help="一句話專案描述")
    parser.add_argument("--skills", nargs="*", default=[], help="額外安裝的 optional skills（例如 legacy-migration）")
    parser.add_argument("--list-skills", action="store_true", help="列出可用 skills 後結束")
    parser.add_argument("--no-git", action="store_true", help="不建立 git repo 與初始 commit")
    parser.add_argument(
        "--data-dir", default=None,
        help="資料資料夾（預設 ../../projects-data/<名稱>）；同一顆硬碟會存成相對路徑，外接硬碟只寫進 .env",
    )
    parser.add_argument("--http-port", type=int, default=None, help="FastAPI 本機埠號（--with api 時未指定會自動選不衝突埠號）")
    add_layout_options(parser)
    args = parser.parse_args(argv)
    if not args.list_skills and not args.target:
        parser.error("--target is required")
    return args


def add_layout_options(parser: argparse.ArgumentParser) -> None:
    """Add the options deciding where the framework goes, overwriting, and the project scale.

    Args:
        parser: The `init_project.py` parser.
    """
    parser.add_argument(
        "--framework", default="external", choices=["external", "vendored"],
        help="框架放哪裡：external＝專案外的共用快取（預設，SPEC-018）；vendored＝複製進專案",
    )
    parser.add_argument("--force", action="store_true", help="允許寫入非空資料夾（可能覆蓋同名檔案）")
    parser.add_argument(
        "--scale", choices=SCALE_CHOICES, default="system",
        help="專案規模：feature（一個功能）、module（一個模組）、system（完整系統，預設）；之後可用 agentctl scale set 調整",
    )


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point.

    Args:
        argv: Arguments to parse; defaults to `sys.argv[1:]`.

    Returns:
        Process exit code.
    """
    return run_command("init_project", _main, argv)


def _main(argv: list[str] | None) -> int:
    """Do the work of `main()` (logging is already set up).

    Args:
        argv: Arguments to parse; None = `sys.argv[1:]`.

    Returns:
        Process exit code.
    """
    args = parse_args(argv)
    if args.list_skills:
        print_skill_list()
        return 0
    target_dir = Path(args.target).expanduser().resolve()
    project_name = args.name or target_dir.name
    try:
        skills = scaffold_project(target_dir, project_name, options_from(args))
    except (FileExistsError, ValueError) as exc:
        logger.warning("init refused %s: %s", target_dir, exc, extra=FILE_ONLY)
        print(f"❌ {exc}", file=sys.stderr)
        return 1
    logger.info("created %s stack=%s addons=%s skills=%s", target_dir, args.stack, args.addons, skills)
    extras = f" + {', '.join(args.addons)}" if args.addons else ""
    print(f"✅ 已建立 '{project_name}' (stack={args.stack}{extras}, skills={', '.join(skills)})：{target_dir}")
    external = not (target_dir / ".agents" / "bin").is_dir()
    print("   框架：external（放在專案外的共用快取，SPEC-018）" if external else "   框架：vendored（複製在專案的 .agents/bin、.agents/lib）")
    register_project(target_dir, "init")
    print_next_steps(args.scale)
    return 0


def options_from(args: argparse.Namespace) -> ScaffoldOptions:
    """Turn parsed arguments into scaffold options.

    Args:
        args: Output of `parse_args()`.

    Returns:
        The options.
    """
    return ScaffoldOptions(
        stack=args.stack,
        addons=args.addons,
        description=args.description,
        extra_skills=args.skills,
        timezone=args.timezone,
        license_kind=args.license,
        init_git_repo=not args.no_git,
        force=args.force,
        data_dir=Path(args.data_dir) if args.data_dir else None,
        http_port=args.http_port,
        scale=args.scale,
        framework_mode=args.framework,
    )


def print_next_steps(scale: str) -> None:
    """Print the completion definition of the scale and what to do next.

    Args:
        scale: Project scale.
    """
    print(f"📐 專案規模 {scale} 的完成定義（agentctl finish 會逐項檢查）：")
    for line in dod_checklist(scale):
        print(f"   {line}")
    print("   下一步：cd 進去後執行 `python3 scripts/agentctl.py status`")
