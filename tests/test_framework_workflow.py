#!/usr/bin/env python3
"""Workflow tests on generated projects: commit, closeout, safety rules, guard and logger rules.

Run:
    python3 -m unittest tests.test_framework_workflow -v
"""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from framework_support import (  # noqa: E402  (also isolates the tests from this machine)
    HAS_NODE,
    PY_CMD,
    TEMPLATE_ROOT,
    git_log_body,
    review_guard,
    run,
    scaffold_project,
)


class WorkflowTest(unittest.TestCase):
    """Commit, handoff, closeout and audit as agents would use them."""

    def setUp(self) -> None:
        """Scaffold one python project per test."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "collab"
        scaffold_project(self.root, "collab", stack="python")
        self.pkg = self.root / "src" / "collab"
        # Run the project's tests with this interpreter instead of `uv run` so unit tests stay offline
        toml = self.root / ".agents" / "project.toml"
        text = toml.read_text(encoding="utf-8")
        text = text.replace('test = "uv run python -m unittest discover -s tests -t . -b"', f'test = "{PY_CMD} -m unittest discover -s tests -v"')
        toml.write_text(text, encoding="utf-8")
        run(self.root, "git", "commit", "-qam", "chore(test): offline test command\n\nAgent: test-harness")

    def tearDown(self) -> None:
        """Remove the temporary project."""
        self.tmp.cleanup()

    def write_documented_module(self, rel: str) -> None:
        """Write a small module that satisfies the comment rules.

        Args:
            rel: Path relative to the project root.
        """
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('"""Cache helpers."""\n\nimport logging\n\nlogger = logging.getLogger(__name__)\n\n\ndef ttl(seconds: int) -> int:\n    """Clamp a TTL.\n\n    Args:\n        seconds: Requested TTL.\n\n    Returns:\n        TTL between 1 and 3600.\n    """\n    return max(1, min(seconds, 3600))\n', encoding="utf-8")

    def test_commit_handles_paths_and_attribution(self) -> None:
        """Bug 1: the first `git status` line and names with spaces/CJK are committed intact."""
        greeting = self.pkg / "services" / "greeting.py"
        greeting.write_text(greeting.read_text(encoding="utf-8") + "\n# tweak\n", encoding="utf-8")
        (self.root / "docs" / "specs" / "登入 規格.md").write_text("# 登入規格\n", encoding="utf-8")
        self.write_documented_module("src/collab/services/cache.py")
        res = run(self.root, "scripts/agentctl.py", "commit", "--agent", "claude-code", "--model", "claude-opus-5-5")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        files = run(self.root, "git", "-c", "core.quotePath=false", "show", "--name-only", "--pretty=format:").stdout
        for rel in ("src/collab/services/greeting.py", "docs/specs/登入 規格.md", "src/collab/services/cache.py"):
            self.assertIn(rel, files)
        body = git_log_body(self.root)
        for expected in ("[agent:claude-code]", "Agent: claude-code", "Model: claude-opus-5-5", "Version: v0.1.0"):
            self.assertIn(expected, body)
        changelog = (self.root / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertNotIn("## [0.2.0]", changelog, "commits do not bump the version")
        unreleased = "".join(f.read_text(encoding="utf-8") for f in (self.root / "changelog.d").glob("2*.md"))  # SPEC-008 fragments
        self.assertIn("### Added", unreleased)
        self.assertIn("by `@claude-code`", unreleased)
        self.assertEqual(run(self.root, "git", "status", "--porcelain").stdout.strip(), "")

    def test_data_dir_is_relative_to_the_project(self) -> None:
        """The default DATA_DIR is ../../projects-data/<name>, read from the project folder (not the cwd), and follows a move."""
        self.assertIn("DATA_DIR=../../projects-data/collab", (self.root / ".env.example").read_text(encoding="utf-8"))
        code = "from collab.config.settings import load_config; print(load_config().data_dir)"
        elsewhere = Path(self.tmp.name)
        env = {"PYTHONPATH": str(self.root / "src"), "DATA_DIR": ""}
        cmd = [sys.executable, "-c", "import os; os.environ.pop('DATA_DIR'); " + code]
        out = subprocess.run(cmd, cwd=elsewhere, capture_output=True, text=True, env={**os.environ, **env})
        self.assertEqual(Path(out.stdout.strip()), (self.root.parent.parent / "projects-data" / "collab").resolve(), out.stderr)
        rel = run(elsewhere, sys.executable, "-c", code, env={**env, "DATA_DIR": "../data-here"})
        self.assertEqual(Path(rel.stdout.strip()), (self.root.parent / "data-here").resolve(), "relative to the project, not the cwd")
        (self.root / ".env").write_text("DATA_DIR=../../projects-data/collab\n", encoding="utf-8")
        report = subprocess.run([sys.executable, ".agents/bin/doctor.py"], cwd=self.root, capture_output=True, text=True,
                                env={k: v for k, v in os.environ.items() if k != "DATA_DIR"})
        self.assertIn(str((self.root.parent.parent / "projects-data" / "collab").resolve()), report.stdout)

    def test_moving_the_project_folder(self) -> None:
        """Nothing tracked depends on the folder path: a moved / renamed project keeps a clean tree and passes check."""
        moved = Path(self.tmp.name) / "elsewhere" / "renamed copy"
        moved.parent.mkdir(parents=True)
        shutil.move(str(self.root), str(moved))
        self.assertEqual(run(moved, "scripts/agentctl.py", "tree", "--check").returncode, 0, "tree uses the project name, not the folder")
        self.assertEqual(run(moved, "scripts/agentctl.py", "check").returncode, 0)
        self.assertEqual(run(moved, "git", "status", "--porcelain").stdout.strip(), "")
        self.assertEqual(run(moved, "git", "config", "core.hooksPath").stdout.strip(), ".agents/hooks", "hooks path is relative")
        venv_bin = moved / ".venv" / "bin"
        venv_bin.mkdir(parents=True)
        (venv_bin / "mypy").write_text("#!/old/place/.venv/bin/python\nimport mypy\n", encoding="utf-8")
        sys.path.insert(0, str(moved / ".agents" / "lib"))
        import importlib

        project_config = importlib.import_module("project_config")
        self.assertTrue(project_config.venv_moved(moved), "a .venv built in another folder is detected")
        (venv_bin / "mypy").write_text(f"#!{moved / '.venv' / 'bin' / 'python'}\nimport mypy\n", encoding="utf-8")
        self.assertFalse(project_config.venv_moved(moved))
        sys.path.pop(0)

    def test_logging_traces_runs_and_blocks_print(self) -> None:
        """The CLI logs to DATA_DIR/logs with a run id and line info; stdout keeps only the result; print in services is blocked."""
        data = Path(self.tmp.name) / "data"
        env = {"PYTHONPATH": str(self.root / "src"), "DATA_DIR": str(data), "LOG_TO_FILE": "true", "LOG_LEVEL": "INFO"}
        res = run(self.root, sys.executable, "-m", "collab.entrypoints.cli", "--name", "Ann", env=env)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.stdout.strip(), "Hello, Ann!", "logs go to stderr, the result to stdout")
        app_log = (data / "logs" / "app.log").read_text(encoding="utf-8")
        run_id = re.search(r"\[([0-9a-f]{8})\] .*run started", app_log).group(1)
        self.assertRegex(app_log, rf"INFO +\[{run_id}\] collab\.services\.greeting:create_greeting:\d+ - greeting user='Ann'")
        self.assertTrue((data / "logs" / "errors.log").exists())
        service = self.pkg / "services" / "greeting.py"
        service.write_text(service.read_text(encoding="utf-8") + "\n\ndef debug_dump(x: int) -> None:\n    \"\"\"Dump.\n\n    Args:\n        x: Value.\n    \"\"\"\n    print(x)\n", encoding="utf-8")
        guard = run(self.root, ".agents/skills/code-review-guard/scripts/review_guard.py")
        self.assertEqual(guard.returncode, 1)
        self.assertIn("[Logging]", guard.stdout)

    def test_check_passes_right_after_adding_files(self) -> None:
        """`agentctl check` refreshes the tree locally, so a new file never fails it; `tree --check` stays strict."""
        self.write_documented_module("src/collab/services/cache.py")
        self.assertEqual(run(self.root, "scripts/agentctl.py", "tree", "--check").returncode, 1, "tree is stale before check")
        res = run(self.root, "scripts/agentctl.py", "check")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("cache.py", (self.root / "docs" / "architecture" / "PROJECT_TREE.md").read_text(encoding="utf-8"))
        self.assertEqual(run(self.root, "scripts/agentctl.py", "tree", "--check").returncode, 0)
        self.assertNotIn("cache.py", (self.root / "AGENTS.md").read_text(encoding="utf-8"), "AGENTS.md lists folders only")

    def test_adapters_follow_agents_md_rules(self) -> None:
        """Entry files copy the AGENTS.md rules block; editing AGENTS.md + sync updates all of them."""
        agents = self.root / "AGENTS.md"
        agents.write_text(agents.read_text(encoding="utf-8").replace("<!-- RULES_END -->", "12. **Custom rule**: say hello.\n<!-- RULES_END -->"), encoding="utf-8")
        self.assertEqual(run(self.root, "scripts/agentctl.py", "sync").returncode, 0)
        claude = (self.root / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("@AGENTS.md", claude)
        self.assertNotIn("核心規則", claude, "Claude imports AGENTS.md instead of a copy")
        gemini = (self.root / "GEMINI.md").read_text(encoding="utf-8")  # only Claude Code + Antigravity (ADR-007)
        self.assertIn("12. **Custom rule**: say hello.", gemini)
        self.assertIn("## 3. 核心規則", gemini)
        self.assertFalse((self.root / ".cursor").exists())

    def test_commit_keeps_the_handoff_board_current(self) -> None:
        """Commits keep the board consistent without a timeline entry per commit and stay attributed (SPEC-008 R6, R7)."""
        sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))
        import scan_compliance

        board_file = self.root / ".agents" / "handoff" / "LATEST.md"
        entries_before = board_file.read_text(encoding="utf-8").count("### [")
        for name in ("cache", "queue"):
            self.write_documented_module(f"src/collab/services/{name}.py")
            res = run(self.root, "scripts/agentctl.py", "commit", "--agent", "claude-code", "-m", f"feat(services): add {name}")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(scan_compliance.unattributed_commit_issues(self.root), [])
        self.assertEqual(board_file.read_text(encoding="utf-8").count("### ["), entries_before, "no timeline entry per commit")

    def test_release_turns_unreleased_into_version_and_tag(self) -> None:
        """`finish --tag` release step: Unreleased → [0.2.0], version files bumped, commit + local tag."""
        self.write_documented_module("src/collab/services/cache.py")
        self.assertEqual(run(self.root, "scripts/agentctl.py", "commit", "--agent", "claude-code").returncode, 0)
        code = "import sys; sys.path[:0] = ['.agents/bin', '.agents/lib']; import finish, project_config; print(finish.release(project_config.load_config(), 'auto'))"
        res = run(self.root, sys.executable, "-c", code, env={"AI_AGENT_NAME": "claude-code"})
        self.assertEqual(res.stdout.strip().splitlines()[-1:], ["v0.2.0"], res.stdout + res.stderr)
        changelog = (self.root / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertRegex(changelog, r"## \[Unreleased\]\s+## \[0\.2\.0\] - \d{4}-\d{2}-\d{2}\s+### Added")
        self.assertIn('version = "0.2.0"', (self.root / "pyproject.toml").read_text(encoding="utf-8"))
        sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))
        import scan_compliance

        self.assertEqual(scan_compliance.unattributed_commit_issues(self.root), [], "the release commit is attributed")
        self.assertEqual(run(self.root, "git", "tag", "--list").stdout.strip(), "v0.2.0")
        self.assertIn("chore(release): v0.2.0", run(self.root, "git", "log", "-1", "--pretty=%s").stdout)
        self.assertEqual(run(self.root, "git", "status", "--porcelain").stdout.strip(), "")

    def test_secret_in_new_file_blocks_and_rolls_back(self) -> None:
        """Bugs 6 and 7: a token in an untracked file blocks the commit and edits are restored."""
        changelog_before = (self.root / "CHANGELOG.md").read_text(encoding="utf-8")
        head_before = run(self.root, "git", "rev-parse", "HEAD").stdout
        (self.root / "notes.txt").write_text("token = ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4\n", encoding="utf-8")
        self.write_documented_module("src/collab/services/cache.py")
        res = run(self.root, ".agents/bin/auto_commit.py", "--agent", "claude-code")
        self.assertEqual(res.returncode, 1)
        self.assertIn("SECURITY BLOCK", res.stderr)
        self.assertEqual(run(self.root, "git", "rev-parse", "HEAD").stdout, head_before)
        self.assertEqual((self.root / "CHANGELOG.md").read_text(encoding="utf-8"), changelog_before)
        self.assertEqual(run(self.root, "git", "diff", "--cached", "--name-only").stdout.strip(), "")

    def test_hook_blocks_env_file_and_undocumented_code(self) -> None:
        """The versioned pre-commit hook blocks `.env` and code without docstrings."""
        (self.root / "config").mkdir()
        (self.root / "config" / ".env").write_text("APP_ENV=prod\n", encoding="utf-8")
        run(self.root, "git", "add", "-f", "config/.env")
        self.assertNotEqual(run(self.root, "git", "commit", "-m", "x").returncode, 0)
        run(self.root, "git", "rm", "-q", "--cached", "config/.env")
        (self.root / ".clasp.json").write_text('{"scriptId": "abc", "rootDir": "."}\n', encoding="utf-8")
        run(self.root, "git", "add", ".clasp.json")
        allowed = run(self.root, "git", "commit", "-m", "chore: clasp script id\n\nAgent: test-harness")
        self.assertEqual(allowed.returncode, 0, ".clasp.json (script ID only) may be committed: " + allowed.stdout)
        (self.pkg / "services" / "bad.py").write_text("def f(x):\n    return x\n", encoding="utf-8")
        run(self.root, "git", "add", "src")
        res = run(self.root, "git", "commit", "-m", "bad")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("code-review-guard", res.stdout + res.stderr)

    def test_handoff_claim_rules_and_escaping(self) -> None:
        """Handoff board escapes `|`; claim refuses another agent's in-progress task without --force."""
        run(self.root, ".agents/bin/agent_task.py", "create", "Cache | metrics", "--paths", "src/collab/services", "--agent", "claude-code")
        res = run(self.root, ".agents/bin/agent_task.py", "handoff", "TASK-001", "--to", "cursor",
                  "--done-items", "service done", "--todo-items", "add TTL | metric", "--blockers", "none")
        self.assertEqual(res.returncode, 0, res.stderr)
        board = (self.root / ".agents" / "handoff" / "LATEST.md").read_text(encoding="utf-8")
        self.assertIn("Cache \\| metrics", board)
        self.assertIn("add TTL \\| metric", board)
        self.assertEqual(run(self.root, ".agents/bin/agent_task.py", "claim", "TASK-001", "--agent", "cursor").returncode, 0)
        self.assertEqual(run(self.root, ".agents/bin/agent_task.py", "claim", "TASK-001", "--agent", "gemini-cli").returncode, 1)
        self.assertEqual(run(self.root, ".agents/bin/agent_task.py", "claim", "TASK-001", "--agent", "gemini-cli", "--force").returncode, 0)
        self.assertEqual(run(self.root, ".agents/bin/agent_task.py", "done", "TASK-001", "--summary", "ok").returncode, 0)
        task = json.loads(next((self.root / ".agents" / "tasks").glob("TASK-001-*.json")).read_text(encoding="utf-8"))
        self.assertEqual([h["action"] for h in task["history"]], ["created_and_claimed", "handed_off", "claimed", "claimed", "done"])

    def test_closeout_lists_docs_and_pushes(self) -> None:
        """Closeout lists documents this session did not touch, commits, and pushes to the upstream by default."""
        remote = Path(self.tmp.name) / "remote.git"
        run(self.root, "git", "init", "-q", "--bare", str(remote))
        run(self.root, "git", "remote", "add", "origin", str(remote))
        self.assertEqual(run(self.root, "git", "push", "-q", "-u", "origin", "main", env={"ALLOW_PUSH": "1"}).returncode, 0)
        self.write_documented_module("src/collab/services/cache.py")
        changelog = self.root / "CHANGELOG.md"
        changelog.write_text(changelog.read_text(encoding="utf-8").replace("## [Unreleased]\n", "## [Unreleased]\n- Cache.\n"), encoding="utf-8")
        res = run(self.root, "scripts/agentctl.py", "closeout", "--goal", "Add cache", "--next", "TTL", env={"CLAUDECODE": "1"})
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("✅ CHANGELOG.md", res.stdout, "updated documents are listed")
        self.assertIn("📄 README.md", res.stdout, "untouched documents are listed for review")
        self.assertNotIn("CLAUDE.md", res.stdout.split("[3/7]", 1)[1].split("[4/7]", 1)[0], "generated files are not listed")
        self.assertIn("🚀 已推送", res.stdout)
        self.assertEqual(run(self.root, "git", "rev-parse", "HEAD").stdout, run(self.root, "git", "rev-parse", "origin/main").stdout)

        (self.pkg / "services" / "cache.py").write_text((self.pkg / "services" / "cache.py").read_text(encoding="utf-8") + "\n", encoding="utf-8")
        res = run(self.root, "scripts/agentctl.py", "closeout", "--goal", "Tweak", "--no-push", env={"CLAUDECODE": "1"})
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertNotEqual(run(self.root, "git", "rev-parse", "HEAD").stdout, run(self.root, "git", "rev-parse", "origin/main").stdout, "--no-push keeps it local")

    def test_closeout_without_upstream_says_so(self) -> None:
        """Without an upstream branch the commit stays local and closeout explains why (exit code 1)."""
        self.write_documented_module("src/collab/services/cache.py")
        res = run(self.root, "scripts/agentctl.py", "closeout", "--goal", "Add cache", env={"CLAUDECODE": "1"})
        self.assertEqual(res.returncode, 1)
        self.assertIn("沒有遠端分支", res.stdout)
        self.assertEqual(run(self.root, "git", "status", "--porcelain", "src").stdout.strip(), "", "the work is still committed")

    def test_closeout_writes_local_transcript_and_summary(self) -> None:
        """Bug 3 + 4: closeout attributes the detected agent and writes a local, redacted transcript + summary."""
        self.write_documented_module("src/collab/services/cache.py")
        export = Path(self.tmp.name) / "export.jsonl"
        lines = [
            {"type": "user", "timestamp": "2026-10-20T01:00:00Z", "message": {"content": "my key is ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4 mail me@example.com"}},
            {"type": "assistant", "timestamp": "2026-10-20T01:00:05Z", "message": {"content": [{"type": "text", "text": "Added the cache."}]}},
            {"type": "assistant", "isSidechain": True, "message": {"content": "sub-agent noise"}},
        ]
        export.write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")
        res = run(self.root, "scripts/agentctl.py", "closeout", "--goal", "Add cache", "--issues", "None", "--next", "TTL metric",
                  "--transcript", str(export), "--no-push", env={"CLAUDECODE": "1"})
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        body = git_log_body(self.root)
        self.assertIn("Agent: claude-code", body)
        self.assertNotIn("active-agent", body)
        folder = self.root / ".agents" / "conversations"
        transcripts, summaries = list(folder.glob("*-claude-code-transcript.md")), list(folder.glob("*-claude-code-summary.md"))
        self.assertEqual((len(transcripts), len(summaries)), (1, 1), "one transcript + one summary per conversation")
        transcript = transcripts[0].read_text(encoding="utf-8")
        self.assertIn("Added the cache.", transcript)
        self.assertNotIn("ghp_a1B2", transcript)
        self.assertNotIn("me@example.com", transcript)
        self.assertNotIn("sub-agent noise", transcript)
        summary = summaries[0].read_text(encoding="utf-8")
        self.assertIn("Add cache", summary)
        self.assertIn("TODO(claude-code)", summary)
        self.assertIn(transcripts[0].name, summary)
        self.assertEqual(run(self.root, "git", "ls-files", ".agents/conversations").stdout.strip(), "", "never committed")
        self.assertEqual(run(self.root, "git", "status", "--porcelain", ".agents/conversations").stdout.strip(), "", "git-ignored")
        status = run(self.root, "scripts/agentctl.py", "status").stdout
        self.assertIn("上一次的交接紀錄", status)
        self.assertIn("**下一步**: TTL metric", status, "the last closeout's next step is shown (shared through git)")
        self.assertIn("最新摘要的「下一步」", status, "the local summary's next steps are shown too")
        board = (self.root / ".agents" / "handoff" / "LATEST.md").read_text(encoding="utf-8")
        self.assertIn("**目標**: Add cache", board)
        self.assertIn("**下一步**: TTL metric", board)
        self.assertEqual(run(self.root, ".agents/bin/audit_trail.py", "--verify").returncode, 0)
        preview = run(self.root, "scripts/agentctl.py", "conversations", "prune", "--before", "2999-01-01").stdout
        self.assertIn("2 個檔案", preview, "prune only previews without --yes (ISSUE-078)")
        self.assertEqual(len(list(folder.glob("*.md"))), 2)
        self.assertIn("2 個", run(self.root, "scripts/agentctl.py", "conversations", "prune", "--before", "2999-01-01", "--yes").stdout)
        self.assertEqual(list(folder.glob("*.md")), [])

    def test_skill_generators_produce_compliant_code(self) -> None:
        """Adapter and TDD scaffolds create documented code inside the package that runs."""
        res = run(self.root, ".agents/skills/api-adapter-scaffold/scripts/scaffold_adapter.py", "--name", "brave_search")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((self.pkg / "adapters" / "search" / "brave_search_adapter.py").exists())
        self.assertEqual(run(self.root, "-m", "unittest", "discover", "-s", "tests").returncode, 0)
        self.assertEqual(run(self.root, ".agents/skills/code-review-guard/scripts/review_guard.py").returncode, 0)
        run(self.root, ".agents/skills/tdd-bugfix/scripts/tdd_runner.py", "--new-test", "price_parser")
        self.assertNotEqual(run(self.root, ".agents/skills/tdd-bugfix/scripts/tdd_runner.py", "--verify").returncode, 0, "RED phase fails")

    def test_update_framework_keeps_project_edits(self) -> None:
        """Files edited in the project are not overwritten: the edit is merged into the new version (ADR-012)."""
        edited = self.root / ".agents" / "bin" / "finish.py"
        edited.write_text(edited.read_text(encoding="utf-8") + "\n# project-specific tweak\n", encoding="utf-8")
        stale = self.root / ".agents" / "bin" / "doctor.py"
        stale.write_text("# stale copy\n", encoding="utf-8")
        lock_path = self.root / ".agents" / "framework.lock"
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["files"][".agents/bin/doctor.py"] = __import__("hashlib").sha256(stale.read_bytes()).hexdigest()
        lock_path.write_text(json.dumps(lock), encoding="utf-8")
        res = run(self.root, "scripts/agentctl.py", "update", "--from", str(TEMPLATE_ROOT))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("project-specific tweak", edited.read_text(encoding="utf-8"))
        # the project's edit does not touch the template's lines, so it merges; *.template only on a clash
        self.assertEqual(edited.read_text(encoding="utf-8"),
                         (TEMPLATE_ROOT / ".agents" / "bin" / "finish.py").read_text(encoding="utf-8") + "\n# project-specific tweak\n")
        self.assertFalse((self.root / ".agents" / "bin" / "finish.py.template").exists())
        self.assertNotEqual(stale.read_text(encoding="utf-8"), "# stale copy\n", "unmodified files are updated")

    def test_update_removes_untouched_v30_scripts(self) -> None:
        """A v3.0 project (framework scripts in `scripts/`): untouched leftovers are listed and removed (ADR-013; git history keeps them)."""
        old = self.root / "scripts" / "doctor.py"
        old.write_text("# v3.0 framework copy\n", encoding="utf-8")
        lock_path = self.root / ".agents" / "framework.lock"
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["files"]["scripts/doctor.py"] = __import__("hashlib").sha256(old.read_bytes()).hexdigest()
        lock_path.write_text(json.dumps(lock), encoding="utf-8")
        res = run(self.root, "scripts/agentctl.py", "update", "--from", str(TEMPLATE_ROOT))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("母版已移除", res.stdout)
        self.assertIn("scripts/doctor.py", res.stdout)
        self.assertFalse(old.exists(), "untouched framework files the template removed are deleted")
        self.assertIn("已移除 scripts/doctor.py", res.stdout)


class RulesAndSafetyTest(unittest.TestCase):
    """English commits, push guard, pause, data guard, file size, add-ons, DX files, finish."""

    def setUp(self) -> None:
        """Scaffold one python project with every offline-testable add-on."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "safe"
        scaffold_project(self.root, "safe", stack="python", addons=["ollama", "evals", "api", "db"], license_kind="MIT")
        toml = self.root / ".agents" / "project.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace('test = "uv run python -m unittest discover -s tests -t . -b"', 'test = ""'), encoding="utf-8")
        run(self.root, "git", "commit", "-qam", "chore(test): offline\n\nAgent: test-harness")

    def tearDown(self) -> None:
        """Remove the temporary project."""
        self.tmp.cleanup()

    def test_scaffold_files(self) -> None:
        """Ollama/evals/DX files exist, PROJECT_RULES and TEMPLATE_FEEDBACK are created, guard passes."""
        pkg = self.root / "src" / "safe"
        for rel in ("adapters/llm/ollama_client.py", "adapters/llm/hardware.py", "adapters/storage/quarantine.py",
                    "services/prompts.py", "services/llm_review.py"):
            self.assertTrue((pkg / rel).exists(), rel)
        for rel in ("evals/run_evals.py", "evals/checks.py", "evals/cases/sample/output.md", "docs/PROMPT_TEMPLATES.md",
                    ".editorconfig", ".vscode/settings.json", ".vscode/launch.json", "LICENSE", ".agents/hooks/pre-push",
                    "docs/standards/PROJECT_RULES.md", "docs/TEMPLATE_FEEDBACK.md", ".agents/bin/finish.py"):
            self.assertTrue((self.root / rel).exists(), rel)
        self.assertIn("MIT License", (self.root / "LICENSE").read_text(encoding="utf-8"))
        launch = json.loads((self.root / ".vscode" / "launch.json").read_text(encoding="utf-8"))
        self.assertEqual(len(launch["configurations"]), 2, "CLI + API server")
        self.assertEqual(run(self.root, "git", "status", "--porcelain").stdout.strip(), "", ".vscode shared files are tracked")
        self.assertEqual(run(self.root, ".agents/skills/code-review-guard/scripts/review_guard.py").returncode, 0)
        self.assertEqual(run(self.root, "evals/run_evals.py").returncode, 0)
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        for needle in ("status --brief", "RULE-CORE-002", "RULE-CORE-003", "RULE-CORE-004", "TEMPLATE_FEEDBACK.md", "PROJECT_RULES.md"):
            self.assertIn(needle, agents)

    def test_english_commit_and_cjk_warning(self) -> None:
        """Auto-generated subjects are English; a Chinese -m subject triggers a warning."""
        (self.root / "src" / "safe" / "services" / "extra.py").write_text('"""Extra."""\n', encoding="utf-8")
        run(self.root, ".agents/bin/auto_commit.py", "--agent", "claude-code")
        subject = run(self.root, "git", "log", "-1", "--pretty=%s").stdout
        self.assertRegex(subject, r"^feat\(services\): add services module")
        self.assertIsNone(__import__("re").search(r"[\u4e00-\u9fff]", subject))
        (self.root / "src" / "safe" / "services" / "extra.py").write_text('"""Extra two."""\n', encoding="utf-8")
        res = run(self.root, ".agents/bin/auto_commit.py", "--agent", "claude-code", "-m", "fix: 修正錯誤")
        self.assertIn("請使用英文", res.stderr)

    def test_pre_push_blocks_without_permission(self) -> None:
        """A plain push is blocked by the versioned hook; ALLOW_PUSH=1 lets it through."""
        remote = Path(self.tmp.name) / "remote.git"
        run(self.root, "git", "init", "-q", "--bare", str(remote))
        run(self.root, "git", "remote", "add", "origin", str(remote))
        blocked = run(self.root, "git", "push", "-q", "origin", "main")
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("PRE-PUSH BLOCKED", blocked.stdout + blocked.stderr)
        self.assertEqual(run(self.root, "git", "push", "-q", "origin", "main", env={"ALLOW_PUSH": "1"}).returncode, 0)

    def test_pause_with_unfinished_code_keeps_work(self) -> None:
        """Pausing with code that fails the checks does not commit, but keeps the work and the board note."""
        head = run(self.root, "git", "rev-parse", "HEAD").stdout
        (self.root / "src" / "safe" / "services" / "draft.py").write_text("def todo(x):\n    return x\n", encoding="utf-8")
        res = run(self.root, "scripts/agentctl.py", "pause", "meeting", "--agent", "cursor")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("沒有 commit", res.stdout)
        self.assertEqual(run(self.root, "git", "rev-parse", "HEAD").stdout, head)
        self.assertTrue((self.root / "src" / "safe" / "services" / "draft.py").exists())
        self.assertIn("meeting", (self.root / ".agents" / "handoff" / "LATEST.md").read_text(encoding="utf-8"))

    def test_pause_records_and_commits(self) -> None:
        """`agentctl pause` notes the pause on the board and makes a wip(handoff) commit."""
        res = run(self.root, "scripts/agentctl.py", "pause", "class", "break", "--agent", "cursor")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("wip(handoff): class break", run(self.root, "git", "log", "-1", "--pretty=%s").stdout)
        self.assertIn("Pause (暫停離席)", (self.root / ".agents" / "handoff" / "LATEST.md").read_text(encoding="utf-8"))

    def test_data_files_blocked_unless_disabled(self) -> None:
        """PDFs and >10 MB files are blocked; samples in tests/fixtures pass; block_data_files=false allows docs."""
        (self.root / "book.pdf").write_bytes(b"%PDF-1.4")
        run(self.root, "git", "add", "book.pdf")
        self.assertNotEqual(run(self.root, "git", "commit", "-m", "chore: add pdf").returncode, 0)
        run(self.root, "git", "rm", "-q", "--cached", "book.pdf")
        (self.root / "tests" / "fixtures").mkdir(exist_ok=True)
        (self.root / "tests" / "fixtures" / "tiny.pdf").write_bytes(b"%PDF-1.4")
        run(self.root, "git", "add", "tests/fixtures/tiny.pdf")
        self.assertEqual(run(self.root, "git", "commit", "-qm", "test: add tiny fixture").returncode, 0)
        toml = self.root / ".agents" / "project.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace("block_data_files = true", "block_data_files = false"), encoding="utf-8")
        run(self.root, "git", "add", "book.pdf", ".agents/project.toml")
        self.assertEqual(run(self.root, "git", "commit", "-qm", "docs: course material").returncode, 0)

    def test_file_length_limits(self) -> None:
        """Files over the hard limit are CRITICAL; over the soft limit only warn."""
        quality = {"max_file_lines": 5, "hard_max_file_lines": 10}
        self.assertEqual(review_guard.file_size_issues("x\n" * 7, "a.py", quality)[0]["severity"], "IMPORTANT")
        self.assertEqual(review_guard.file_size_issues("x\n" * 12, "a.py", quality)[0]["severity"], "CRITICAL")
        self.assertEqual(review_guard.file_size_issues("x\n" * 3, "a.py", quality), [])

    def test_doctor_data_dir_checks(self) -> None:
        """DATA_DIR inside the project warns; --fix creates the sub-folders; the project's .env beats an inherited DATA_DIR."""
        outside = Path(self.tmp.name) / "data-home"
        (self.root / ".env").write_text(f"DATA_DIR={outside}\n", encoding="utf-8")
        shell = Path(self.tmp.name) / "open-webui-data"
        res = run(self.root, ".agents/bin/doctor.py", "--fix", env={"DATA_DIR": str(shell)})
        self.assertTrue((outside / "needs_review").is_dir())
        self.assertFalse(shell.exists(), "an inherited DATA_DIR (e.g. Open WebUI's) never redirects the project")
        self.assertIn("已忽略終端機的 DATA_DIR", res.stdout)
        self.assertIn("與程式分開", res.stdout)
        (self.root / ".env").write_text("DATA_DIR=data\n", encoding="utf-8")
        inside = run(self.root, ".agents/bin/doctor.py")
        self.assertIn("DATA_DIR 在專案資料夾內", inside.stdout)
        code = "from safe.config.settings import load_config; print(load_config().data_dir)"
        got = run(self.root, sys.executable, "-c", code, env={"PYTHONPATH": str(self.root / "src"), "DATA_DIR": str(shell)})
        self.assertEqual(Path(got.stdout.strip()), (self.root / "data").resolve(), got.stderr)

    def test_project_rules_survive_update_and_finish_reports(self) -> None:
        """PROJECT_RULES.md is project-owned (not overwritten); finish reports open items."""
        rules = self.root / "docs" / "standards" / "PROJECT_RULES.md"
        rules.write_text("# mine\n", encoding="utf-8")
        self.assertEqual(run(self.root, "scripts/agentctl.py", "update", "--from", str(TEMPLATE_ROOT)).returncode, 0)
        self.assertEqual(rules.read_text(encoding="utf-8"), "# mine\n")
        report = run(self.root, "scripts/agentctl.py", "finish")
        self.assertEqual(report.returncode, 1, "template README is still untouched")
        self.assertIn("README / ARCHITECTURE", report.stdout)


class GuardTest(unittest.TestCase):
    """Comment-rule detection in code-review-guard."""

    def test_sphinx_param_style_is_accepted(self) -> None:
        """`:param name:` (Open WebUI tools) documents a parameter just like `Args:`; a missing one is still reported."""
        tree = ast.parse('"""Tool."""\n\n\ndef f(a, b):\n    """Do it.\n\n    :param a: First.\n    :return: Nothing.\n    """\n')
        issues = review_guard.python_docstring_issues(tree, "tool.py")
        self.assertEqual(len(issues), 1)
        self.assertIn("b", issues[0]["msg"])
        self.assertNotIn("a,", issues[0]["msg"])

    def test_forbidden_imports(self) -> None:
        """`[project_rules] forbidden_imports` blocks `import flask` / `from flask import ...`."""
        config = {"project_rules": {"forbidden_imports": ["flask:use FastAPI"]}}
        tree = ast.parse("from flask import Flask\nimport json\nimport flask.json\n")
        issues = review_guard.forbidden_import_issues(tree, "src/x.py", config)
        self.assertEqual(len(issues), 2)
        self.assertIn("use FastAPI", issues[0]["msg"])
        self.assertEqual(review_guard.forbidden_import_issues(tree, "src/x.py", {"project_rules": {}}), [])

    def test_html_css_headers(self) -> None:
        """HTML needs a comment after DOCTYPE; CSS needs a header comment."""
        config = {"quality": {"require_docstrings": True}}
        self.assertEqual(len(review_guard.markup_header_issues("<!DOCTYPE html>\n<html></html>\n", "web/a.html", config)), 1)
        self.assertEqual(review_guard.markup_header_issues("<!DOCTYPE html>\n<!-- Page. -->\n<html></html>\n", "web/a.html", config), [])
        self.assertEqual(len(review_guard.markup_header_issues("body { margin: 0; }\n", "web/a.css", config)), 1)
        self.assertEqual(review_guard.markup_header_issues("/* Styles. */\nbody { margin: 0; }\n", "web/a.css", config), [])

    def test_docs_are_zsh_paste_safe(self) -> None:
        """No `#` comments inside bash blocks (zsh does not treat `#` as a comment when pasting)."""
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "docs_check"
            scaffold_project(target, "docs_check", stack="python", addons=["web", "gas"], init_git_repo=False)
            files = [p for root in (TEMPLATE_ROOT, target) for p in root.rglob("*.md") if not {".skills-cache", ".venv", "node_modules", "conversations", "graphify-out"} & set(p.parts)]
            offenders = []
            for path in files:
                for block in __import__("re").findall(r"```(?:bash|sh|zsh)\n(.*?)```", path.read_text(encoding="utf-8"), flags=16):
                    offenders += [f"{path.name}: {ln}" for ln in block.splitlines()
                                  if (ln.strip().startswith("#") and not ln.strip().startswith("#!")) or " # " in ln]
            self.assertEqual(offenders, [])

    def test_python_rules(self) -> None:
        """Missing module docstring, function docstring and parameter docs are reported."""
        src = 'def f(a, b):\n    """Add.\n\n    Args:\n        a: First.\n    """\n    return a + b\n\n\ndef g():\n    return 1\n'
        msgs = [i["msg"] for i in review_guard.python_docstring_issues(ast.parse(src), "x.py")]
        self.assertEqual(len(msgs), 3)
        self.assertTrue(any("b" in m and "Args" in m for m in msgs))

    def test_js_rules(self) -> None:
        """JS files need a header comment and one @param per parameter."""
        config = {"architecture": {"env_access_layers": ["config"]}, "quality": {"require_docstrings": True}}
        bad = "export function add(a, b) {\n  return a + b;\n}\n"
        good = "/** @file Math helpers. */\n\n/**\n * Add.\n * @param {number} a First.\n * @param {number} b Second.\n * @returns {number} Sum.\n */\nexport const add = (a, b) => {\n  return a + b;\n};\n"
        self.assertEqual(len(review_guard.audit_brace_file(bad, "src/m.js", None, config)), 2)
        self.assertEqual(review_guard.audit_brace_file(good, "src/m.js", None, config), [])

    def test_framework_itself_is_documented(self) -> None:
        """Every framework Python file follows the comment rules it enforces."""
        problems = []
        for path in sorted(TEMPLATE_ROOT.rglob("*.py")):
            rel = path.relative_to(TEMPLATE_ROOT)
            if rel.parts[0] in (".skills-cache", "tests", ".venv") or "__pycache__" in rel.parts:
                continue
            problems += review_guard.python_docstring_issues(ast.parse(path.read_text(encoding="utf-8")), rel.as_posix())
        self.assertEqual(problems, [])


class LoggerRuleTest(unittest.TestCase):
    """`[quality] require_logger`: every program file in a layer that defines functions creates a module logger (ADR-003)."""

    STACKS = [("python", []), ("python", ["api", "db", "ollama", "evals", "web", "gas"]), ("node", []), ("gas", []),
              ("go", []), ("rust", []), ("generic", []), ("mobile", []), ("node", ["web", "mobile"]), ("both", []), ("all", [])]

    def setUp(self) -> None:
        """Create a temporary folder for each test."""
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self) -> None:
        """Remove the temporary folder."""
        self.tmp.cleanup()

    def offline_commands(self, root: Path) -> None:
        """Blank `[commands]` whose toolchain is not installed here (Go, Rust), like a machine without them.

        Args:
            root: Project root.
        """
        toml = root / ".agents" / "project.toml"
        text = toml.read_text(encoding="utf-8")
        for tool in ("go", "cargo"):
            if shutil.which(tool) is None:
                text = re.sub(rf'^(lint|test) = "{tool} [^"]*"', r'\1 = ""', text, flags=re.M)
        toml.write_text(text, encoding="utf-8")

    def test_every_stack_passes_check_with_the_rule_on(self) -> None:
        """New projects turn the rule on, and every stack's starter code passes `agentctl check` with it."""
        for stack, addons in self.STACKS:
            with self.subTest(stack=stack, addons=addons):
                root = self.base / f"p_{stack}_{len(addons)}"
                scaffold_project(root, root.name, stack=stack, addons=addons)
                self.assertIn("require_logger = true", (root / ".agents" / "project.toml").read_text(encoding="utf-8"))
                self.offline_commands(root)
                if not HAS_NODE and ("gas" in addons or stack in ("gas", "all")):
                    continue
                res = run(root, "scripts/agentctl.py", "check")
                self.assertEqual(res.returncode, 0, res.stdout[-3000:] + res.stderr[-2000:])
                self.assertNotIn("[Logging]", res.stdout)

    def test_python_service_without_logger_is_critical(self) -> None:
        """A services module with a function but no module logger blocks with a CRITICAL `[Logging]` finding."""
        root = self.base / "nolog"
        scaffold_project(root, "nolog", stack="python", init_git_repo=False)
        (root / "src" / "nolog" / "services" / "pricing.py").write_text(
            '"""Pricing rules."""\n\n\ndef with_tax(amount: float) -> float:\n    """Add 5% tax.\n\n    Args:\n        amount: Net amount.\n\n'
            '    Returns:\n        Gross amount.\n    """\n    return amount * 1.05\n', encoding="utf-8")
        guard = run(root, ".agents/skills/code-review-guard/scripts/review_guard.py", "--json")
        self.assertEqual(guard.returncode, 1)
        found = [i for i in json.loads(guard.stdout)["issues"] if i["file"].endswith("services/pricing.py")]
        self.assertEqual([i["severity"] for i in found], ["CRITICAL"], found)
        self.assertIn("[Logging]", found[0]["msg"])
        self.assertIn("logging.getLogger(__name__)", found[0]["msg"])
        toml = root / ".agents" / "project.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace("logger_exempt_layers = []", 'logger_exempt_layers = ["services"]'), encoding="utf-8")
        self.assertEqual(run(root, ".agents/skills/code-review-guard/scripts/review_guard.py").returncode, 0, "exempt layers are skipped")

    def test_template_enforces_the_rule_on_itself(self) -> None:
        """The template's own project.toml turns the rule on, and its own code passes it."""
        self.assertIn("require_logger = true", (TEMPLATE_ROOT / ".agents" / "project.toml").read_text(encoding="utf-8"))
        res = run(TEMPLATE_ROOT, ".agents/skills/code-review-guard/scripts/review_guard.py", "--quiet")
        self.assertEqual(res.returncode, 0, res.stdout)

    def test_messages_per_language_and_opt_in(self) -> None:
        """Each language gets its own fix in the message; data-only and test files pass; the rule is off when unset."""
        config = {"architecture": {"env_access_layers": ["config"]}, "quality": {"require_docstrings": False, "require_logger": True}}
        cases = {
            "src/services/a.js": ("export function f() {\n  return 1;\n}\n", "createLogger"),
            "internal/services/a.go": ("package services\n\nfunc F() int {\n\treturn 1\n}\n", "slog"),
            "src/services.rs": ("pub fn f() -> i32 {\n    1\n}\n", "use log::"),
        }
        for rel, (src, hint) in cases.items():
            issues = review_guard.audit_brace_file(src, rel, "services", config)
            self.assertEqual([i["severity"] for i in issues], ["CRITICAL"], rel)
            self.assertIn(hint, issues[0]["msg"], rel)
        ok_js = 'import { createLogger } from "../config/logger.js";\n\nconst logger = createLogger("s");\n\nexport function f() {\n  return 1;\n}\n'
        self.assertEqual(review_guard.audit_brace_file(ok_js, "src/services/a.js", "services", config), [])
        self.assertEqual(review_guard.audit_brace_file("export const A = 1;\n", "src/services/a.js", "services", config), [], "no functions")
        self.assertEqual(review_guard.audit_python_file("def test_x():\n    pass\n", "src/pkg/services/test_x.py", "services", config), [])
        self.assertEqual(review_guard.audit_brace_file(cases["src/services/a.js"][0], "src/services/a.js", "services",
                                                       {**config, "quality": {"require_docstrings": False}}), [], "off unless enabled")


if __name__ == "__main__":
    unittest.main()
