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
    python3 scripts/agentctl.py release push          # preview the atomic push of the branch + release tag
    python3 scripts/agentctl.py release push --yes    # push both, then wait for CI (after consent; SPEC-004 R1.4)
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


def _version(tag: str) -> tuple[int, int, int] | None:
    """Numeric version of a release tag.

    Args:
        tag: Tag such as `v3.9.1`.

    Returns:
        `(major, minor, patch)`, or None for tags that are not plain `vX.Y.Z` releases.
    """
    match = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)", tag)
    return (int(match.group(1)), int(match.group(2)), int(match.group(3))) if match else None


def latest_flag(tag: str, tags: list[str]) -> str:
    """The `gh release create` flag that keeps GitHub's Latest label on the highest version (ISSUE-019).

    Args:
        tag: The tag whose Release is being created.
        tags: All tags in the repository.

    Returns:
        `--latest` when `tag` is the highest `vX.Y.Z`, otherwise `--latest=false`.
    """
    mine = _version(tag)
    versions = [v for v in (_version(t) for t in tags) if v is not None]
    highest = mine is not None and all(v <= mine for v in versions)
    return "--latest" if highest else "--latest=false"


def push_main(argv: list[str]) -> int:
    """`release push`: push the branch and the release tag together, then wait for CI (SPEC-004 R1.4, R1.5).

    Args:
        argv: Arguments after `push`.

    Returns:
        0 when pushed and CI passed (or not waited for), otherwise 1.
    """
    sys.path.insert(0, str(ROOT / ".agents" / "lib"))
    import release_tools  # noqa: E402

    parser = argparse.ArgumentParser(description="一次推送分支與發版 tag，再等 CI（預設只預覽）")
    parser.add_argument("--yes", action="store_true", help="真的推送（需使用者同意）")
    parser.add_argument("--no-wait", action="store_true", help="推送後不等 CI")
    args = parser.parse_args(argv)
    try:
        plan = release_tools.push_plan(ROOT)
    except release_tools.ReleaseError as exc:
        print(f"❌ {exc}")
        return 1
    print(f"🚀 將執行：{' '.join(plan['command'])}")
    if not args.yes:
        print("（預覽）使用者同意後執行：python3 scripts/agentctl.py release push --yes")
        return 0
    code, output = release_tools.push_release(ROOT, plan, env={"ALLOW_PUSH": "1"})
    print(output.strip())
    if code != 0:
        print("❌ 推送失敗，遠端沒有任何變更（--atomic）")
        return 1
    if args.no_wait:
        return 0
    ci = subprocess.run([sys.executable, str(ROOT / ".agents" / "bin" / "ci_status.py"), "--wait"], cwd=ROOT, check=False)
    if ci.returncode != 0:
        print(f"❌ CI 沒有通過。{release_tools.fix_forward_hint(plan['version'])}")
        return 1
    print(f"✅ {plan['tag']} 已推送且 CI 通過；要建立 GitHub Release：python3 scripts/agentctl.py release {plan['tag']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point.

    Args:
        argv: Arguments; defaults to `sys.argv[1:]`.

    Returns:
        Process exit code.
    """
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["push"]:
        return push_main(argv[1:])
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
    flag = latest_flag(tag, git("tag", "--list", "v*").split("\n"))
    cmd = ["gh", "release", "create", tag, "--title", tag, "--notes-file", fh.name, flag]
    res = subprocess.run(cmd, cwd=ROOT, check=False)
    Path(fh.name).unlink(missing_ok=True)
    logger.info("gh release create %s %s -> %s", tag, flag, res.returncode)
    if flag == "--latest=false":
        print(f"ℹ️ {tag} 不是最高版本，不會標成 Latest")
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
