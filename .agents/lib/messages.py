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
        'status.no_board': '（尚無交接看板 .agents/handoff/LATEST.md）',
        'status.last_handoff': '\n### 🕘 上一次的交接紀錄（目標、下一步）\n',
        'status.recent_sessions': '\n### 🗂️ 最近的對話摘要（本機）',
        'status.latest_next': '\n最新摘要的「下一步」：\n{steps}',
        'status.no_sessions': '- (這台電腦尚無；其他電腦的進度請看上方交接看板)',
        'status.git_line': '\n### 🌿 Git：分支 `{branch}`，最新 `{head}`，未提交檔案 {changed} 個',
        'status.brief_git': '分支 `{branch}`（最新 `{head}`），未提交 {changed} 個檔案',
        'status.brief_tasks': '進行中／待處理任務 {count} 張',
        'status.brief_tasks_colon': '：',
        'status.waiting_user': '等你驗收：{count} 張',
        'status.next_step': '上次的下一步：{step}',
        'status.more': '完整狀態：agentctl status；說法對照：agentctl help',
        'status.claim_hint': '\n👉 接手：agentctl task claim TASK-NNN --agent <名字>；新工作：agentctl task create "標題" --agent <名字>',
        'pause.not_committed': '⏸️ 未完成的程式還沒通過檢查，所以這次沒有 commit；改動與交接看板的紀錄都保留在工作區。回來後 `agentctl status` 會列出未提交的檔案，補齊後再 commit。',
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
        'status.no_board': '(no handoff board yet: .agents/handoff/LATEST.md)',
        'status.last_handoff': '\n### 🕘 Last handoff (goal, next step)\n',
        'status.recent_sessions': '\n### 🗂️ Recent session summaries (this computer)',
        'status.latest_next': '\nNext step in the latest summary:\n{steps}',
        'status.no_sessions': '- (none on this computer; see the handoff board above for other computers)',
        'status.git_line': '\n### 🌿 Git: branch `{branch}`, latest `{head}`, {changed} uncommitted files',
        'status.brief_git': 'Branch `{branch}` (latest `{head}`), {changed} uncommitted files',
        'status.brief_tasks': '{count} tasks in progress or waiting',
        'status.brief_tasks_colon': ':',
        'status.waiting_user': 'Waiting for your acceptance: {count}',
        'status.next_step': 'Last next step: {step}',
        'status.more': 'Full status: agentctl status; phrase lookup: agentctl help',
        'status.claim_hint': '\n👉 Take over: agentctl task claim TASK-NNN --agent <name>; new work: agentctl task create "title" --agent <name>',
        'pause.not_committed': '⏸️ The unfinished code does not pass the checks yet, so nothing was committed; the changes and the board note stay in the working tree. When you are back, `agentctl status` lists the uncommitted files; commit once they are complete.',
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
