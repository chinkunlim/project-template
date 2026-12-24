"""Template actions shared by the web page, the JSON API and the MCP server (standard library only).

Purpose:
    One place for everything the template can do: create a project, migrate an old project, add an
    existing project to the registry, list projects and run framework commands in them, refresh their
    remote state (`git fetch`), update Graphify graphs, collect/edit template feedback, and preview /
    apply the framework update.
    `entrypoints/web_ui.py` and `entrypoints/template_mcp.py` only translate requests into these functions,
    so every entrypoint behaves identically.
"""
from __future__ import annotations

import logging
import re
import shlex
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from project_template.config.framework import FRAMEWORK_VERSION, load_catalog, scale_lib
from project_template.config.logging_setup import set_run_id
from project_template.config.settings import TEMPLATE_ROOT, child_env
from project_template.packs.stack_config import (
    ADDON_CHOICES,
    PYTHON_ONLY_ADDONS,
    STACK_CHOICES,
    data_dir_setting,
    data_slug,
    resolve_stack,
)
from project_template.services import feedback as collect_feedback
from project_template.services.project_inspector import (
    UntrustedFolderError,
    add_existing,
    fetch_steps,
    graphify_steps,
    list_projects,
    overview,
    project_status,
    push_steps,
    register_existing,
    require_dir,
    require_trusted,
    resolve_feedback_target,
    tracked,
)

__all__ = [
    "UntrustedFolderError", "require_trusted",
    "AfterJob", "DEFAULT_PORT", "Job", "JobRunner", "NAME_RE", "PROJECT_COMMANDS", "PY", "RUNNER", "SCRIPTS",
    "add_existing", "create_steps", "data_preview", "default_data_folder", "feedback", "fetch_steps",
    "graphify_steps", "info", "job_view", "list_projects", "migrate_steps", "overview", "pick_folder",
    "project_command_steps", "project_status", "project_target", "projects_root", "push_steps",
    "register_existing", "require_dir", "resolve_feedback_target", "resolve_root", "tracked",
    "update_apply_steps", "update_preview", "wait_for",
]

logger = logging.getLogger(__name__)
SCRIPTS = TEMPLATE_ROOT / "scripts"

DEFAULT_PORT = 8766
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.\-一-鿿]*$")
PROJECT_COMMANDS = {
    "status": ["status"],
    "scan": ["scan", "--skip-tests"],
    "graph": ["graph"],
    "doctor": ["doctor"],
    "doctor-fix": ["doctor", "--fix"],
    "setup": ["setup", "--install"],
    "sync": ["sync"],
    "check": ["check"],
    "preflight": ["release", "preflight"],  # read-only quick release checks (SPEC-007 R3.6)
    "spec-trace": ["spec", "trace"],  # read-only: which spec scenarios have tests
}


@dataclass
class Job:
    """One background job: a list of commands run in order (stops at the first failure).

    Attributes:
        id: Increasing job number.
        title: Short description shown on the page.
        steps: `(argv, cwd)` pairs.
        keep_going: Run the remaining steps after a failure (the job still ends `failed`).
        state: `running`, `done` or `failed`.
        log: Output lines (commands are echoed with `$`).
        result: Structured result for the page (e.g. the update preview table).
        returncode: Exit code of the last command.
    """

    id: int
    title: str
    steps: list[tuple[list[str], Path]]
    keep_going: bool = False
    state: str = "running"
    log: list[str] = field(default_factory=list)
    result: object = None
    returncode: int = 0


AfterJob = Callable[[Job], None]


class JobRunner:
    """Run one job at a time in a background thread."""

    def __init__(self) -> None:
        """Start with no job."""
        self.lock = threading.Lock()
        self.current: Job | None = None
        self.counter = 0

    def start(
        self,
        title: str,
        steps: list[tuple[list[str], Path]],
        after: AfterJob | None = None,
        keep_going: bool = False,
    ) -> Job:
        """Start a job unless one is still running.

        Args:
            title: Short description.
            steps: `(argv, cwd)` pairs to run in order.
            after: Optional function called with the job when every step succeeded (fills `result`).
            keep_going: Run every step even when one fails (e.g. `git fetch` in many projects).

        Returns:
            The new job.

        Raises:
            RuntimeError: When another job is still running.
        """
        with self.lock:
            if self.current and self.current.state == "running":
                raise RuntimeError(f"另一個工作還在執行：{self.current.title}")
            self.counter += 1
            job = Job(self.counter, title, steps, keep_going)
            self.current = job
        threading.Thread(target=self._run, args=(job, after), daemon=True).start()
        return job

    def _run(self, job: Job, after: AfterJob | None) -> None:
        """Execute the steps and record their output.

        Args:
            job: The job to run.
            after: Optional completion callback.
        """
        set_run_id(f"job{job.id}")
        env = child_env()
        failed = 0
        logger.info("job %d start %r steps=%d", job.id, job.title, len(job.steps))
        for argv, cwd in job.steps:
            job.log.append(f"$ (cd {shlex.quote(str(cwd))} && {shlex.join(argv)})")
            logger.info("job %d run %s (cwd=%s)", job.id, shlex.join(argv), cwd)
            with subprocess.Popen(argv, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as proc:
                for line in proc.stdout or []:
                    job.log.append(line.rstrip("\n"))
                job.returncode = proc.wait()
            logger.info("job %d step exit=%s", job.id, job.returncode)
            if job.returncode != 0:
                job.log.append(f"❌ 結束碼 {job.returncode}")
                failed += 1
                if not job.keep_going:
                    job.state = "failed"
                    logger.warning("job %d failed %r exit=%s", job.id, job.title, job.returncode)
                    return
        self._finish_job(job, after, failed)

    def _finish_job(self, job: Job, after: AfterJob | None, failed: int) -> None:
        """Finalize job state after all steps finish and invoke optional `after` callback.

        Args:
            job: Executed job instance.
            after: Optional callback invoked when zero steps failed.
            failed: Number of failed steps recorded.
        """
        if failed:
            job.state = "failed"
            logger.warning("job %d failed %r: %d of %d steps failed", job.id, job.title, failed, len(job.steps))
            return
        try:
            if after:
                after(job)
            job.state = "done"
            logger.info("job %d done %r exit=%s", job.id, job.title, job.returncode)
        except Exception as exc:  # noqa: BLE001 - shown to the user
            job.log.append(f"❌ {exc}")
            job.state = "failed"
            logger.exception("job %d result step failed %r", job.id, job.title)


RUNNER = JobRunner()
PY = sys.executable


def projects_root() -> Path:
    """Folder that holds the projects by default (the template's parent).

    Returns:
        The folder.
    """
    return TEMPLATE_ROOT.parent


def default_data_folder(parent: Path, name: str) -> Path:
    """Default data folder for a new project: `<parent>/../projects-data/<name>`.

    Args:
        parent: Folder the project will be created in.
        name: Project name.

    Returns:
        Absolute data folder.
    """
    return (parent.parent / "projects-data" / data_slug(name)).resolve()


def project_target(body: dict[str, Any]) -> tuple[str, Path]:
    """Validate the project name and location and return the new folder.

    Args:
        body: Request body with `name` and `parent`.

    Returns:
        Tuple of name and target folder.

    Raises:
        ValueError: When the name is invalid or the folder already has files.
    """
    name = str(body.get("name", "")).strip()
    if not NAME_RE.match(name):
        raise ValueError("專案名稱：只能用英文、數字、中文、空格、- _ .，且不能用 / 或 . 開頭")
    target = require_dir(body.get("parent", ""), "專案位置") / name
    if target.exists() and any(p.name != ".DS_Store" for p in target.iterdir()):
        raise ValueError(f"資料夾已存在而且有檔案：{target}")
    return name, target


def data_preview(body: dict[str, Any]) -> dict[str, Any]:
    """Show which data folder a new project will use and how it is stored.

    Args:
        body: `name`, `parent` and optional `data_dir`.

    Returns:
        `absolute`, `stored` (the value written) and `where` (`.env.example` or `.env only`).
    """
    name = str(body.get("name", "")).strip() or "my-app"
    parent = Path(str(body.get("parent") or projects_root())).expanduser()
    chosen = Path(str(body["data_dir"])).expanduser() if body.get("data_dir") else None
    absolute = chosen.resolve() if chosen else default_data_folder(parent, name)
    stored, shareable = data_dir_setting(parent / name, name, chosen)
    where = ".env.example（相對路徑，可 commit）" if shareable else "只寫在 .env（外接硬碟的絕對路徑）"
    return {"absolute": str(absolute), "stored": stored, "where": where}


def create_steps(body: dict[str, Any]) -> tuple[str, list[tuple[list[str], Path]]]:
    """Build the commands that create (and optionally set up) a project.

    Args:
        body: Page form fields.

    Returns:
        Tuple of job title and steps.

    Raises:
        ValueError: When a field is invalid.
    """
    name, target = project_target(body)
    stack = str(body.get("stack") or "python")
    addons = [a for a in body.get("addons") or [] if a]
    if stack not in STACK_CHOICES or any(a not in ADDON_CHOICES for a in addons):
        raise ValueError("不支援的 stack 或附加功能")
    resolve_stack(stack, addons)
    argv = [PY, str(SCRIPTS / "init_project.py"), "--target", str(target), "--name", name, "--stack", stack]
    argv += ["--with", *addons] if addons else []
    skills = [s for s in body.get("skills") or [] if s]
    unknown = [s for s in skills if s not in load_catalog(TEMPLATE_ROOT)]
    if unknown:
        raise ValueError(f"不認識的 skill：{', '.join(unknown)}")
    argv += ["--skills", *skills] if skills else []
    argv += ["--description", str(body["description"]).strip()] if str(body.get("description") or "").strip() else []
    argv += ["--license", "MIT"] if body.get("license") == "MIT" else []
    argv += ["--timezone", str(body["timezone"]).strip()] if str(body.get("timezone") or "").strip() else []
    argv += ["--data-dir", str(Path(str(body["data_dir"])).expanduser())] if body.get("data_dir") else []
    argv += ["--http-port", str(int(body["http_port"]))] if body.get("http_port") else []
    if body.get("scale") and body["scale"] not in scale_lib.SCALES:
        raise ValueError("scale 只能是 " + "|".join(scale_lib.SCALES))
    argv += ["--scale", str(body.get("scale") or "system")]
    steps = [(argv, TEMPLATE_ROOT)]
    steps += [([PY, "scripts/agentctl.py", "doctor", "--fix"], target)] if body.get("doctor", True) else []
    steps += [([PY, "scripts/agentctl.py", "setup", "--install"], target)] if body.get("setup") else []
    steps += [([PY, "scripts/agentctl.py", "check"], target)] if body.get("check") else []
    return f"建立專案 {name}", steps


def migrate_steps(body: dict[str, Any]) -> tuple[str, list[tuple[list[str], Path]]]:
    """Build the commands that migrate an old project into a new folder.

    Args:
        body: `source`, `name`, `parent`, `mode`, optional `stack`, `addons`, `data_dir`.

    Returns:
        Tuple of job title and steps.

    Raises:
        ValueError: When a field is invalid.
    """
    source = require_dir(body.get("source", ""), "舊專案")
    name, target = project_target(body)
    if target.exists():
        raise ValueError(f"遷移的目標資料夾必須是新的：{target}")
    argv = [PY, str(SCRIPTS / "migrate_project.py"), "--from", str(source), "--target", str(target), "--name", name]
    argv += ["--mode", "develop" if body.get("mode") == "develop" else "maintain"]
    if body.get("stack"):
        if body["stack"] not in STACK_CHOICES:
            raise ValueError("不支援的 stack")
        argv += ["--stack", body["stack"]]
    addons = [a for a in body.get("addons") or [] if a in ADDON_CHOICES]
    argv += ["--with", *addons] if addons else []
    argv += ["--data-dir", str(Path(str(body["data_dir"])).expanduser())] if body.get("data_dir") else []
    steps = [(argv, TEMPLATE_ROOT), ([PY, "scripts/agentctl.py", "doctor", "--fix"], target)]
    return f"遷移 {source.name} → {name}", steps


def feedback(root: Path, include_all: bool) -> dict[str, Any]:
    """Collect template suggestions from every tracked project.

    Args:
        root: Folder to scan (registered projects are added).
        include_all: Include adopted / rejected suggestions.

    Returns:
        `scanned` count and `items` (date, project, version, text, source, status, file).
    """
    files = collect_feedback.find_feedback_files([root], 3, registered=True)
    items = [s for f in files for s in collect_feedback.read_suggestions(f) if include_all or collect_feedback.is_open(s)]
    rows = [
        {
            "date": s.date, "project": s.project, "version": s.version, "text": s.text,
            "source": s.source, "status": s.status, "file": str(s.file),
        }
        for s in sorted(items, key=lambda s: (s.date, s.project))
    ]
    return {"scanned": len(files), "items": rows}


def update_preview(root: Path) -> list[dict[str, Any]]:
    """Preview the framework update for every tracked project (nothing changes).

    Args:
        root: Folder to scan (registered projects are added).

    Returns:
        One row per project with versions, file counts and status.
    """
    from project_template.services import update_all

    plans = [update_all.preview(p) for p in tracked(root)]
    update_all.classify(plans)
    return [
        {
            "name": p.path.name, "path": str(p.path), "current": p.current, "target": p.target,
            **{k: len(v) for k, v in p.files.items()}, "removed_files": p.files["removed"], "status": p.status,
        }
        for p in plans
    ]


def info() -> dict[str, Any]:
    """Describe the template for the page (versions, choices, defaults).

    Returns:
        Settings and option lists.
    """
    catalog = load_catalog(TEMPLATE_ROOT)
    skills = [
        {"name": n, "tier": m.get("tier", ""), "trigger": m.get("trigger", ""), "stacks": m.get("stacks", [])}
        for n, m in sorted(catalog.items())
    ]
    return {
        "framework_version": FRAMEWORK_VERSION, "template": str(TEMPLATE_ROOT), "projects_root": str(projects_root()),
        "stacks": list(STACK_CHOICES), "addons": list(ADDON_CHOICES), "python_only": list(PYTHON_ONLY_ADDONS),
        "skills": skills, "native_picker": sys.platform == "darwin",
    }


def pick_folder(prompt: str, start: str) -> str:
    """Open the macOS folder dialog and return the chosen folder.

    Args:
        prompt: Dialog title.
        start: Folder to open first (may be empty).

    Returns:
        The chosen POSIX path, or an empty string when cancelled.
    """
    location = f' default location (POSIX file "{start}")' if start and Path(start).is_dir() else ""
    script = f'POSIX path of (choose folder with prompt "{prompt.replace(chr(34), "")}"{location})'
    res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, check=False)
    return res.stdout.strip().rstrip("/") if res.returncode == 0 else ""


def project_command_steps(body: dict[str, Any], confirmed: bool = True) -> tuple[str, list[tuple[list[str], Path]]]:
    """Build the command that runs `agentctl <command>` inside one project.

    Args:
        body: `path` (project folder) and `command` (a key of `PROJECT_COMMANDS`).
        confirmed: False when an AI tool calls without the user's confirmation: an untracked folder is
            refused, since even `status` runs that folder's own `scripts/agentctl.py` (ISSUE-055).

    Returns:
        Tuple of job title and steps.

    Raises:
        ValueError: When the folder is not a template project or the command is unknown.
        UntrustedFolderError: When unconfirmed and the folder is not a tracked project.
    """
    command = PROJECT_COMMANDS.get(str(body.get("command")))
    project = require_dir(body.get("path", ""), "專案")
    if command is None or not (project / "scripts" / "agentctl.py").exists():
        raise ValueError("不是用母版建立的專案，或不支援的指令")
    require_trusted([project], confirmed)
    return f"{project.name}：agentctl {' '.join(command)}", [([PY, "scripts/agentctl.py", *command], project)]


def update_apply_steps(root: Path, commit: bool = True) -> tuple[str, list[tuple[list[str], Path]]]:
    """Build the command that updates every updatable tracked project.

    Args:
        root: Folder that holds the projects (`--registered` adds the registered ones elsewhere).
        commit: Commit each cleanly updated project locally.

    Returns:
        Tuple of job title and steps.
    """
    argv = [PY, str(SCRIPTS / "update_all.py"), str(root), "--registered", "--apply", "--yes"] + ([] if commit else ["--no-commit"])
    return "更新所有專案的框架", [(argv, TEMPLATE_ROOT)]


def resolve_root(raw: str | None) -> Path:
    """Folder to scan for projects (default: the folder that contains the template).

    Args:
        raw: Folder from the caller, or empty.

    Returns:
        The validated folder.
    """
    return require_dir(raw or str(projects_root()), "掃描位置")


def job_view(job: Job | None) -> dict[str, Any] | None:
    """Describe a job for JSON responses.

    Args:
        job: Current job, or None.

    Returns:
        `id`, `title`, `state`, the last 400 log lines, `result` and `returncode`.
    """
    if job is None:
        return None
    return {
        "id": job.id, "title": job.title, "state": job.state,
        "log": job.log[-400:], "result": job.result, "returncode": job.returncode,
    }


def wait_for(job: Job, timeout: float = 900) -> Job:
    """Block until a job ends (used by MCP tools, which answer only when the work is done).

    Args:
        job: Job to wait for.
        timeout: Longest wait in seconds.

    Returns:
        The job (still `running` when the timeout passed).
    """
    deadline = time.monotonic() + timeout
    while job.state == "running" and time.monotonic() < deadline:
        time.sleep(0.3)
    return job
