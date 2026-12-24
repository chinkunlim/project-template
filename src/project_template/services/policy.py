"""The one place that decides whether an action may run: confirmation and trusted folders (SPEC-022 R2).

Purpose:
    The MCP tools and the HTTP routes used to decide on their own whether a write needs the user's
    confirmation and whether a folder may be touched (20 places; fixing ISSUE-055 meant editing two layers
    and three routes). `ACTIONS` lists every action that changes something; `check()` answers for both
    entry points, so a rule changes in one place and can never be looser in one of them.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from project_template.config.settings import TEMPLATE_ROOT
from project_template.services import update_all

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Action:
    """An action the hub, the HTTP API or MCP can run.

    Attributes:
        name: Stable name used by the entry points.
        label: What it does, for messages.
        needs_confirm: The user must agree first (RULE-SEC-041).
    """

    name: str
    label: str
    needs_confirm: bool = True


ACTIONS = {a.name: a for a in (
    Action("create_project", "建立專案"),
    Action("migrate_project", "遷移專案"),
    Action("push_project", "推送到 GitHub"),
    Action("register_project", "加入既有專案"),
    Action("apply_framework_update", "更新框架"),
    Action("project_command_write", "執行會修改專案的 agentctl 指令"),
    Action("start_project_web", "啟動專案網頁"),
    Action("stop_project_web", "停止專案網頁"),
    Action("stop_all_project_webs", "停止全部子專案網頁"),
    Action("add_template_feedback", "新增母版改進建議"),
    Action("update_feedback_status", "更新改進建議狀態"),
    # read-only for the user's files, but they run a folder's own code or git config (ISSUE-055)
    Action("project_command_read", "執行唯讀的 agentctl 指令", needs_confirm=False),
    Action("fetch", "git fetch", needs_confirm=False),
    Action("graphify", "更新圖譜", needs_confirm=False),
)}


@dataclass(frozen=True)
class Decision:
    """The answer for one call.

    Attributes:
        allowed: The action may run now.
        reason: `ok`, `needs_confirm` or `untrusted_folder`.
        detail: Text for the user or the agent.
        folders: The untrusted folders, when that is the reason.
    """

    allowed: bool
    reason: str = "ok"
    detail: str = ""
    folders: tuple[Path, ...] = ()


class UntrustedFolderError(ValueError):
    """A command would run code in folders that are not tracked projects (ISSUE-055).

    Attributes:
        folders: The folders outside the tracked projects.
    """

    def __init__(self, folders: list[Path]) -> None:
        """Remember the folders and build the message.

        Args:
            folders: The untracked folders.
        """
        self.folders = folders
        listing = "、".join(map(str, folders))
        super().__init__(f"不在追蹤清單的資料夾（不會執行它的程式，除非使用者確認，ISSUE-055）：{listing}")

    def agent_reply(self) -> str:
        """The answer an AI tool gives instead of running.

        Returns:
            Text telling the agent to ask the user first.
        """
        return (f"Not run yet — {self}. These folders are not tracked projects and the command would run their "
                "own code. Ask the user whether they trust them; call again with confirm=True only after they "
                "agree, or register the project with register_project. (ISSUE-055)")


def trusted_projects() -> set[Path]:
    """The folders whose code the tools may run without asking: the template and its tracked projects.

    Only the default projects folder (the template's parent) and the registered list count; a folder named
    by the caller does not, because outside content can choose it (ISSUE-055).

    Returns:
        Resolved project folders.
    """
    tracked = update_all.tracked_projects([TEMPLATE_ROOT.parent], 3)
    return {TEMPLATE_ROOT.resolve(), *(p.resolve() for p in tracked)}


def check(action: str, confirmed: bool, folders: list[Path] | tuple[Path, ...] = ()) -> Decision:
    """Decide whether an action may run.

    Args:
        action: A key of `ACTIONS`.
        confirmed: The user agreed (`confirm=true`).
        folders: Folders the action would run code in or read git config from.

    Returns:
        The decision; confirmation is asked first, then the folders are checked.

    Raises:
        KeyError: For an action that is not registered (a new tool must be added to `ACTIONS`).
    """
    spec = ACTIONS[action]
    if spec.needs_confirm and not confirmed:
        return Decision(False, "needs_confirm", f"{spec.label} 會修改檔案：先讓使用者確認，再用 confirm=true 呼叫")
    if folders and not confirmed:
        trusted = trusted_projects()
        outside = tuple(f.resolve() for f in folders if f.resolve() not in trusted)
        if outside:
            logger.warning("policy refused %s: %d untracked folders", action, len(outside))
            return Decision(False, "untrusted_folder", str(UntrustedFolderError(list(outside))), outside)
    return Decision(True)


def allowed(action: str, confirmed: bool) -> bool:
    """Whether an action may run now, for tools that answer with a preview instead of raising.

    Args:
        action: A key of `ACTIONS`.
        confirmed: The user agreed.

    Returns:
        True when it may run.
    """
    return check(action, confirmed).allowed


def require(action: str, confirmed: bool, folders: list[Path] | tuple[Path, ...] = ()) -> None:
    """Raise unless the action may run (for the HTTP routes and the step builders).

    Args:
        action: A key of `ACTIONS`.
        confirmed: The user agreed.
        folders: Folders the action would touch.

    Raises:
        PermissionError: When confirmation is needed (HTTP 428).
        UntrustedFolderError: When a folder is not a tracked project (HTTP 400).
    """
    decision = check(action, confirmed, folders)
    if decision.reason == "needs_confirm":
        logger.warning("refused without confirm: %s", action)
        raise PermissionError(decision.detail)
    if decision.reason == "untrusted_folder":
        raise UntrustedFolderError(list(decision.folders))
