"""Background jobs for the hub, HTTP API and MCP: one at a time, each step time-limited, cancellable.

Purpose:
    The page and the AI tools start long commands (create, update, fetch…). `JobRunner` runs one job at a
    time in a background thread and records its output. A step that runs past `step_timeout` is killed
    (a hung `git fetch` must not block every later job), and `cancel()` stops the running job.
"""
from __future__ import annotations

import logging
import shlex
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from project_template.adapters import process
from project_template.config.logging_setup import set_run_id
from project_template.config.settings import child_env, job_step_timeout

logger = logging.getLogger(__name__)


def _stop(proc: process.Process[str], flag: threading.Event) -> None:
    """Kill a step that ran past its time limit and remember why.

    Args:
        proc: The running step.
        flag: Set so the runner reports a timeout.
    """
    flag.set()
    proc.kill()


@dataclass
class Job:
    """One background job: a list of commands run in order (stops at the first failure).

    Attributes:
        id: Increasing job number.
        title: Short description shown on the page.
        steps: `(argv, cwd)` pairs.
        keep_going: Run the remaining steps after a failure (the job still ends `failed`).
        state: `running`, `done`, `failed` or `cancelled`.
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
    cancelled: bool = False
    proc: process.Process[str] | None = field(default=None, repr=False, compare=False)


AfterJob = Callable[[Job], None]


class JobRunner:
    """Run one job at a time in a background thread; a step has a time limit and the job can be cancelled."""

    def __init__(self, step_timeout: float = 1800) -> None:
        """Start with no job.

        Args:
            step_timeout: Longest time in seconds one step may run before it is stopped (a hung `git fetch`
                must not block every later job).
        """
        self.lock = threading.Lock()
        self.current: Job | None = None
        self.counter = 0
        self.step_timeout = step_timeout

    def cancel(self) -> Job | None:
        """Stop the running job: its current step is terminated and no further step starts.

        Returns:
            The cancelled job, or None when nothing was running.
        """
        with self.lock:
            job = self.current if self.current and self.current.state == "running" else None
            if job is None:
                return None
            job.cancelled = True
            if job.proc is not None and job.proc.poll() is None:
                job.proc.terminate()
        logger.warning("job %d cancelled %r", job.id, job.title)
        return job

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
            if job.cancelled:
                break
            job.log.append(f"$ (cd {shlex.quote(str(cwd))} && {shlex.join(argv)})")
            logger.info("job %d run %s (cwd=%s)", job.id, shlex.join(argv), cwd)
            timed_out = self._run_step(job, argv, cwd, env)
            logger.info("job %d step exit=%s", job.id, job.returncode)
            if job.cancelled:
                break
            if timed_out:
                job.log.append(f"⏱️ 超過 {self.step_timeout:g} 秒，已停止這個步驟")
            if job.returncode != 0:
                job.log.append(f"❌ 結束碼 {job.returncode}")
                failed += 1
                if not job.keep_going:
                    job.state = "failed"
                    logger.warning("job %d failed %r exit=%s", job.id, job.title, job.returncode)
                    return
        if job.cancelled:
            job.state = "cancelled"
            job.log.append("⏹️ 已取消")
            return
        self._finish_job(job, after, failed)

    def _run_step(self, job: Job, argv: list[str], cwd: Path, env: dict[str, str]) -> bool:
        """Run one step, stopping it when it passes the time limit.

        Args:
            job: The job (its `proc`, `log` and `returncode` are updated).
            argv: Command.
            cwd: Working directory.
            env: Environment.

        Returns:
            True when the step was stopped for running too long.
        """
        timed_out = threading.Event()
        with process.Popen(argv, cwd=cwd, env=env, stdout=process.PIPE, stderr=process.STDOUT, text=True) as proc:
            job.proc = proc
            timer = threading.Timer(self.step_timeout, _stop, args=(proc, timed_out))
            timer.daemon = True
            timer.start()
            try:
                for line in proc.stdout or []:
                    job.log.append(line.rstrip("\n"))
                job.returncode = proc.wait()
            finally:
                timer.cancel()
                job.proc = None
        if timed_out.is_set():
            logger.warning("job %d step stopped after %ss: %s", job.id, self.step_timeout, shlex.join(argv))
        return timed_out.is_set()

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


RUNNER = JobRunner(step_timeout=job_step_timeout())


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
