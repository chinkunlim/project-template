#!/usr/bin/env python3
"""GitHub Release from the CHANGELOG section of a version (SPEC-003 R3.5, B13).

Purpose:
    `agentctl finish --tag` creates the local tag `vX.Y.Z`. After the user agrees to push and the
    tag is on GitHub, this turns the matching `## [X.Y.Z]` CHANGELOG section into the release
    notes. Without `--yes` it only prints the notes (dry-run). Publishing is an outward action:
    run it with `--yes` only when the user said so. It refuses when the tag is not on the remote.

Usage:
    python3 scripts/agentctl.py release             # latest tag, print notes only
    python3 scripts/agentctl.py release v1.2.0
    python3 scripts/agentctl.py release v1.2.0 --yes  # create the GitHub Release (after consent)
"""
from __future__ import annotations

import argparse
import logging
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]  # .agents/bin/<script> -> project root
logger = logging.getLogger(__name__)


def git(*args: str) -> str:
    """Run git quietly in the project.

    Args:
        *args: Arguments after `git`.

    Returns:
        Trimmed standard output ("" on failure).
    """
    res = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=False)
    return res.stdout.strip() if res.returncode == 0 else ""


def section_for(changelog: str, version: str) -> str:
    """The body of `## [version]` in a Keep-a-Changelog file.

    Args:
        changelog: CHANGELOG text.
        version: Version without the leading `v`.

    Returns:
        Section text without its heading ("" when missing).
    """
    match = re.search(rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## \[|\Z)", changelog, re.M | re.S)
    return match.group(1).strip() if match else ""


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point.

    Args:
        argv: Arguments; defaults to `sys.argv[1:]`.

    Returns:
        Process exit code.
    """
    parser = argparse.ArgumentParser(description="用 CHANGELOG 該版內容建立 GitHub Release（預設只預覽）")
    parser.add_argument("tag", nargs="?", default="", help="版本標籤（預設最新的 v*）")
    parser.add_argument("--yes", action="store_true", help="真的建立 GitHub Release（需使用者同意）")
    args = parser.parse_args(argv)
    tag = args.tag or git("tag", "--list", "v*", "--sort=-v:refname").split("\n")[0]
    if not tag:
        print("❌ 沒有版本標籤：先執行 agentctl finish --tag")
        return 1
    changelog = ROOT / "CHANGELOG.md"
    notes = section_for(changelog.read_text(encoding="utf-8") if changelog.is_file() else "", tag.lstrip("v"))
    if not notes:
        print(f"❌ CHANGELOG.md 沒有 ## [{tag.lstrip('v')}] 段落")
        return 1
    print(f"📝 {tag} 的發布說明：\n\n{notes}\n")
    if not args.yes:
        print(f"（預覽）使用者同意後執行：agentctl release {tag} --yes")
        return 0
    if not shutil.which("gh"):
        print("❌ 需要 GitHub CLI：brew install gh，再 gh auth login")
        return 1
    if not git("ls-remote", "--tags", "origin", f"refs/tags/{tag}"):
        print(f"❌ 遠端還沒有 {tag}：使用者同意推送後先 git push origin {tag}")
        return 1
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as fh:
        fh.write(notes)
    res = subprocess.run(["gh", "release", "create", tag, "--title", tag, "--notes-file", fh.name], cwd=ROOT, check=False)
    Path(fh.name).unlink(missing_ok=True)
    logger.info("gh release create %s -> %s", tag, res.returncode)
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
