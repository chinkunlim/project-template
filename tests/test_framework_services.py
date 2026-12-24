#!/usr/bin/env python3
"""Template services: feedback, update_all, the job runner, overview, tracked projects, data folder, logging.

Run:
    python3 -m unittest tests.test_framework_services -v
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from framework_support import (  # noqa: E402  (also isolates the tests from this machine)
    TEMPLATE_ROOT,
    run,
    scaffold_project,
)


class CollectFeedbackTest(unittest.TestCase):
    """scripts/collect_feedback.py gathers open suggestions from every project without changing them."""

    def test_collects_open_suggestions_read_only(self) -> None:
        """Open rows (empty or 待決定) are listed oldest first; adopted rows only with --all; files stay unchanged."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for rel, rows in (("books", ["| 2026-10-21 | run 指令 | 對話 | 待決定 |", "| 2026-10-22 | 頁數 \\| 耗時 | TASK-4 | 已採用 |"]),
                              ("group/phone", ["| 2026-10-20 | 離線模式 | 對話 |  |", "| 2026-10-19 | 舊建議 | 對話 | 已採用（母版 v3.1） |"])):
                scaffold_project(base / rel, rel.split("/")[-1], stack="generic", init_git_repo=False)
                feedback = base / rel / "docs" / "TEMPLATE_FEEDBACK.md"
                feedback.write_text(feedback.read_text(encoding="utf-8") + "\n".join(rows) + "\n", encoding="utf-8")
            before = (base / "books" / "docs" / "TEMPLATE_FEEDBACK.md").read_text(encoding="utf-8")
            out = run(TEMPLATE_ROOT, "scripts/collect_feedback.py", str(base)).stdout
            self.assertIn("掃描 2 個專案，共 2 條", out)
            self.assertLess(out.index("離線模式"), out.index("run 指令"), "oldest first")
            self.assertNotIn("頁數", out)
            self.assertIn("頁數 \\| 耗時", run(TEMPLATE_ROOT, "scripts/collect_feedback.py", str(base), "--all").stdout)
            self.assertEqual((base / "books" / "docs" / "TEMPLATE_FEEDBACK.md").read_text(encoding="utf-8"), before)


class UpdateAllTest(unittest.TestCase):
    """scripts/update_all.py previews by default and updates only clean, conflict-free projects."""

    def test_preview_then_apply(self) -> None:
        """Preview changes nothing; --apply commits clean projects, leaves conflicts uncommitted, skips dirty ones."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            tpl = base / "tpl"
            shutil.copytree(TEMPLATE_ROOT, tpl, ignore=shutil.ignore_patterns(".git", ".skills-cache", "__pycache__", ".venv", ".local"))
            git_env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
            run(tpl, "git", "init", "-q", "-b", "main")
            run(tpl, "git", "add", "-A")
            run(tpl, "git", "commit", "-qm", "template", env=git_env)
            for name in ("alpha", "beta", "gamma"):
                res = run(tpl, "scripts/init_project.py", "--target", str(base / "projects" / name), "--stack", "generic",
                          "--framework", "vendored")
                self.assertEqual(res.returncode, 0, res.stderr)
            doctor = tpl / ".agents" / "bin" / "doctor.py"
            doctor.write_text(doctor.read_text(encoding="utf-8") + "\n# template improvement\n", encoding="utf-8")
            run(tpl, "git", "commit", "-qam", "improve", env=git_env)
            beta_doctor = base / "projects" / "beta" / ".agents" / "bin" / "doctor.py"
            beta_doctor.write_text(beta_doctor.read_text(encoding="utf-8") + "\n# beta tweak\n", encoding="utf-8")
            run(base / "projects" / "beta", "git", "commit", "-qam", "chore: tweak", "--no-verify")
            (base / "projects" / "gamma" / "notes.txt").write_text("draft\n", encoding="utf-8")
            heads = {n: run(base / "projects" / n, "git", "rev-parse", "HEAD").stdout for n in ("alpha", "beta", "gamma")}

            preview = run(tpl, "scripts/update_all.py", str(base / "projects"))
            self.assertEqual(preview.returncode, 0, preview.stderr)
            self.assertIn("可更新（有衝突", preview.stdout)
            self.assertIn("略過：有未 commit", preview.stdout)
            self.assertEqual(run(base / "projects" / "alpha", "git", "rev-parse", "HEAD").stdout, heads["alpha"], "preview changes nothing")

            run(tpl, "scripts/update_all.py", str(base / "projects"), "--apply", "--yes")
            alpha = base / "projects" / "alpha"
            self.assertIn("chore(framework): update to v", run(alpha, "git", "log", "-1", "--pretty=%s").stdout)
            self.assertEqual(run(alpha, "git", "status", "--porcelain").stdout.strip(), "")
            self.assertIn("# template improvement", (alpha / ".agents" / "bin" / "doctor.py").read_text(encoding="utf-8"))
            self.assertIn("# beta tweak", beta_doctor.read_text(encoding="utf-8"), "project edits are never overwritten")
            self.assertTrue(beta_doctor.with_name("doctor.py.template").exists())
            self.assertEqual(run(base / "projects" / "beta", "git", "rev-parse", "HEAD").stdout, heads["beta"], "conflicts are not committed")
            self.assertEqual(run(base / "projects" / "gamma", "git", "rev-parse", "HEAD").stdout, heads["gamma"])
            (tpl / "scratch.txt").write_text("x", encoding="utf-8")
            self.assertEqual(run(tpl, "scripts/update_all.py", str(base / "projects")).returncode, 1, "dirty template is refused")


class TemplateServiceTest(unittest.TestCase):
    """services/template_service.py: the actions behind the page, the API and the MCP server."""

    @classmethod
    def setUpClass(cls) -> None:
        """Import the service module."""
        from project_template.services import template_service

        cls.ts = template_service

    def test_validation(self) -> None:
        """Bad names, existing folders, python-only add-ons and foreign folders are refused before anything runs."""
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            for body in ({"name": "../evil", "parent": tmp}, {"name": "x", "parent": "relative"},
                         {"name": "x", "parent": tmp, "stack": "node", "addons": ["api"]},
                         {"name": "x", "parent": tmp, "skills": ["no-such-skill"]}):
                with self.assertRaises(ValueError, msg=body):
                    self.ts.create_steps(body)
            (parent / "taken").mkdir()
            (parent / "taken" / "file.txt").write_text("x", encoding="utf-8")
            with self.assertRaises(ValueError):
                self.ts.create_steps({"name": "taken", "parent": tmp})
            with self.assertRaises(ValueError):
                self.ts.project_command_steps({"path": tmp, "command": "status"})
            title, steps = self.ts.create_steps({"name": "ok", "parent": tmp, "addons": ["api"], "setup": True})
            self.assertEqual([s[0][-2:] for s in steps[1:]], [["doctor", "--fix"], ["setup", "--install"]])

    def test_create_job_uses_the_projects_own_data_dir(self) -> None:
        """A create job runs init + doctor; an inherited DATA_DIR (e.g. Open WebUI's) is not passed on."""
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "projects"
            parent.mkdir()
            preview = self.ts.data_preview({"name": "svc demo", "parent": str(parent)})
            self.assertEqual(preview["stored"], "../../projects-data/svc-demo")
            job = self.ts.wait_for(self.ts.RUNNER.start(*self.ts.create_steps({"name": "svc demo", "parent": str(parent), "stack": "generic"})))
            self.assertEqual(job.state, "done", "\n".join(job.log))
            self.assertTrue((Path(tmp) / "projects-data" / "svc-demo" / "input").is_dir())
            self.assertEqual([r["name"] for r in self.ts.list_projects(parent)], ["svc demo"])


class OverviewTest(unittest.TestCase):
    """Project overview: folder scan + registry, git state, push guard."""

    def test_overview_registry_and_push_guard(self) -> None:
        """Registered projects outside the folder are listed; moved ones show as missing; push needs an upstream."""
        from project_template.adapters import project_registry as registry
        from project_template.services import template_service as ts

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            original = os.environ["TEMPLATE_REGISTRY_FILE"]
            os.environ["TEMPLATE_REGISTRY_FILE"] = str(base / "registry.json")
            os.environ.pop("TEMPLATE_NO_REGISTRY", None)
            try:
                scaffold_project(base / "folder" / "inside", "inside", stack="generic")
                scaffold_project(base / "elsewhere" / "outside", "outside", stack="generic")
                registry.register(base / "elsewhere" / "outside", "init")
                registry.register(base / "gone", "migrate")
                rows = {r["name"]: r for r in ts.overview(base / "folder")}
                self.assertEqual(rows["inside"]["source"], "folder")
                self.assertEqual(rows["outside"]["source"], "registry")
                self.assertFalse(rows["gone"]["exists"])
                self.assertEqual(rows["inside"]["dirty"], 0)
                self.assertEqual(rows["inside"]["upstream"], "")
                with self.assertRaises(ValueError):
                    ts.push_steps({"path": rows["inside"]["path"]})
                self.assertTrue(registry.forget(rows["gone"]["path"]))
                self.assertNotIn("gone", {r["name"] for r in ts.overview(base / "folder")})
            finally:
                os.environ["TEMPLATE_REGISTRY_FILE"] = original
                os.environ["TEMPLATE_NO_REGISTRY"] = "1"


class TrackedProjectsTest(unittest.TestCase):
    """Registered projects outside the scanned folder take part in every action, not only the overview."""

    def setUp(self) -> None:
        """Use a temporary registry that records entries."""
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.saved = os.environ["TEMPLATE_REGISTRY_FILE"]
        os.environ["TEMPLATE_REGISTRY_FILE"] = str(self.base / "registry.json")
        os.environ.pop("TEMPLATE_NO_REGISTRY", None)

    def tearDown(self) -> None:
        """Restore the test registry settings."""
        os.environ["TEMPLATE_REGISTRY_FILE"] = self.saved
        os.environ["TEMPLATE_NO_REGISTRY"] = "1"
        self.tmp.cleanup()

    def test_registered_project_outside_the_folder_is_previewed_and_updated(self) -> None:
        """A project added with add_existing() shows up in the list, feedback, preview and update_all --registered."""
        from project_template.services import template_service as ts

        base = self.base
        tpl = base / "tpl"
        shutil.copytree(TEMPLATE_ROOT, tpl, ignore=shutil.ignore_patterns(".git", ".skills-cache", "__pycache__", ".venv", ".local"))
        run(tpl, "git", "init", "-q", "-b", "main")
        run(tpl, "git", "add", "-A")
        run(tpl, "git", "commit", "-qm", "template")
        for target in (base / "projects" / "inside", base / "elsewhere" / "outside"):
            res = run(tpl, "scripts/init_project.py", "--target", str(target), "--stack", "generic", "--framework", "vendored",
                      env={"TEMPLATE_NO_REGISTRY": "1"})
            self.assertEqual(res.returncode, 0, res.stderr)
        outside = base / "elsewhere" / "outside"
        self.assertNotIn("outside", {p["name"] for p in ts.list_projects(base / "projects")}, "not registered yet")
        self.assertTrue(ts.add_existing(str(outside))["added"])

        self.assertEqual({p["name"] for p in ts.list_projects(base / "projects")}, {"inside", "outside"})
        self.assertEqual(ts.feedback(base / "projects", True)["scanned"], 2)
        self.assertEqual({r["name"] for r in ts.update_preview(base / "projects")}, {"inside", "outside"})
        self.assertIn("--registered", ts.update_apply_steps(base / "projects")[1][0][0])
        self.assertEqual({r["source"] for r in ts.overview(base / "projects") if r["name"] == "outside"}, {"registry"})

        doctor = tpl / ".agents" / "bin" / "doctor.py"
        doctor.write_text(doctor.read_text(encoding="utf-8") + "\n# template improvement\n", encoding="utf-8")
        run(tpl, "git", "commit", "-qam", "improve")
        self.assertNotIn("`outside`", run(tpl, "scripts/update_all.py", str(base / "projects")).stdout, "folders only by default")
        preview = run(tpl, "scripts/update_all.py", str(base / "projects"), "--registered")
        self.assertIn("`outside`", preview.stdout, preview.stderr)
        res = run(tpl, "scripts/update_all.py", str(base / "projects"), "--registered", "--apply", "--yes")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("chore(framework): update to v", run(outside, "git", "log", "-1", "--pretty=%s").stdout)
        self.assertIn("# template improvement", (outside / ".agents" / "bin" / "doctor.py").read_text(encoding="utf-8"))

    def test_registering_an_invalid_folder_is_refused(self) -> None:
        """Only an existing template project can be added; anything else is refused and nothing is recorded."""
        from project_template.services import template_service as ts

        half = self.base / "half"
        (half / ".agents").mkdir(parents=True)
        (half / ".agents" / "framework.lock").write_text("{}", encoding="utf-8")  # no scripts/agentctl.py
        (self.base / "plain").mkdir()
        for raw in (str(self.base / "plain"), str(half), str(self.base / "missing"), "relative/path", str(TEMPLATE_ROOT)):
            with self.assertRaises(ValueError, msg=raw):
                ts.add_existing(raw)
        self.assertFalse((self.base / "registry.json").exists(), "nothing was recorded")
        scaffold_project(self.base / "ok", "ok", stack="generic", init_git_repo=False)
        self.assertTrue(ts.add_existing(str(self.base / "ok"))["added"])
        self.assertTrue(ts.register_existing(str(self.base / "ok"))["already"])
        self.assertFalse(ts.add_existing(str(self.base / "ok"))["added"], "registered once")
        with self.assertRaises(ValueError):
            ts.fetch_steps({"path": str(self.base / "ok")}, self.base)  # no git remote: nothing to fetch

    def test_terminated_projects_are_excluded_from_tracked(self) -> None:
        """Projects marked `status = "terminated"` in project.toml or registry are excluded from tracked_projects."""
        from project_template.services import update_all

        active = self.base / "active"
        by_toml = self.base / "by_toml"
        by_reg = self.base / "by_reg"
        for folder, name in ((active, "active"), (by_toml, "by_toml"), (by_reg, "by_reg")):
            scaffold_project(folder, name, stack="generic", init_git_repo=False)

        toml_path = by_toml / ".agents" / "project.toml"
        toml_path.write_text(
            toml_path.read_text(encoding="utf-8").replace('name = "by_toml"', 'name = "by_toml"\nstatus = "terminated"'),
            encoding="utf-8",
        )
        Path(os.environ["TEMPLATE_REGISTRY_FILE"]).write_text(
            json.dumps([{"path": str(by_reg), "name": "by_reg", "how": "existing", "status": "terminated"}]),
            encoding="utf-8",
        )

        tracked = update_all.tracked_projects([self.base], registered=True)
        self.assertEqual(tracked, [active.resolve()])


class DataDirOptionTest(unittest.TestCase):
    """`--data-dir`: same drive -> relative in .env.example; another drive -> absolute, only in .env."""

    def test_same_drive_is_relative_other_drive_only_in_env(self) -> None:
        """A chosen folder on the same drive is stored relative; on another drive it stays out of git."""
        import project_template.packs.stack_config as stack_config

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            scaffold_project(base / "projects" / "a", "a", stack="generic", init_git_repo=False, data_dir=base / "store" / "a data")
            self.assertIn("DATA_DIR=../../store/a data", (base / "projects" / "a" / ".env.example").read_text(encoding="utf-8"))
            self.assertFalse((base / "projects" / "a" / ".env").exists())
            original = stack_config._device
            stack_config._device = lambda p: 2 if "external" in str(p) else 1
            try:
                value, shareable = stack_config.data_dir_setting(base / "projects" / "b", "b", base / "external" / "b")
            finally:
                stack_config._device = original
            self.assertEqual((value, shareable), (str((base / "external" / "b").resolve()), False))


class TemplateLoggingTest(unittest.TestCase):
    """The template's own commands log to `<DATA_DIR>/logs/` with a run id (core rule 12)."""

    def test_init_project_writes_app_log_with_run_id(self) -> None:
        """`init_project.py` writes start / end lines tagged with one run id; the console stays as before."""
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            target = Path(tmp) / "projects" / "logged_app"
            res = run(TEMPLATE_ROOT, "scripts/init_project.py", "--target", str(target), "--stack", "generic", "--no-git", "--framework", "vendored",
                      env={"TEMPLATE_DATA_DIR": str(data), "LOG_TO_FILE": "true", "LOG_LEVEL": "INFO"})
            self.assertEqual(res.returncode, 0, res.stderr)
            log = (data / "logs" / "app.log").read_text(encoding="utf-8")
            start = re.search(r"INFO +\[([0-9a-f]{8})\] project_template\.config\.logging_setup:\w+:\d+ - command start init_project", log)
            self.assertIsNotNone(start, log)
            run_id = start.group(1) if start else ""
            self.assertRegex(log, rf"\[{run_id}\] project_template\.entrypoints\.init_cli:\w+:\d+ - created ")
            self.assertRegex(log, rf"\[{run_id}\] .* - command end init_project exit=0")
            self.assertNotIn("command start", res.stdout + res.stderr)  # log lines stay out of the console

    def test_failure_goes_to_errors_log_not_console_twice(self) -> None:
        """A refused init is printed once for the user and recorded in `errors.log`."""
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            target = Path(tmp) / "busy"
            target.mkdir()
            (target / "keep.txt").write_text("x", encoding="utf-8")
            res = run(TEMPLATE_ROOT, "scripts/init_project.py", "--target", str(target), "--stack", "generic", "--no-git", "--framework", "vendored",
                      env={"TEMPLATE_DATA_DIR": str(data), "LOG_TO_FILE": "true"})
            self.assertEqual(res.returncode, 1)
            self.assertEqual(res.stderr.count("not empty"), 1, res.stderr)
            self.assertIn("init refused", (data / "logs" / "errors.log").read_text(encoding="utf-8"))

    def test_data_dir_ignores_inherited_data_dir(self) -> None:
        """An inherited `DATA_DIR` (e.g. Open WebUI's) never moves the template's logs; `TEMPLATE_DATA_DIR` does."""
        from project_template.config import settings

        saved = {k: os.environ.get(k) for k in ("TEMPLATE_DATA_DIR", "DATA_DIR")}
        try:
            os.environ.pop("TEMPLATE_DATA_DIR")
            os.environ["DATA_DIR"] = "/somewhere/else"
            expected = settings.template_dotenv().get("DATA_DIR") or settings.DEFAULT_DATA_DIR
            self.assertEqual(settings.data_dir(), (TEMPLATE_ROOT / expected).resolve())
            os.environ["TEMPLATE_DATA_DIR"] = "/tmp/tpl-data"
            self.assertEqual(settings.data_dir(), Path("/tmp/tpl-data").resolve())
        finally:
            for key, value in saved.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value


if __name__ == "__main__":
    unittest.main()
