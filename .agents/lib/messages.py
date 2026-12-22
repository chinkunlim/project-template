"""Framework messages in one catalog, in Traditional Chinese or English (SPEC-017, ROADMAP R-10).

Purpose:
    Framework scripts print `t("key", **values)` instead of hard-coded text, so another team can set
    `[project] language = "en"` (or `AGENTCTL_LANG=en` for one shell) and read English. Without a
    setting the text is the Chinese it always was. A message missing in English falls back to Chinese;
    an unknown key prints the key itself, so a missing message never stops a command.
    Messages move here in batches; `tests/test_spec017.py` caps the hard-coded Chinese prints left.
    Standard library only (framework file).
"""
from __future__ import annotations

import functools
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)
DEFAULT = "zh-TW"
LANGUAGES = ("zh-TW", "en")

CATALOG: dict[str, dict[str, str]] = {
    "zh-TW": {
        "agentctl.script_missing": "❌ 找不到 {script}（此專案可能未安裝該 skill / 腳本）",
        "agentctl.unknown_command": "❌ 未知的子指令：{command}",
        "check.summary_ok": "✅ 全部通過（{count} 項檢查）",
        "check.summary_failed": "❌ {failed} 項未通過（{count} 項檢查）",
        "commit.done": "✅ 已完成本機 Git Commit: [{sha}] {summary}",
        "commit.blocked": "❌ 沒有 commit：{problems}。",
        "commit.refreshed": "🔄 已自動更新產生的檔案並一起提交：{files}",
        "commit.push_reminder": "\n💡 [GITHUB PUSH REMINDER] 本機已累積 {count} 個未推送 Commit (閾值: {threshold})，請詢問使用者是否要 `git push`。",
    },
    "en": {
        "agentctl.script_missing": "❌ {script} not found (this project may not have that skill / script installed)",
        "agentctl.unknown_command": "❌ Unknown sub-command: {command}",
        "check.summary_ok": "✅ All passed ({count} checks)",
        "check.summary_failed": "❌ {failed} failed ({count} checks)",
        "commit.done": "✅ Local git commit done: [{sha}] {summary}",
        "commit.blocked": "❌ Not committed: {problems}.",
        "commit.refreshed": "🔄 Generated files were refreshed and committed too: {files}",
        "commit.push_reminder": "\n💡 [GITHUB PUSH REMINDER] {count} local commits are not pushed (threshold: {threshold}); ask the user before `git push`.",
    },
}


def _project_root(start: Path) -> Path | None:
    """Find the project root (the folder with `.agents/project.toml`) at or above `start`.

    Args:
        start: Folder to start from.

    Returns:
        The project root, or None outside a project.
    """
    for folder in (start, *start.parents):
        if (folder / ".agents" / "project.toml").is_file():
            return folder
    return None


@functools.lru_cache(maxsize=8)
def language(root: Path | None = None) -> str:
    """The message language: `AGENTCTL_LANG`, else `[project] language`, else zh-TW.

    Args:
        root: Project root; None finds it from the current folder.

    Returns:
        `zh-TW` or `en` (anything else counts as zh-TW).
    """
    chosen = os.environ.get("AGENTCTL_LANG", "")
    project = root or _project_root(Path.cwd())
    if not chosen and project is not None:
        import project_config  # noqa: E402  (same .agents/lib folder)

        chosen = str(project_config.load_config(project).get("project", {}).get("language", ""))
    return chosen if chosen in LANGUAGES else DEFAULT


def t(key: str, root: Path | None = None, **values: object) -> str:
    """Look up a message in the current language and fill in its `{fields}`.

    Args:
        key: Message key such as `check.summary_ok`.
        root: Project root deciding the language (None: from the current folder).
        **values: Values for the message's `{fields}`.

    Returns:
        The message; Chinese when the language lacks it; the key itself when no language has it.
    """
    text = CATALOG.get(language(root), {}).get(key) or CATALOG[DEFAULT].get(key)
    if text is None:
        logger.warning("message key missing key=%s", key)
        return key
    return text.format(**values)
