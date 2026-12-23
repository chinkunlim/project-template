#!/usr/bin/env python3
"""ISSUE-051 / ISSUE-052: update_all regenerates the project's own agent files and commits despite open task cards."""

from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

logger = logging.getLogger(__name__)


def run(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run a command; a leading `.py` path runs with the current Python.

    Args:
        cwd: Working directory.
        *args: Command and arguments.

    Returns:
        The completed process.
    """
    cmd = [sys.executable, *args] if args[0].endswith(".py") else list(args)
    env = {**os.environ, **GIT_ENV, "AI_AGENT_NAME": "tester"}
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env, check=False)


class UpdateAllSyncTest(unittest.TestCase):
    """update_all on one vendored project made from a copy of the template."""

    def setUp(self) -> None:
        """Copy the template into a git repo and create one committed project."""
        self.tmp = Path(tempfile.mkdtemp(prefix="issue051-"))
        self.tpl = self.tmp / "tpl"
        shutil.copytree(TEMPLATE_ROOT, self.tpl,
                        ignore=shutil.ignore_patterns(".git", ".skills-cache", "__pycache__", ".venv", ".local"))
        run(self.tpl, "git", "init", "-q", "-b", "main")
        run(self.tpl, "git", "add", "-A")
        run(self.tpl, "git", "commit", "-qm", "template")
        self.project = self.tmp / "projects" / "alpha"
        res = run(self.tpl, "scripts/init_project.py", "--target", str(self.project), "--stack", "generic",
                  "--framework", "vendored")
        self.assertEqual(res.returncode, 0, res.stderr)

    def tearDown(self) -> None:
        """Delete the temporary folders."""
        shutil.rmtree(self.tmp, ignore_errors=True)

    def commit_project(self, message: str) -> None:
        """Commit every change in the project without its hooks.

        Args:
            message: Commit message.
        """
        run(self.project, "git", "add", "-A")
        run(self.project, "git", "-c", "core.hooksPath=/dev/null", "commit", "-qm", message)

    def improve_template(self) -> None:
        """Make a framework change in the template so the project has something to update."""
        doctor = self.tpl / ".agents" / "bin" / "doctor.py"
        doctor.write_text(doctor.read_text(encoding="utf-8") + "\n# template improvement\n", encoding="utf-8")
        run(self.tpl, "git", "commit", "-qam", "improve")

    def test_update_regenerates_the_projects_agent_files(self) -> None:
        """ISSUE-051: sync runs in the project (its deny list and GEMINI.md come back), not in the template."""
        settings = self.project / ".claude" / "settings.json"
        data = json.loads(settings.read_text(encoding="utf-8"))
        data.pop("permissions", None)
        settings.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        gemini = self.project / "GEMINI.md"
        gemini.write_text("stale\n", encoding="utf-8")
        self.commit_project("chore: stale agent files")
        self.improve_template()
        res = run(self.tpl, "scripts/update_all.py", str(self.tmp / "projects"), "--apply", "--yes")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        deny = json.loads(settings.read_text(encoding="utf-8")).get("permissions", {}).get("deny", [])
        self.assertIn("Bash(sh)", deny, res.stdout)
        self.assertIn("RULE-CORE-017", gemini.read_text(encoding="utf-8"))
        self.assertEqual(run(self.project, "git", "status", "--porcelain").stdout.strip(), "", "everything committed")
        self.assertEqual(run(self.tpl, "git", "status", "--porcelain").stdout.strip(), "", "the template is not touched")

    def test_open_task_card_does_not_block_the_commit(self) -> None:
        """ISSUE-052: a task card of another agent that covers framework files does not stop the update commit."""
        res = run(self.project, "scripts/agentctl.py", "task", "create", "Someone else's work", "--agent", "other-agent",
                  "--paths", ".agents", "docs")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.commit_project("chore: open a task card")
        self.improve_template()
        res = run(self.tpl, "scripts/update_all.py", str(self.tmp / "projects"), "--apply", "--yes")
        self.assertIn("已更新並 commit", res.stdout, res.stdout + res.stderr)
        self.assertIn("chore(framework): update to v", run(self.project, "git", "log", "-1", "--pretty=%s").stdout)
        self.assertIn("# template improvement", (self.project / ".agents" / "bin" / "doctor.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
