#!/usr/bin/env python3
"""End-to-end tests for the project template: scaffolding, framework types and the template layout.

Run:
    python3 -m unittest tests.test_framework -v
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from framework_support import (  # noqa: E402  (also isolates the tests from this machine)
    HAS_NODE,
    TEMPLATE_ROOT,
    run,
    scaffold_project,
)


class FrameworkTypesTest(unittest.TestCase):
    """R-17: the framework library every project receives passes mypy (not strict yet: tests/mypy_framework.ini)."""

    @unittest.skipUnless(importlib.util.find_spec("mypy"), "mypy is not installed in this interpreter")
    def test_framework_library_type_checks(self) -> None:
        """`.agents/lib` has no type errors under the framework mypy settings."""
        res = subprocess.run([sys.executable, "-m", "mypy", "--config-file", "tests/mypy_framework.ini", ".agents/lib"],
                             cwd=TEMPLATE_ROOT, capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, res.stdout[-3000:] + res.stderr[-1000:])


class ScaffoldTest(unittest.TestCase):
    """Project creation, structure and portability."""

    def setUp(self) -> None:
        """Create a temporary folder for each test."""
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self) -> None:
        """Remove the temporary folder."""
        self.tmp.cleanup()

    def test_python_project_structure(self) -> None:
        """The python stack gets the docs skeleton, lock, hooks, skills and passing starter code."""
        target = self.base / "demo_py"
        skills = scaffold_project(target, "demo_py", stack="python")
        for rel in (
            ".agents/project.toml", ".agents/framework.lock", ".agents/handoff/LATEST.md", "AGENTS.md", "CLAUDE.md",
            "docs/adr/DECISIONS.md", "docs/known-issues/KNOWN_ISSUES.md", "docs/specs/SPECS.md",
            "docs/architecture/ARCHITECTURE.md", "docs/adr/_TEMPLATE.md", "docs/known-issues/_TEMPLATE.md",
            "docs/specs/_TEMPLATE.md", ".agents/bin/conversations.py", ".agents/bin/check_staged.py",
            "docs/architecture/PROJECT_TREE.md", "scripts/agentctl.py", ".agents/bin/doctor.py", ".agents/bin/setup_env.py",
            ".agents/hooks/pre-commit", ".agents/skills/catalog.json",
        ):
            self.assertTrue((target / rel).exists(), rel)
        self.assertEqual(sorted(p.name for p in (target / "scripts").iterdir()), ["agentctl.py"], "scripts/ only holds the launcher")
        for template_only in (".agents/skills/skills.lock.json", ".agents/bin/sync_github_skills.py"):
            self.assertFalse((target / template_only).exists(), template_only)
        self.assertIn("api-adapter-scaffold", skills)
        self.assertNotIn("frontend-design", skills)
        self.assertFalse(list((target / ".agents" / "skills").glob("*/upstream")))
        self.assertEqual(run(target, "git", "config", "core.hooksPath").stdout.strip(), ".agents/hooks")
        self.assertIn("chore(init)", run(target, "git", "log", "--oneline").stdout)
        self.assertEqual(run(target, "git", "status", "--porcelain").stdout.strip(), "", "init leaves a clean tree")
        self.assertEqual(run(target, "-m", "unittest", "discover", "-s", "tests").returncode, 0)
        guard = run(target, ".agents/skills/code-review-guard/scripts/review_guard.py")
        self.assertEqual(guard.returncode, 0, guard.stdout)

    def test_agents_md_blocks_are_generated(self) -> None:
        """AGENTS.md stays small (no tree or skills copy, SPEC-003 R8.6); GEMINI.md lists the skills."""
        target = self.base / "blocks"
        scaffold_project(target, "blocks", stack="python", init_git_repo=False)
        agents = (target / "AGENTS.md").read_text(encoding="utf-8")
        self.assertNotIn("<!-- TREE_START -->", agents)
        self.assertNotIn("<!-- SKILLS_START -->", agents)
        self.assertIn(".agents/", (target / "docs" / "architecture" / "PROJECT_TREE.md").read_text(encoding="utf-8"))
        self.assertIn("session-closeout", (target / "GEMINI.md").read_text(encoding="utf-8"))
        self.assertEqual(run(target, ".agents/bin/update_tree.py", "--check").returncode, 0)

    def test_only_one_readme_and_templates_everywhere(self) -> None:
        """Only the root has README.md; every docs folder has an index and a `_TEMPLATE.md`."""
        for stack in ("python", "generic"):
            target = self.base / f"names_{stack}"
            scaffold_project(target, f"names_{stack}", stack=stack, init_git_repo=False)
            readmes = [p.relative_to(target).as_posix() for p in target.rglob("README.md") if ".git" not in p.parts]
            self.assertEqual(readmes, ["README.md"], stack)
            self.assertFalse((target / "docs" / "adr" / "000-template.md").exists())
        self.assertTrue((self.base / "names_generic" / "src" / "config" / "LAYER.md").exists())

    def test_tracker_uses_folder_template(self) -> None:
        """`tracker_cli --add-issue` fills the folder's `_TEMPLATE.md` (custom edits included)."""
        target = self.base / "tracker"
        scaffold_project(target, "tracker", stack="python", init_git_repo=False)
        template = target / "docs" / "known-issues" / "_TEMPLATE.md"
        template.write_text(template.read_text(encoding="utf-8") + "\n## 5. 自訂欄位\n", encoding="utf-8")
        tool = ".agents/skills/adr-issue-tracker/scripts/tracker_cli.py"
        res = run(target, tool, "--add-issue", "api-timeout", "--title", "API | timeout", "--summary", "504 from upstream", "--agent", "cursor")
        self.assertEqual(res.returncode, 0, res.stderr)
        record = (target / "docs" / "known-issues" / "001-api-timeout.md").read_text(encoding="utf-8")
        self.assertIn("# ISSUE-001：API | timeout", record)
        self.assertIn("504 from upstream", record)
        self.assertIn("`cursor`", record)
        self.assertIn("自訂欄位", record)
        self.assertNotIn("{{", record)
        index = (target / "docs" / "known-issues" / "KNOWN_ISSUES.md").read_text(encoding="utf-8")
        self.assertIn("[ISSUE-001](001-api-timeout.md)", index)
        self.assertIn("API \\| timeout", index)
        run(target, tool, "--add-adr", "cache", "--title", "Use LRU")
        self.assertTrue((target / "docs" / "adr" / "001-cache.md").exists(), "_TEMPLATE.md is not counted as a record")
        status = run(target, "scripts/agentctl.py", "status").stdout
        self.assertNotIn("_TEMPLATE", status)
        self.assertNotIn("SESSIONS.md", status)

    def test_non_empty_target_is_refused(self) -> None:
        """Bug 5: an existing folder is not overwritten unless --force is given."""
        target = self.base / "existing"
        target.mkdir()
        (target / "README.md").write_text("my notes", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            scaffold_project(target, "existing", stack="generic")
        self.assertEqual((target / "README.md").read_text(encoding="utf-8"), "my notes")
        scaffold_project(target, "existing", stack="generic", force=True)
        self.assertEqual(run(target, "git", "log", "--oneline").stdout.strip(), "", "no automatic commit into an existing folder")

    def test_every_project_knows_the_local_ai_tools(self) -> None:
        """Every project gets LOCAL_AI_ENVIRONMENT.md; AGENTS.md and the other entry files say to confirm web requests with it."""
        for stack in ("python", "generic"):
            target = self.base / f"ai_{stack}"
            scaffold_project(target, f"ai_{stack}", stack=stack, init_git_repo=False)
            guide = (target / "docs" / "standards" / "LOCAL_AI_ENVIRONMENT.md").read_text(encoding="utf-8")
            for needle in ("127.0.0.1:8080", "11434", "確認需求", "confirm"):
                self.assertIn(needle, guide, stack)
            for rel in ("AGENTS.md", "GEMINI.md"):
                text = (target / rel).read_text(encoding="utf-8")
                self.assertIn("LOCAL_AI_ENVIRONMENT.md", text, rel)
                self.assertIn("確認需求", text, rel)

    def test_mobile_addon_layout_rules_and_offline_tests(self) -> None:
        """`--with mobile` adds a layered Expo app, its rules, CI, Brewfile, and blocks signing keys; `--stack mobile` is app-only."""
        target = self.base / "phone"
        scaffold_project(target, "phone", stack="python", addons=["api", "mobile"])
        for rel in ("mobile/package.json", "mobile/app.json", "mobile/tsconfig.json", "mobile/index.ts", "mobile/MOBILE.md",
                    "mobile/.env.example", "mobile/src/config/env.ts", "mobile/src/config/logger.ts", "mobile/src/domain/models.ts",
                    "mobile/src/services/greeting.ts", "mobile/src/adapters/api.ts", "mobile/src/entrypoints/App.tsx",
                    "mobile/test/greeting.test.ts", "Brewfile", ".nvmrc"):
            self.assertTrue((target / rel).exists(), rel)
        pkg = json.loads((target / "mobile" / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(pkg["scripts"]["tunnel"], "expo start --tunnel")
        self.assertIn("@expo/ngrok", pkg["devDependencies"], "--tunnel never installs anything globally")
        self.assertIn("node-linker=hoisted", (target / "mobile" / ".npmrc").read_text(encoding="utf-8"))
        toml = (target / ".agents" / "project.toml").read_text(encoding="utf-8")
        self.assertIn('"mobile/src"', toml)
        self.assertIn("(cd mobile && node --test)", toml)
        self.assertIn("(cd mobile && pnpm exec tsc --noEmit)", toml)
        for needle in ("mobile/ios/", "mobile/android/", "*.jks", "*.mobileprovision", "node_modules/"):
            self.assertIn(needle, (target / ".gitignore").read_text(encoding="utf-8"))
        ci = (target / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("working-directory: mobile", ci)
        agents = (target / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("expo start --tunnel", agents)
        self.assertIn("adb reverse", agents)
        self.assertEqual(run(target, ".agents/skills/code-review-guard/scripts/review_guard.py").returncode, 0)
        self.assertEqual(run(target, "scripts/agentctl.py", "graph").returncode, 0)
        check = run(target, "scripts/agentctl.py", "check")
        self.assertIn("尚未安裝 mobile/node_modules", check.stdout, "the mobile type check waits for pnpm install")
        if HAS_NODE:
            self.assertEqual(run(target / "mobile", "node", "--test").returncode, 0, "TypeScript tests run with no install")
        (target / "mobile" / "release.jks").write_bytes(b"key")
        run(target, "git", "add", "-f", "mobile/release.jks")
        blocked = run(target, "git", "commit", "-m", "chore: key")
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("signing", blocked.stdout + blocked.stderr)
        only = self.base / "apponly"
        scaffold_project(only, "apponly", stack="mobile", init_git_repo=False)
        self.assertFalse((only / "src").exists(), "app-only project keeps its code in mobile/")
        self.assertIn('source_roots = ["mobile/src"]', (only / ".agents" / "project.toml").read_text(encoding="utf-8"))

    def test_all_stacks_pass_guard_and_graph(self) -> None:
        """Every stack's starter code follows the comment and layer rules."""
        for stack in ("node", "gas", "go", "rust", "generic", "both", "all", "mobile"):
            target = self.base / f"p_{stack}"
            scaffold_project(target, f"p_{stack}", stack=stack, init_git_repo=False)
            guard = run(target, ".agents/skills/code-review-guard/scripts/review_guard.py")
            self.assertEqual(guard.returncode, 0, f"{stack}: {guard.stdout}")
            self.assertEqual(run(target, "scripts/agentctl.py", "graph").returncode, 0, stack)
            self.assertFalse((target / "docs" / "architecture" / "AGENT_AUDIT_REPORT.md").exists(), "reports are on demand")
            graph = json.loads((target / ".agents" / "cache" / "graph.json").read_text(encoding="utf-8"))
            self.assertEqual(graph["layer_violations"], [], stack)

    def test_ci_workflow_matches_stack(self) -> None:
        """Each stack gets a CI workflow with its own toolchain and test command."""
        expectations = {
            # Python tests run under coverage in CI's parallel `tests` job (SPEC-003 R3.4)
            "python": ("setup-uv", "coverage run --source=src -m unittest discover -s tests -t . -b", "uv sync", "uv run python scripts/agentctl.py check"),
            "node": ("pnpm/action-setup", "node-version-file: .nvmrc", "pnpm install", "python3 scripts/agentctl.py check"),
            "gas": ("pnpm/action-setup", "node --test", "pnpm install", "python3 scripts/agentctl.py check"),
            "go": ("setup-go", "go test ./...", "python3 scripts/agentctl.py check"),
        }
        for stack, needles in expectations.items():
            target = self.base / f"ci_{stack}"
            scaffold_project(target, f"ci_{stack}", stack=stack, init_git_repo=False)
            workflow = (target / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
            self.assertTrue(workflow.startswith("# ==="), "header comment")
            self.assertIn("continue-on-error: true", workflow)
            self.assertNotIn("pip install", workflow)
            for needle in needles:
                self.assertIn(needle, workflow, stack)
        self.assertNotIn("setup-node", (self.base / "ci_python" / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
        target = self.base / "ci_python_gas"
        scaffold_project(target, "ci_python_gas", stack="python", addons=["gas"], init_git_repo=False)
        workflow = (target / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("working-directory: gas", workflow)
        self.assertIn("(cd gas && node --test)", workflow)

    def test_python_project_is_isolated_and_pinned(self) -> None:
        """Python projects pin 3.11, use uv-managed Python and never mention global pip."""
        target = self.base / "iso"
        scaffold_project(target, "iso", stack="python", init_git_repo=False)
        self.assertEqual((target / ".python-version").read_text(encoding="utf-8").strip(), "3.11")
        pyproject = (target / "pyproject.toml").read_text(encoding="utf-8")
        for needle in ('requires-python = ">=3.11"', 'python-preference = "only-managed"', "[dependency-groups]", "ruff", "mypy",
                       "[tool.mypy]", "strict = true", "[project.scripts]"):
            self.assertIn(needle, pyproject)
        toml = (target / ".agents" / "project.toml").read_text(encoding="utf-8")
        self.assertIn('test = "uv run python -m unittest discover -s tests -t . -b"', toml)
        self.assertIn("uv run ruff check .", toml)
        self.assertIn('typecheck = "uv run mypy"', toml)
        self.assertIn("OLLAMA_BASE_URL=http://127.0.0.1:11434", (target / ".env.example").read_text(encoding="utf-8"))
        for rel in ("README.md", "AGENTS.md", "GEMINI.md"):
            text = (target / rel).read_text(encoding="utf-8")
            self.assertIn("uv", text, rel)
        self.assertTrue((target / "src" / "iso" / "entrypoints" / "cli.py").exists())
        self.assertTrue((target / "src" / "iso" / "config" / "logging_setup.py").exists())
        check = run(target, "scripts/agentctl.py", "check")
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        self.assertIn("略過 lint", check.stdout, "lint waits for the project .venv instead of installing anything")
        self.assertIn("略過 typecheck", check.stdout)

    def test_python_with_web_and_gas_addons(self) -> None:
        """`--with web gas` keeps each part in its own folder with its own source root."""
        target = self.base / "mix"
        skills = scaffold_project(target, "mix", stack="python", addons=["web", "gas"], timezone="Asia/Kuala_Lumpur", init_git_repo=False)
        self.assertIn("frontend-design", skills)
        for rel in ("src/mix/services/greeting.py", "web/index.html", "web/app.js", "gas/src/Main.js", "gas/.claspignore",
                    "gas/.clasp.json.example", "gas/GAS.md", "gas/Code.gs"):
            self.assertTrue((target / rel).exists(), rel)
        self.assertFalse((target / "package.json").exists(), "Node files stay inside gas/")
        toml = (target / ".agents" / "project.toml").read_text(encoding="utf-8")
        self.assertIn('source_roots = ["src/mix", "web", "gas/src"]', toml)
        self.assertEqual(json.loads((target / "gas" / "appsscript.json").read_text(encoding="utf-8"))["timeZone"], "Asia/Kuala_Lumpur")
        gas_pkg = json.loads((target / "gas" / "package.json").read_text(encoding="utf-8"))
        self.assertIn("@google/clasp", gas_pkg["devDependencies"])
        self.assertTrue((target / ".nvmrc").exists())
        if shutil.which("pnpm"):
            self.assertTrue(gas_pkg["packageManager"].startswith("pnpm@"), "pnpm version pinned for corepack")
        self.assertIn("--bind 127.0.0.1", (target / "web" / "WEB.md").read_text(encoding="utf-8"))
        self.assertEqual(run(target, ".agents/skills/code-review-guard/scripts/review_guard.py").returncode, 0)
        self.assertEqual(run(target, "scripts/agentctl.py", "graph").returncode, 0)
        graph = json.loads((target / ".agents" / "cache" / "graph.json").read_text(encoding="utf-8"))
        self.assertIn("src/mix/services/greeting.py", [n["path"] for n in graph["nodes"]])
        if HAS_NODE:
            self.assertEqual(run(target / "gas", "node", "--test").returncode, 0)
            self.assertEqual(run(target, "node", "gas/dev/build.js", "--check").returncode, 0)

    def test_api_and_db_addons(self) -> None:
        """`--with api db web` creates FastAPI + SQLAlchemy/Alembic code that follows every rule."""
        target = self.base / "apidb"
        scaffold_project(target, "apidb", stack="python", addons=["api", "db", "web"], init_git_repo=False)
        pkg = target / "src" / "apidb"
        for rel in ("entrypoints/http/app.py", "entrypoints/http/schemas.py", "entrypoints/http/server.py",
                    "adapters/db/models.py", "adapters/db/session.py", "adapters/db/repository.py"):
            self.assertTrue((pkg / rel).exists(), rel)
        for rel in ("alembic.ini", "alembic/env.py", "alembic/script.py.mako", "tests/test_api.py", "tests/test_db.py"):
            self.assertTrue((target / rel).exists(), rel)
        self.assertFalse((target / "data").exists(), "data lives in DATA_DIR, outside the project")
        pyproject = (target / "pyproject.toml").read_text(encoding="utf-8")
        for dep in ("fastapi", "pydantic", "uvicorn", "sqlalchemy", "alembic", "httpx", "apidb-server"):
            self.assertIn(dep, pyproject)
        toml = (target / ".agents" / "project.toml").read_text(encoding="utf-8")
        self.assertIn("alembic upgrade head && uv run alembic check", toml)
        self.assertIn('"flask:', toml, "new projects forbid Flask")
        self.assertIn('"alembic"', toml.split("source_roots")[1].split("\n")[0])
        env = (target / ".env.example").read_text(encoding="utf-8")
        self.assertIn("HTTP_HOST=127.0.0.1", env)
        self.assertIn("DATABASE_URL=", env)
        self.assertIn("DATA_DIR=../../projects-data/apidb", env)
        self.assertIn("/data/", (target / ".gitignore").read_text(encoding="utf-8"))
        self.assertIn("<data_dir>/db/app.db", (pkg / "config" / "settings.py").read_text(encoding="utf-8"))
        settings = (pkg / "config" / "settings.py").read_text(encoding="utf-8")
        self.assertIn('http_host: str = "127.0.0.1"', settings)
        guard = run(target, ".agents/skills/code-review-guard/scripts/review_guard.py")
        self.assertEqual(guard.returncode, 0, guard.stdout)
        self.assertNotIn("IMPORTANT", guard.stdout, "starter code has no size warnings")
        with self.assertRaises(ValueError):
            scaffold_project(self.base / "bad", "bad", stack="node", addons=["api"], init_git_repo=False)

    def test_aliases_map_to_addons(self) -> None:
        """`both` = python + web and `all` = python + web + gas."""
        target = self.base / "alias_all"
        scaffold_project(target, "alias_all", stack="all", init_git_repo=False)
        toml = (target / ".agents" / "project.toml").read_text(encoding="utf-8")
        self.assertIn('stack = "python"', toml)
        self.assertIn('addons = ["web", "gas"]', toml)

    def test_tree_check_ignores_build_output(self) -> None:
        """Install artifacts (git-ignored) do not make `update_tree --check` fail in CI."""
        target = self.base / "artifacts"
        scaffold_project(target, "artifacts", stack="python")
        (target / "src" / "artifacts.egg-info").mkdir()
        (target / "src" / "artifacts.egg-info" / "PKG-INFO").write_text("x", encoding="utf-8")
        (target / "node_modules").mkdir()
        self.assertEqual(run(target, ".agents/bin/update_tree.py", "--check").returncode, 0)
        self.assertEqual(run(target, "scripts/agentctl.py", "check").returncode, 0)

    def test_doctor_repairs_a_fresh_clone(self) -> None:
        """A clone on another machine gets hooks and skill links back via doctor --fix."""
        origin = self.base / "origin"
        scaffold_project(origin, "origin", stack="python")
        clone = self.base / "clone"
        run(self.base, "git", "clone", "--quiet", str(origin), str(clone))
        self.assertFalse((clone / ".claude" / "skills").exists(), ".claude/skills is per-machine")
        self.assertEqual(run(clone, ".agents/bin/doctor.py").returncode, 1)
        fixed = run(clone, ".agents/bin/doctor.py", "--fix")
        self.assertEqual(fixed.returncode, 0, fixed.stdout)
        self.assertEqual(run(clone, "git", "config", "core.hooksPath").stdout.strip(), ".agents/hooks")
        self.assertTrue((clone / ".claude" / "skills" / "session-closeout" / "SKILL.md").exists())


class TemplateLayoutTest(unittest.TestCase):
    """The template is laid out like the projects it creates (it is one of them)."""

    def test_template_has_the_generated_layout(self) -> None:
        """Every top-level entry of the template exists in a generated project, and framework files share their paths."""
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "layout_demo"
            scaffold_project(target, "layout_demo", stack="python", addons=["api"], extra_skills=["legacy-migration"])
            tracked = run(TEMPLATE_ROOT, "git", "ls-files", "--cached", "--others", "--exclude-standard").stdout.split()
            template_top = {rel.split("/", 1)[0] for rel in tracked if (TEMPLATE_ROOT / rel).exists()}
            project_top = {rel.split("/", 1)[0] for rel in run(target, "git", "ls-files").stdout.split()}
            project_top.add("uv.lock")  # the tests skip `uv lock` (offline); real projects have it
            project_top |= {"LICENSE", "NOTICE"}  # each project picks its own license (`--license`); these are the template's
            self.assertEqual(template_top - project_top, set(), "the template has folders a project does not have")
            for rel in ("AGENTS.md", ".agents/project.toml", ".agents/handoff/LATEST.md", "docs/adr/DECISIONS.md",
                        "docs/standards/PROJECT_RULES.md", "scripts/agentctl.py", "pyproject.toml"):
                self.assertTrue((TEMPLATE_ROOT / rel).is_file(), rel)
            for layer in ("entrypoints", "services", "adapters", "config"):
                self.assertTrue((TEMPLATE_ROOT / "src" / "project_template" / layer / "__init__.py").is_file(), layer)
            for rel in run(target, "git", "ls-files", ".agents/bin", ".agents/lib", ".agents/hooks", "docs/standards", "scripts").stdout.split():
                if rel != "docs/standards/PROJECT_RULES.md":
                    self.assertEqual((target / rel).read_bytes(), (TEMPLATE_ROOT / rel).read_bytes(), f"{rel} differs from the template")

    def test_template_version_is_the_framework_version(self) -> None:
        """`pyproject.toml` of the template carries the framework version every project records."""
        sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
        import project_config

        pyproject = (TEMPLATE_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn(f'version = "{project_config.FRAMEWORK_VERSION}"', pyproject)

    def test_template_passes_its_own_check(self) -> None:
        """`agentctl check` passes in the template itself (comments, layers, secrets, tree).

        It runs in a temporary worktree holding the current changes, so `check`'s automatic fixes never
        touch the real working tree (SPEC-011 R18) and parallel test classes do not see it change.

        @spec SPEC-002 S5
        @spec SPEC-011 S15
        """
        before = run(TEMPLATE_ROOT, "git", "status", "--porcelain").stdout
        with tempfile.TemporaryDirectory() as tmp:
            worktree = Path(tmp) / "wt"
            run(TEMPLATE_ROOT, "git", "worktree", "add", "--detach", "-q", str(worktree), "HEAD")
            try:
                diff = subprocess.run(["git", "diff", "HEAD", "--binary"], cwd=TEMPLATE_ROOT, capture_output=True, check=True).stdout
                if diff:
                    subprocess.run(["git", "apply", "--whitespace=nowarn"], cwd=worktree, input=diff, capture_output=True, check=True)
                for rel in run(TEMPLATE_ROOT, "git", "ls-files", "--others", "--exclude-standard").stdout.splitlines():
                    (worktree / rel).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(TEMPLATE_ROOT / rel, worktree / rel)
                if (TEMPLATE_ROOT / ".venv").is_dir():  # lint and typecheck use the template's tools without reinstalling
                    (worktree / ".venv").symlink_to(TEMPLATE_ROOT / ".venv")
                res = run(worktree, "scripts/agentctl.py", "check", env={"UV_NO_SYNC": "1"})
                self.assertNotIn("略過 lint", res.stdout, "lint must really run")
            finally:
                run(TEMPLATE_ROOT, "git", "worktree", "remove", "--force", str(worktree))
                run(TEMPLATE_ROOT, "git", "worktree", "prune")
        self.assertEqual(res.returncode, 0, res.stdout[-3000:] + res.stderr[-2000:])
        self.assertEqual(run(TEMPLATE_ROOT, "git", "status", "--porcelain").stdout, before, "the real working tree is unchanged")


if __name__ == "__main__":
    unittest.main()
