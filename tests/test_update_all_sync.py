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


class ProjectCase(unittest.TestCase):
    """One vendored project made from a copy of the template (shared setup, no tests)."""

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



class UpdateAllSyncTest(ProjectCase):
    """update_all on one vendored project made from a copy of the template."""

    def test_update_regenerates_the_projects_agent_files(self) -> None:
        """ISSUE-051: sync runs in the project (its deny list and GEMINI.md come back), not in the template."""
        settings = self.project / ".claude" / "settings.json"
        data = json.loads(settings.read_text(encoding="utf-8"))
        data.pop("permissions", None)
        settings.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        gemini = self.project / "GEMINI.md"
        gemini.write_text("stale\n", encoding="utf-8")
        agents = self.project / "AGENTS.md"  # ISSUE-053: a project from before RULE-CORE-017, with its own wording kept
        text = "\n".join(line for line in agents.read_text(encoding="utf-8").splitlines() if "**RULE-CORE-017**" not in line) + "\n"
        text = text.replace("**RULE-CORE-002**：", "**RULE-CORE-002**：（本專案的寫法）")
        agents.write_text(text, encoding="utf-8")
        self.commit_project("chore: stale agent files")
        self.improve_template()
        res = run(self.tpl, "scripts/update_all.py", str(self.tmp / "projects"), "--apply", "--yes")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        deny = json.loads(settings.read_text(encoding="utf-8")).get("permissions", {}).get("deny", [])
        self.assertIn("Bash(sh)", deny, res.stdout)
        self.assertIn("RULE-CORE-017", gemini.read_text(encoding="utf-8"))
        agents_text = agents.read_text(encoding="utf-8")
        self.assertEqual(agents_text.count("**RULE-CORE-017**"), 1)
        self.assertIn("**RULE-CORE-002**：（本專案的寫法）", agents_text, "the project's own wording is kept")
        self.assertLess(agents_text.index("**RULE-CORE-016**"), agents_text.index("**RULE-CORE-017**"))
        self.assertEqual(run(self.project, "git", "status", "--porcelain").stdout.strip(), "", "everything committed")
        self.assertEqual(run(self.tpl, "git", "status", "--porcelain").stdout.strip(), "", "the template stays clean")
        subject = run(self.tpl, "git", "log", "-1", "--format=%s").stdout
        self.assertTrue(subject.startswith("docs(fleet): record the v"), subject)  # ISSUE-080: the log row is committed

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


class FleetControlTest(ProjectCase):
    """ISSUE-059 and fleet control: autosave records, project lifecycle, --only / --exclude."""

    def test_autosave_records_do_not_block_the_update(self) -> None:
        """ISSUE-059: a project whose only uncommitted files are docs/history autosaves is updated, records first.

        An older project still tracks docs/history (ADR-022 makes new ones ignore it): simulate that layout.
        """
        gitignore = self.project / ".gitignore"
        gitignore.write_text(gitignore.read_text(encoding="utf-8").replace("docs/history/\n", ""), encoding="utf-8")
        self.commit_project("chore: older layout that tracks docs/history")
        history = self.project / "docs" / "history"
        history.mkdir(parents=True, exist_ok=True)
        (history / "2026-12-23-claude-code-abc.md").write_text("# summary\n", encoding="utf-8")
        self.improve_template()
        res = run(self.tpl, "scripts/update_all.py", str(self.tmp / "projects"), "--apply", "--yes")
        self.assertIn("已更新並 commit", res.stdout, res.stdout + res.stderr)
        log = run(self.project, "git", "log", "-2", "--pretty=%s").stdout.splitlines()
        self.assertTrue(log[0].startswith("chore(framework): update to v"), log)
        self.assertTrue(log[1].startswith("docs(history):"), log)
        self.assertEqual(run(self.project, "git", "status", "--porcelain").stdout.strip(), "")

    def test_other_uncommitted_files_still_block(self) -> None:
        """A real uncommitted change next to the autosaves still skips the project."""
        (self.project / "docs" / "history").mkdir(parents=True, exist_ok=True)
        (self.project / "docs" / "history" / "x.md").write_text("x\n", encoding="utf-8")
        (self.project / "README.md").write_text("edited\n", encoding="utf-8")
        self.improve_template()
        res = run(self.tpl, "scripts/update_all.py", str(self.tmp / "projects"), "--apply", "--yes")
        self.assertIn("略過", res.stdout, res.stdout + res.stderr)

    def test_paused_project_is_skipped(self) -> None:
        """A project with `[project] lifecycle = "paused"` is listed but never updated."""
        toml = self.project / ".agents" / "project.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace("[project]\n", '[project]\nlifecycle = "paused"\n', 1),
                        encoding="utf-8")
        self.commit_project("chore: pause")
        self.improve_template()
        res = run(self.tpl, "scripts/update_all.py", str(self.tmp / "projects"), "--apply", "--yes")
        self.assertIn("paused", res.stdout, res.stdout + res.stderr)
        self.assertNotIn("# template improvement", (self.project / ".agents" / "bin" / "doctor.py").read_text(encoding="utf-8"))

    def test_only_and_exclude(self) -> None:
        """--exclude drops a project by name; --only keeps just the named ones."""
        self.improve_template()
        root = str(self.tmp / "projects")
        self.assertNotIn("`alpha`", run(self.tpl, "scripts/update_all.py", root, "--exclude", "alpha").stdout)
        self.assertIn("`alpha`", run(self.tpl, "scripts/update_all.py", root, "--only", "alpha").stdout)
        self.assertNotIn("`alpha`", run(self.tpl, "scripts/update_all.py", root, "--only", "beta").stdout)


class RevertTest(ProjectCase):
    """`update_all --revert` undoes the newest framework update with a new commit."""

    def test_preview_then_revert(self) -> None:
        """The preview names the update; --apply reverts it and restores the old framework file."""
        doctor = self.project / ".agents" / "bin" / "doctor.py"
        before = doctor.read_text(encoding="utf-8")
        self.improve_template()
        root = str(self.tmp / "projects")
        run(self.tpl, "scripts/update_all.py", root, "--apply", "--yes")
        self.assertIn("# template improvement", doctor.read_text(encoding="utf-8"))
        preview = run(self.tpl, "scripts/update_all.py", root, "--revert")
        self.assertIn("chore(framework): update to v", preview.stdout, preview.stdout + preview.stderr)
        done = run(self.tpl, "scripts/update_all.py", root, "--revert", "--apply")
        self.assertIn("已還原", done.stdout, done.stdout + done.stderr)
        self.assertEqual(doctor.read_text(encoding="utf-8"), before)
        self.assertTrue(run(self.project, "git", "log", "-1", "--pretty=%s").stdout.startswith("revert(framework):"))


class AddCoreRulesTest(unittest.TestCase):
    """ISSUE-053: new core rules are added to an AGENTS.md that is already in the new format."""

    def test_missing_rules_are_added_after_the_last_core_rule(self) -> None:
        """Only missing ids are inserted, after the project's last RULE-CORE line; existing lines stay as they are."""
        sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
        import agents_md

        new = agents_md.build_agents_md("demo", "a demo")
        old = "\n".join(line for line in new.splitlines() if "**RULE-CORE-017**" not in line and "**RULE-CORE-016**" not in line)
        old = old.replace("**RULE-CORE-001**：", "**RULE-CORE-001**：（自訂）") + "\n## 9. 專案自己的段落\n"
        text, added = agents_md.add_missing_core_rules(old, new)
        self.assertEqual(added, ["RULE-CORE-016", "RULE-CORE-017"])
        self.assertIn("**RULE-CORE-001**：（自訂）", text)
        self.assertLess(text.index("**RULE-CORE-015**"), text.index("**RULE-CORE-016**"))
        self.assertLess(text.index("**RULE-CORE-016**"), text.index("**RULE-CORE-017**"))
        self.assertTrue(text.endswith("## 9. 專案自己的段落\n"))
        self.assertEqual(agents_md.add_missing_core_rules(text, new), (text, []))
        self.assertEqual(agents_md.add_missing_core_rules("# no rules\n", new), ("# no rules\n", []))


if __name__ == "__main__":
    unittest.main()
