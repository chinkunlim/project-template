"""Update the framework of every project from this template in one go (template-only tool).

Purpose:
    Each project gets template improvements through the framework updater
    (`.agents/bin/update_framework.py`), which never overwrites files the project changed (it
    saves `<file>.template` instead). With many projects that is one command per project, so this tool:
      1. finds every tracked project (`tracked_projects()`): the ones below a folder (default: the
         folder that contains the template) with `.agents/framework.lock` + `scripts/agentctl.py`,
         plus the registered ones (`.local/projects.json`) that still exist, wherever they are;
      2. by default only PREVIEWS: runs the TEMPLATE's updater on each project with
         `--project <path> --dry-run` (the template's copy is always the newest, so projects
         whose own updater predates a layout change still update) and prints one table
         (version, files to update / add, conflicts, removed files);
      3. with `--apply` (after you confirm), updates each project, re-activates its hooks
         (`agentctl doctor --fix`), runs `agentctl check`, and makes one local commit
         `chore(framework): update to vX.Y.Z` — only when there are no conflicts and every
         failed check is about the project's own code (layers, imports, lint…: SPEC-013 R5); those
         are listed as one item in the project's ROADMAP in the same commit. Other failures leave
         the changes uncommitted for you to review.

Safety:
    - The template must be committed (projects record which template commit they got).
    - Projects with uncommitted changes are skipped, so every update is its own clean diff.
    - Nothing is pushed. Framework files the template removed are deleted when untouched and
      archived to `.agents/retired/` when edited (ADR-013).

Usage:
    `scripts/update_all.py` (see `entrypoints/update_all_cli.py`) and the web page call
    `tracked_projects()`, `preview()`, `classify()` and `apply()`. The overview, project list, feedback
    and update of the page / API / MCP all use `tracked_projects()`, so they see the same projects.
"""
from __future__ import annotations

import json
import logging
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from project_template.adapters import process, project_registry
from project_template.adapters.storage.fileio import atomic_write
from project_template.config.logging_setup import FILE_ONLY
from project_template.config.settings import TEMPLATE_ROOT, child_env
from project_template.services.fleet_select import ACTIVE_LIFECYCLES, commit_autosaves, is_dirty, lifecycle, only_autosaves
from project_template.services.roadmap_refs import drop_foreign_refs

logger = logging.getLogger(__name__)
UPDATER = TEMPLATE_ROOT / ".agents" / "bin" / "update_framework.py"
# Projects normally sit next to the template (e.g. ~/Desktop/projects/01 project_template and
# ~/Desktop/projects/<project>), so the default follows the template wherever it is moved.
DEFAULT_ROOT = TEMPLATE_ROOT.parent
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "legacy", ".skills-cache", "__pycache__", "dist", "build"}
PLAN_LABELS = {"🔄 更新": "update", "➕ 新增": "add", "⚠️ 專案已修改": "conflict", "🗑️ 母版已移除": "removed"}
# Gates about the project's own code: their failures do not block a framework update (SPEC-013 R5)
PROJECT_CODE_GATES = frozenset({"code-review-guard", "graph", "imports", "lint", "typecheck", "dbcheck", "kickoff"})  # kickoff: SPEC-023 R7
# The ROADMAP item's title puts the findings after this mark; an earlier update's unfinished item (ISSUE-041).
FINDINGS_MARK = "（專案自己的程式）："
OPEN_ITEM_RE = re.compile(r"^\| (R-\d+) \| 維運 \| (.+?) \| (?:待辦|進行中) \| update_all v[\w.]+ \|", re.MULTILINE)
VERSION_RE = re.compile(r"框架 v([0-9A-Za-z.?+-]+) ➔ v([0-9A-Za-z.?+-]+)")


@dataclass
class ProjectPlan:
    """What an update would do to one project.

    Attributes:
        path: Project root directory.
        current: Framework version the project has (`?` when unknown).
        target: Framework version of the template.
        files: Plan lists keyed by `update`, `add`, `conflict`, `removed`.
        status: Result text shown in the summary table.
        autosave: The only uncommitted files are conversation autosaves; they are committed first (ISSUE-059).
    """

    path: Path
    current: str = "?"
    target: str = "?"
    files: dict[str, list[str]] = field(default_factory=lambda: {k: [] for k in PLAN_LABELS.values()})
    status: str = ""
    autosave: bool = False

    @property
    def has_changes(self) -> bool:
        """Tell whether the update would write anything.

        Returns:
            True when files would be updated, added or need merging, or the version differs.
        """
        return bool(self.files["update"] or self.files["add"] or self.files["conflict"]) or self.current != self.target


def run(cmd: list[str], cwd: Path) -> process.CompletedProcess[str]:
    """Run a command and capture its output.

    Args:
        cmd: Command and arguments.
        cwd: Working directory.

    Returns:
        The completed process.
    """
    # An inherited DATA_DIR would override each project's own .env (e.g. doctor --fix creating folders)
    return process.run(cmd, cwd=cwd, capture_output=True, text=True, check=False, env=child_env())


def agentctl(project: Path, *args: str) -> process.CompletedProcess[str]:
    """Run the project's own `scripts/agentctl.py`.

    Args:
        project: Project root directory.
        *args: Sub-command and options.

    Returns:
        The completed process.
    """
    return run([sys.executable, "scripts/agentctl.py", *args], project)


def update_framework(project: Path, *args: str) -> process.CompletedProcess[str]:
    """Run the template's framework updater on one project.

    Args:
        project: Project root directory.
        *args: Extra options, e.g. `--dry-run`.

    Returns:
        The completed process.
    """
    return run([sys.executable, str(UPDATER), "--from", str(TEMPLATE_ROOT), "--project", str(project), *args], project)


def _terminated_paths() -> set[Path]:
    """Return resolved paths marked `terminated` in `.local/projects.json`.

    Returns:
        Set of resolved project root paths with `status == "terminated"`.
    """
    return {
        Path(r["path"]).resolve()
        for r in project_registry.load()
        if str(r.get("status", "")).lower() == "terminated"
    }


def _toml_project_status(toml_path: Path) -> str:
    """Read `[project].status` from a `.agents/project.toml` without requiring Python 3.11+.

    Args:
        toml_path: Path to `.agents/project.toml`.

    Returns:
        Lowercased status string, or empty string when unset/unreadable.
    """
    try:
        text = toml_path.read_text(encoding="utf-8")
    except OSError:
        logger.debug("cannot read %s", toml_path)
        return ""
    in_project = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            in_project = line[1:-1].strip() == "project"
            continue
        if in_project and (match := re.match(r'^status\s*=\s*["\']([^"\']*)["\']$', line)):
            return match.group(1).strip().lower()
    return ""


def is_terminated(folder: Path) -> bool:
    """Tell whether a project is marked `terminated` in project.toml or the registry.

    Args:
        folder: Project root directory.

    Returns:
        True when `[project].status == "terminated"` or the registry marks it terminated.
    """
    resolved = folder.resolve()
    if resolved in _terminated_paths():
        return True
    toml_path = resolved / ".agents" / "project.toml"
    return toml_path.is_file() and _toml_project_status(toml_path) == "terminated"


def is_project(folder: Path) -> bool:
    """Tell whether a folder is an active project made with this template (not the template itself).

    Args:
        folder: Folder to check.

    Returns:
        True when it has `.agents/framework.lock`, `scripts/agentctl.py`, and is not terminated.
    """
    resolved = folder.resolve()
    return resolved != TEMPLATE_ROOT and (resolved / ".agents" / "framework.lock").is_file() \
        and (resolved / "scripts" / "agentctl.py").is_file() and not is_terminated(resolved)


def registered_projects() -> list[Path]:
    """Projects recorded in the registry whose folder still exists and is still a template project.

    Returns:
        Sorted resolved project roots (moved or deleted folders are left out).
    """
    return sorted({Path(r["path"]).resolve() for r in project_registry.load() if r["exists"] and is_project(Path(r["path"]))})


def tracked_projects(roots: list[Path], depth: int = 3, registered: bool = True) -> list[Path]:
    """Every project to work on: the ones found below `roots` plus (by default) the registered ones (Refs: ADR-002).

    Args:
        roots: Folders that contain projects.
        depth: How many folder levels below each root a project may sit.
        registered: Also include registered projects outside `roots`.

    Returns:
        Sorted resolved project roots, each once.
    """
    found = set(find_projects(roots, depth))
    if registered:
        found.update(registered_projects())
    logger.debug("🔎 追蹤 %d 個專案（資料夾 %d 個%s）", len(found), len(roots), "＋登記清單" if registered else "")
    return sorted(found)


def find_projects(roots: list[Path], depth: int) -> list[Path]:
    """Find projects created from this template below the given folders.

    Args:
        roots: Folders that contain projects.
        depth: How many folder levels below each root a project may sit.

    Returns:
        Sorted project roots (the template itself is skipped).
    """
    found: set[Path] = set()
    for root in roots:
        base = root.expanduser().resolve()
        if not base.is_dir():
            logger.warning("⚠️ 找不到資料夾：%s", base)
            continue
        for current, dirs, _files in os.walk(base):
            here = Path(current)
            level = len(here.relative_to(base).parts)
            dirs[:] = [] if level >= depth else [d for d in dirs if d not in SKIP_DIRS]
            if is_project(here):
                found.add(here.resolve())
                dirs[:] = []  # projects are not nested inside projects
    return sorted(found)


def preview(project: Path) -> ProjectPlan:
    """Ask the template's updater what it would change in a project (`--dry-run`).

    Args:
        project: Project root directory.

    Returns:
        The parsed plan (status says why when the preview failed).
    """
    plan = ProjectPlan(project)
    state = lifecycle(project)
    if state not in ACTIVE_LIFECYCLES:
        plan.status = f"⏭️ 略過：專案 lifecycle = {state}"
        return plan
    res = update_framework(project, "--dry-run")
    if res.returncode != 0:
        plan.status = f"❌ 無法預覽：{(res.stderr or res.stdout).strip().splitlines()[-1:]}"
        return plan
    for line in res.stdout.splitlines():
        version = VERSION_RE.search(line)
        if version:
            plan.current, plan.target = version.group(1), version.group(2)
        for label, key in PLAN_LABELS.items():
            if line.strip().startswith(label):
                plan.files[key].append(line.split(": ", 1)[-1].strip())
    return plan


def apply(plan: ProjectPlan, commit: bool) -> str:
    """Update one project, re-activate hooks, check it, and commit when it is safe (logs the result).

    Args:
        plan: The project's preview.
        commit: Make the local commit when there are no conflicts and the check passes.

    Returns:
        Status text for the summary table.
    """
    logger.info("update start %s v%s -> v%s commit=%s", plan.path, plan.current, plan.target, commit)
    status = _apply(plan, commit)
    level = logging.WARNING if status.startswith(("❌", "⚠️")) else logging.INFO
    logger.log(level, "update result %s: %s", plan.path, status, extra=FILE_ONLY)  # the CLI prints it
    return status


def _apply(plan: ProjectPlan, commit: bool) -> str:
    """Do the work of `apply()`.

    Args:
        plan: The project's preview.
        commit: Make the local commit when there are no conflicts and the check passes.

    Returns:
        Status text for the summary table.
    """
    project = plan.path
    if plan.autosave:  # ISSUE-059: the autosave records get their own commit first
        problem = commit_autosaves(project, commit, agentctl, is_dirty)
        if problem:
            return problem
    res = update_framework(project)
    if res.returncode != 0:
        return "❌ update 失敗（在母版執行 `python3 .agents/bin/update_framework.py --from . --project <專案>` 看輸出）"
    agentctl(project, "doctor", "--fix")  # re-activates hooks after layout changes (v3.0 -> v3.1 moved them to .agents/hooks)
    left = [rel for rel in plan.files["conflict"] if (project / f"{rel}.template").is_file()]  # the rest merged (ADR-012, ISSUE-048)
    if left:
        return f"⚠️ 已更新，{len(left)} 個衝突待合併（*.template：{', '.join(left[:5])}），未 commit"
    own: list[str] = []
    if agentctl(project, "check").returncode != 0:  # the plain run also refreshes generated files first
        own, other = split_failures(agentctl(project, "check", "--json").stdout)
        if other:
            return f"⚠️ 已更新，但框架檢查未通過，未 commit：{'；'.join(other)}"
    found = f"；專案程式有 {len(own)} 項檢查待修" if own else ""
    if not commit:
        return f"✅ 已更新（未 commit）{found}"
    found += f"（ROADMAP {record_findings(project, plan.target, own)}）" if own else ""
    message = f"chore(framework): update to v{plan.target}"
    # The project was clean before the update (dirty ones are skipped), so every change is the update's own;
    # an open task card covering framework files must not block it (ISSUE-052).
    res = agentctl(project, "commit", "--agent", "update_all", "--bump", "none", "--force-all", "-m", message)
    return f"✅ 已更新並 commit{found}" if res.returncode == 0 else "⚠️ 已更新，但 commit 失敗（看 pre-commit 訊息）"


def split_failures(check_json: str) -> tuple[list[str], list[str]]:
    """Split the failed gates of `agentctl check --json` into the project's own code and the rest (SPEC-013 R5).

    Args:
        check_json: Standard output of `agentctl check --json`.

    Returns:
        `(own, other)`: each item is `<gate>：<first reason line>`. Output that is not the expected
        JSON is one `other` item named `check`, so the update is not committed.
    """
    try:
        gates = json.loads(check_json)["gates"]
    except (ValueError, KeyError, TypeError):
        logger.warning("check --json output is not readable", extra=FILE_ONLY)
        return [], ["check：輸出無法解析（在專案執行 agentctl check 看原因）"]
    own: list[str] = []
    other: list[str] = []
    for gate in gates:
        if not gate.get("returncode"):
            continue
        lines = [ln.strip() for ln in str(gate.get("output", "")).splitlines()[1:] if ln.strip()]
        item = f"{gate['name']}：{gate_reason(lines)}"
        (own if gate["name"] in PROJECT_CODE_GATES else other).append(item)
    return own, other


def gate_reason(lines: list[str]) -> str:
    """One line saying why a gate failed: its most severe finding, never a banner (Refs: ISSUE-039).

    Args:
        lines: The gate's output lines after its title, stripped, without blank lines.

    Returns:
        The first 🚨/❌ finding (else the first ⚠️ one, else the first line with words) without its
        `修正：` hint, with the next line when it ends in a colon and `（共 N 項）` when there are
        several findings.
    """
    flagged = [ln for ln in lines if ln.startswith(("🚨", "❌", "⚠️"))]
    worst = next((ln for ln in flagged if ln.startswith(("🚨", "❌"))), flagged[0] if flagged else "")
    reason = (worst or next((ln for ln in lines if re.search(r"\w", ln)), "未通過")).split(" 修正：")[0]  # the fix hint is in the check output
    index = lines.index(reason) if reason in lines else -1
    if reason.endswith(("：", ":")) and 0 <= index < len(lines) - 1:  # "…如下：" says nothing without the next line
        reason += lines[index + 1]
    return reason + (f"（共 {len(flagged)} 項）" if len(flagged) > 1 else "")


def roadmap_title(target: str, findings: list[str]) -> str:
    """The ROADMAP item text for the project's own failed checks, safe inside a Markdown table row.

    Args:
        target: Framework version the project was updated to.
        findings: `split_failures()` items for the project's own code.

    Returns:
        One line; `|` is escaped so it cannot split the table cell (Refs: ISSUE-039).
    """
    return f"更新到 v{target} 後 agentctl check 未通過{FINDINGS_MARK}{'；'.join(findings)}".replace("|", "\\|")


def record_findings(project: Path, target: str, findings: list[str]) -> str:
    """Add one ROADMAP item listing the project's own failed checks (creates ROADMAP.md from the framework template).

    Args:
        project: Project root (already updated, so it has the new `agentctl roadmap`).
        target: Framework version the project was updated to.
        findings: `split_failures()` items for the project's own code.

    Returns:
        The `R-NN` of the item (an open one with the same findings is reused, an open one with other findings
        is marked superseded by the new one; Refs: ISSUE-041), or `?` when the item could not be added.
    """
    roadmap = project / "docs" / "ROADMAP.md"
    template = project / ".agents" / "lib" / "scale_templates" / "ROADMAP.md"
    if not roadmap.is_file() and template.is_file():
        roadmap.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(roadmap, template.read_text(encoding="utf-8").replace("{name}", project.name))
    title = roadmap_title(target, [drop_foreign_refs(project, item) for item in findings])
    findings_text = title.split(FINDINGS_MARK, 1)[1]
    open_item = open_update_item(roadmap.read_text(encoding="utf-8") if roadmap.is_file() else "")
    if open_item and open_item[1] == findings_text:
        logger.info("roadmap: %s already lists the same findings", open_item[0])
        return open_item[0]
    res = agentctl(project, "roadmap", "add", "維運", title, "--source", f"update_all v{target}")
    found = re.search(r"R-\d+", res.stdout)
    if not found:
        return "?"
    if open_item:
        agentctl(project, "roadmap", "set", open_item[0], "被取代", "--note", f"被 {found.group(0)} 取代（update_all v{target}）")
    return found.group(0)


def open_update_item(text: str) -> tuple[str, str] | None:
    """Find the last unfinished ROADMAP item that an earlier update_all added.

    Args:
        text: ROADMAP.md content.

    Returns:
        `(R-NN, findings text)` of that item, or None when there is none.
    """
    items = [(m.group(1), m.group(2).split(FINDINGS_MARK, 1)[-1]) for m in OPEN_ITEM_RE.finditer(text)]
    return items[-1] if items else None


def render_table(plans: list[ProjectPlan]) -> str:
    """Render the summary table.

    Args:
        plans: Every project's plan with its status filled in.

    Returns:
        Markdown table text.
    """
    lines = ["| 專案 | 版本 | 更新 | 新增 | 衝突 | 母版已移除 | 狀態 |", "|---|---|---|---|---|---|---|"]
    for p in plans:
        f = p.files
        lines.append(
            f"| `{p.path.name}` | v{p.current} ➔ v{p.target} | {len(f['update'])} | {len(f['add'])} | "
            f"{len(f['conflict'])} | {len(f['removed'])} | {p.status} |"
        )
    return "\n".join(lines)


def classify(plans: list[ProjectPlan]) -> list[ProjectPlan]:
    """Fill in the preview status and return the projects that can be updated.

    Args:
        plans: Previews of every project.

    Returns:
        Projects with changes and a clean working tree.
    """
    ready = []
    for p in plans:
        if p.status:
            continue
        if not p.has_changes:
            p.status = "已是最新"
        elif only_autosaves(p.path):  # ISSUE-059: autosave records alone do not count as the user's changes
            p.autosave = True
            p.status = "可更新（先提交對話自動存檔）" + ("（有衝突，需手動合併）" if p.files["conflict"] else "")
            ready.append(p)
        elif is_dirty(p.path):
            p.status = "⏭️ 略過：有未 commit 的修改，先 commit 再更新"
            logger.info("update skipped %s: uncommitted changes", p.path)
        else:
            p.status = "可更新" + ("（有衝突，需手動合併）" if p.files["conflict"] else "")
            ready.append(p)
    return ready
