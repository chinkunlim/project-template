#!/usr/bin/env python3
"""SPEC-011: collaboration safety, automatic records and handover, framework quality gates, faster tests."""

from __future__ import annotations

import ast
import json
import logging
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "skills" / "code-review-guard" / "scripts"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "skills" / "session-closeout" / "scripts"))

import guard_design  # noqa: E402
import guard_project  # noqa: E402
import guard_rules  # noqa: E402
import guard_security  # noqa: E402
import guard_structure  # noqa: E402
import guard_web  # noqa: E402

from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)
TEST_ENV = {"TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1"}
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.com"}
for _var in ("AI_AGENT_NAME", "CLAUDECODE", "GEMINI_CLI", "AGENT_MODE", "AGENTCTL_PROJECT_ROOT", "AGENTCTL_FRAMEWORK_DIR"):
    os.environ.pop(_var, None)
TOKEN = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"
MODULE = ('"""Helpers."""\n\nimport logging\n\nlogger = logging.getLogger(__name__)\n\n\n'
          'def ttl(seconds: int) -> int:\n    """Clamp a TTL.\n\n    Args:\n        seconds: Requested TTL.\n\n'
          '    Returns:\n        TTL between 1 and 3600.\n    """\n    return max(1, min(seconds, 3600))\n')


def run(cwd: Path, *args: str, env: dict[str, str] | None = None, stdin: str | None = None) -> subprocess.CompletedProcess:
    """Run a command in `cwd` (a leading `.py` runs with this interpreter).

    Args:
        cwd: Working directory.
        *args: Command and arguments.
        env: Extra environment variables.
        stdin: Text for standard input.

    Returns:
        The completed process.
    """
    cmd = [sys.executable, *args] if args[0].endswith(".py") else list(args)
    base = {k: v for k, v in os.environ.items() if k != "CI"}
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, input=stdin,
                          env={**base, **TEST_ENV, **GIT_ENV, **(env or {})})


class ProjectCase(unittest.TestCase):
    """A fresh python project per test."""

    def setUp(self) -> None:
        """Scaffold it with an offline test command."""
        self.tmp = Path(tempfile.mkdtemp(prefix="spec011-"))
        self.root = self.tmp / "proj"
        with mock.patch.dict(os.environ, TEST_ENV):
            scaffold_project(self.root, "proj", stack="python")
        toml = self.root / ".agents" / "project.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace(
            'test = "uv run python -m unittest discover -s tests -t . -b"',
            f'test = "{shlex.quote(sys.executable)} -m unittest discover -s tests -v"'), encoding="utf-8")
        run(self.root, "git", "commit", "-qam", "chore(test): offline test command\n\nAgent: test-harness")

    def tearDown(self) -> None:
        """Delete it."""
        shutil.rmtree(self.tmp, ignore_errors=True)

    def agentctl(self, *args: str, env: dict[str, str] | None = None, stdin: str | None = None) -> subprocess.CompletedProcess:
        """Run the project's agentctl.

        Args:
            *args: Sub-command and arguments.
            env: Extra environment variables.
            stdin: Text for standard input.

        Returns:
            The completed process.
        """
        return run(self.root, "scripts/agentctl.py", *args, env=env, stdin=stdin)


class BugTest(unittest.TestCase):
    """R1–R5 in the template itself."""

    def test_closeout_habit_has_date(self) -> None:
        """@spec SPEC-011 S1: closeout's habit step can use `date` (no NameError)."""
        import closeout_runner

        self.assertTrue(hasattr(closeout_runner, "date"))
        res = subprocess.run([sys.executable, "-m", "ruff", "check", "--isolated", "--select", "F821",
                              str(TEMPLATE_ROOT / ".agents" / "skills" / "session-closeout" / "scripts" / "closeout_runner.py")],
                             capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stdout)

    def test_no_duplicate_keys_and_skills_complete(self) -> None:
        """@spec SPEC-011 S2: tree annotations have unique keys; the template enables multi-role-plan."""
        tree = ast.parse((TEMPLATE_ROOT / ".agents" / "lib" / "tree_annotations.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Dict):
                keys = [k.value for k in node.keys if isinstance(k, ast.Constant)]
                self.assertEqual(len(keys), len(set(keys)))
        toml = (TEMPLATE_ROOT / ".agents" / "project.toml").read_text(encoding="utf-8")
        self.assertRegex(toml, r'enabled = \[[^\]]*"multi-role-plan"')

    def test_framework_code_is_linted(self) -> None:
        """@spec SPEC-011 S3: the template's lint covers .agents and passes."""
        toml = (TEMPLATE_ROOT / ".agents" / "project.toml").read_text(encoding="utf-8")
        lint = re.search(r'^lint = "(.*)"', toml, re.M).group(1)
        self.assertIn(".agents/bin .agents/lib .agents/skills", lint)
        framework_part = lint.split("&&", 1)[1].strip().removeprefix("uv run ").split()
        res = subprocess.run([sys.executable, "-m", *framework_part], cwd=TEMPLATE_ROOT, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)


class CollaborationTest(ProjectCase):
    """R6–R9."""

    def test_commit_refuses_other_agents_files(self) -> None:
        """@spec SPEC-011 S4: commit stops on another agent's in-progress files; --paths commits only mine."""
        made = self.agentctl("task", "create", "Cursor work", "--agent", "cursor", "--paths", "src/proj/adapters")
        self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
        run(self.root, "git", "add", "-A")
        run(self.root, "git", "commit", "-qm", "chore: card\n\nAgent: test-harness", "--no-verify")
        (self.root / "src" / "proj" / "adapters" / "theirs.py").write_text(MODULE, encoding="utf-8")
        (self.root / "src" / "proj" / "services" / "mine.py").write_text(MODULE, encoding="utf-8")
        blocked = self.agentctl("commit", "--agent", "claude-code", "-m", "feat(services): add mine")
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("src/proj/adapters/theirs.py", blocked.stderr)
        scoped = self.agentctl("commit", "--agent", "claude-code", "--paths", "src/proj/services/mine.py", "-m", "feat(services): add mine")
        self.assertEqual(scoped.returncode, 0, scoped.stdout + scoped.stderr)
        self.assertIn("theirs.py", run(self.root, "git", "status", "--porcelain").stdout)

    def test_parallel_task_creation(self) -> None:
        """@spec SPEC-011 S5: eight processes creating task cards at once get eight different ids."""
        procs = [subprocess.Popen([sys.executable, "scripts/agentctl.py", "task", "create", f"Job {i}", "--agent", f"agent{i}"],
                                  cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                  env={**os.environ, **TEST_ENV, **GIT_ENV}) for i in range(8)]
        outputs = [p.communicate()[0] for p in procs]
        ids = [re.search(r"TASK-\d{3}", out).group(0) for out in outputs]
        self.assertEqual(len(set(ids)), 8, ids)
        handoff = self.root / ".agents" / "handoff"  # the board keeps 3 entries; older ones move to ARCHIVE.md
        timeline = (handoff / "LATEST.md").read_text(encoding="utf-8") + (handoff / "ARCHIVE.md").read_text(encoding="utf-8")
        self.assertEqual(sorted(set(re.findall(r"建立任務 `(TASK-\d{3})`", timeline))), sorted(ids), "no entry is lost")
        for card in (self.root / ".agents" / "tasks").glob("TASK-*.json"):
            json.loads(card.read_text(encoding="utf-8"))
        self.assertFalse(list((self.root / ".agents" / "tasks").glob(".*.tmp")))

    def test_duplicate_numbers_are_found_and_renumbered(self) -> None:
        """@spec SPEC-011 S6: two ISSUE-001 files are listed; renumbering the newer one fixes file, heading and index."""
        self.agentctl("issue", "new", "first-bug", "--title", "First bug")
        folder = self.root / "docs" / "known-issues"
        twin = folder / "001-second-bug.md"
        twin.write_text("# ISSUE-001：Second bug\n\n- **狀態**：🔴 未解決 (Open)\n", encoding="utf-8")
        index = folder / "KNOWN_ISSUES.md"
        index.write_text(index.read_text(encoding="utf-8").rstrip() + "\n| [ISSUE-001](001-second-bug.md) | 🔴 未解決 (Open) | Second bug | - | - |\n",
                         encoding="utf-8")
        (self.root / "docs" / "notes.md").write_text("See ISSUE-001.\n", encoding="utf-8")
        check = self.agentctl("records", "check")
        self.assertEqual(check.returncode, 1)
        self.assertIn("ISSUE-001 有 2 份", check.stdout)
        res = self.agentctl("records", "renumber", "docs/known-issues/001-second-bug.md")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("ISSUE-001 → ISSUE-002", res.stdout)
        moved = folder / "002-second-bug.md"
        self.assertTrue(moved.read_text(encoding="utf-8").startswith("# ISSUE-002"))
        self.assertIn("[ISSUE-002](002-second-bug.md)", index.read_text(encoding="utf-8"))
        self.assertEqual(self.agentctl("records", "check").returncode, 0)


class RecordsTest(ProjectCase):
    """R10–R15."""

    def transcript(self) -> Path:
        """Write a Claude Code style transcript that contains a token.

        Returns:
            Its path.
        """
        path = self.tmp / "session.jsonl"
        lines = [{"type": "user", "message": {"role": "user", "content": f"please use {TOKEN} for the API"}},
                 {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "Done."}]}}]
        path.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")
        return path

    def autosave(self) -> subprocess.CompletedProcess:
        """Run the hook command with a hook payload.

        Returns:
            The completed process.
        """
        payload = json.dumps({"transcript_path": str(self.transcript()), "session_id": "abc12345-zzzz", "hook_event_name": "SessionEnd"})
        return self.agentctl("conversations", "autosave", "--event", "SessionEnd", stdin=payload)

    def test_sync_adds_hooks_once(self) -> None:
        """@spec SPEC-011 S7: sync adds one PreCompact and one SessionEnd hook, and a second sync adds nothing."""
        self.agentctl("sync")
        self.agentctl("sync")
        hooks = json.loads((self.root / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        for event in ("PreCompact", "SessionEnd"):
            commands = [h["command"] for e in hooks[event] for h in e["hooks"]]
            self.assertEqual(len([c for c in commands if "conversations autosave" in c]), 1, commands)

    def test_autosave_writes_masked_records(self) -> None:
        """@spec SPEC-011 S8: the transcript is saved with the token masked, the snapshot groups files, a rerun reuses the file."""
        (self.root / "src" / "proj" / "services" / "draft.py").write_text(MODULE, encoding="utf-8")
        res = self.autosave()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        records = sorted((self.root / ".agents" / "conversations").glob("*abc12345*"))
        self.assertEqual(len(records), 2, records)
        transcript = next(p for p in records if p.name.endswith("-transcript.md")).read_text(encoding="utf-8")
        self.assertNotIn(TOKEN, transcript)
        import records_io

        wip = json.loads((records_io.git_dir(self.root) / "agentctl" / "wip.json").read_text(encoding="utf-8"))
        self.assertIn("src/proj/services/draft.py", wip["files"]["-"])
        self.assertTrue(all(not f.startswith("agents/") for f in wip["files"]["-"]), "the first status line keeps its leading dot")
        self.autosave()
        self.assertEqual(len(sorted((self.root / ".agents" / "conversations").glob("*abc12345*"))), 2)

    def test_autosave_summary_has_goal_and_next_step(self) -> None:
        """R-20: without a closeout the summary still names the goal (task card, ROADMAP), today's commits and the next step."""
        self.agentctl("task", "create", "Cache greetings", "--agent", "claude-code", "--scope", "feature")
        card = next((self.root / ".agents" / "tasks").glob("TASK-001-*.json"))
        data = json.loads(card.read_text(encoding="utf-8"))
        data["todo_items"] = "add the TTL test"
        card.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self.agentctl("task", "note", "TASK-001", "cache hit works")
        roadmap = self.root / "docs" / "ROADMAP.md"
        roadmap.write_text("| 編號 | 類別 | 項目 | 狀態 | 來源 | 備註 |\n|---|---|---|---|---|---|\n| R-01 | 核心 | Faster greetings | 進行中 | x | |\n", encoding="utf-8")
        self.autosave()
        summary = next(p for p in (self.root / "docs" / "history").glob("*.md") if p.name != "INDEX.md").read_text(encoding="utf-8")
        for text in ("## 目標", "TASK-001：Cache greetings", "R-01：Faster greetings", "## 今天的 commit", "## 下一步", "add the TTL test", "cache hit works"):
            self.assertIn(text, summary)

    def test_status_reports_unclosed_session(self) -> None:
        """@spec SPEC-011 S9: status --brief says the last session did not close out and groups the files."""
        (self.root / "src" / "proj" / "services" / "draft.py").write_text(MODULE, encoding="utf-8")
        self.autosave()
        brief = self.agentctl("status", "--brief").stdout
        self.assertIn("上一次對話沒有收尾", brief)
        self.assertIn("claude-code", brief)
        self.assertIn("沒有任務卡", brief)

    def test_history_summary_is_tracked_and_clean(self) -> None:
        """@spec SPEC-011 S10: a summary lands in docs/history with an index row; closing out clears the snapshot.

        ADR-022: the folder is local only (git ignores it), so the summary never makes the tree dirty.
        """
        self.autosave()
        history = self.root / "docs" / "history"
        ignored = subprocess.run(["git", "check-ignore", "-q", str(history / "INDEX.md")], cwd=self.root, check=False)
        self.assertEqual(ignored.returncode, 0, "docs/history/ is in .gitignore (ADR-022)")
        summaries = [p for p in history.glob("*.md") if p.name != "INDEX.md"]
        self.assertEqual(len(summaries), 1)
        self.assertNotIn(TOKEN, summaries[0].read_text(encoding="utf-8"))
        self.assertIn(summaries[0].name, (history / "INDEX.md").read_text(encoding="utf-8"))
        import handover
        import records_io

        handover.clear_wip(self.root)
        self.assertFalse((records_io.git_dir(self.root) / "agentctl" / "wip.json").exists())

    def test_records_are_private(self) -> None:
        """Conversation records are readable by this account only (folder 700, files 600)."""
        self.autosave()
        folder = self.root / ".agents" / "conversations"
        self.assertEqual(oct(folder.stat().st_mode & 0o777), "0o700")
        self.assertTrue(all(p.stat().st_mode & 0o077 == 0 for p in folder.iterdir() if p.is_file()))

    def test_bundle_plain_and_encrypted(self) -> None:
        """@spec SPEC-011 S11: the handover bundle holds README, history, timeline, indexes and transcripts; --encrypt hides them."""
        self.autosave()
        data = self.tmp / "data"
        res = self.agentctl("conversations", "bundle", env={"AGENTCTL_DATA_DIR": str(data)})
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        target = next((data / "handover").iterdir())
        for name in ("README.md", "history", "handoff", "indexes", "transcripts"):
            self.assertTrue((target / name).exists(), name)
        if shutil.which("openssl"):
            enc = self.agentctl("conversations", "bundle", "--encrypt", env={"AGENTCTL_DATA_DIR": str(data)}, stdin="s3cret-pass\n")
            self.assertEqual(enc.returncode, 0, enc.stdout + enc.stderr)
            self.assertTrue((target / "transcripts.tar.gz.enc").is_file())
            self.assertFalse((target / "transcripts").exists())
            self.assertNotIn("s3cret-pass", enc.stdout + enc.stderr)

    def test_finish_reminds_bundle(self) -> None:
        """@spec SPEC-011 S12: finish reminds to make the handover bundle."""
        import finish
        import project_config

        self.assertTrue(any("conversations bundle" in line for line in finish.reminders(project_config.load_config(TEMPLATE_ROOT))))


class EfficiencyTest(unittest.TestCase):
    """R16–R19 and the decisions R20–R21."""

    def test_parallel_runner_reports_failures(self) -> None:
        """@spec SPEC-011 S13: two classes run in parallel; one fails; the run fails and names it."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tests").mkdir()
            (root / "tests" / "__init__.py").write_text("", encoding="utf-8")
            (root / "tests" / "test_good.py").write_text("import unittest\n\n\nclass Good(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(True)\n", encoding="utf-8")
            (root / "tests" / "test_bad.py").write_text("import unittest\n\n\nclass Bad(unittest.TestCase):\n    def test_no(self):\n        self.assertTrue(False)\n", encoding="utf-8")
            res = subprocess.run([sys.executable, str(TEMPLATE_ROOT / ".agents" / "bin" / "parallel_tests.py"), "--jobs", "2"],
                                 cwd=root, capture_output=True, text=True)
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("tests.test_bad.Bad", res.stdout)
        self.assertIn("Ran 2 tests", res.stdout)

    def test_parallel_uses_the_projects_interpreter(self) -> None:
        """`test --parallel` runs through `uv run python` when the project's tests use uv (not the system python3)."""
        import test_cmd

        with mock.patch.object(test_cmd, "load_config", lambda root: {"commands": {"test": "uv run python -m unittest"}}):
            self.assertEqual(test_cmd.project_python(), ["uv", "run", "python"])
        with mock.patch.object(test_cmd, "load_config", lambda root: {"commands": {"test": "pytest"}}):
            self.assertEqual(test_cmd.project_python(), [sys.executable])

    def test_records_lock_uses_msvcrt_on_windows(self) -> None:
        """R-18: without fcntl the records lock takes and releases a byte lock with msvcrt (it used to do nothing)."""
        import records_io

        calls: list[tuple[int, int]] = []
        fake = mock.Mock(LK_LOCK=1, LK_UNLCK=0)
        fake.locking.side_effect = lambda fd, mode, size: calls.append((mode, size))
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(records_io, "fcntl", None), \
                mock.patch.object(records_io, "msvcrt", fake), mock.patch.object(records_io, "git_dir", lambda root, common=False: Path(tmp)):
            with records_io.records_lock(Path(tmp)):
                self.assertEqual(calls, [(1, 1)])
        self.assertEqual(calls, [(1, 1), (0, 1)])

    def test_parallel_jobs_leave_two_cpus(self) -> None:
        """R-19: the default is the CPU count minus two (at least one); `[testing] parallel_jobs` and `--parallel N` override it."""
        import test_cmd

        self.assertEqual(test_cmd.parallel_jobs(0, {}, 10), 8)
        self.assertEqual(test_cmd.parallel_jobs(0, {}, 2), 1)
        self.assertEqual(test_cmd.parallel_jobs(0, {}, None), 1)
        self.assertEqual(test_cmd.parallel_jobs(0, {"testing": {"parallel_jobs": 3}}, 10), 3)
        self.assertEqual(test_cmd.parallel_jobs(5, {"testing": {"parallel_jobs": 3}}, 10), 5)

    def test_transaction_path_and_log_checks(self) -> None:
        """R-16: RULE-WEB-032, RULE-WEB-010 and RULE-CODE-006 are found by code-review-guard instead of by hand."""
        tx = ast.parse(
            "def save(session, item):\n    session.add(item)\n    session.commit()\n\n"
            "def sync(url):\n    with session_scope() as session:\n        data = requests.get(url)\n        session.add(data)\n\n"
            "@contextmanager\ndef session_scope():\n    session = Session()\n    try:\n        yield session\n        session.commit()\n"
            "    except Exception:\n        session.rollback()\n        raise\n\n"
            "def tag(repo):\n    repo.commit()\n\n"
            "def build(request_session):\n    def greet():\n        session = request_session()\n        session.commit()\n    return greet\n\n"
            "class Repo:\n    def commit(self):\n        self.session.commit()\n\n    def rollback(self):\n        self.session.rollback()\n")
        found = [m for _, _, m in guard_web.transaction_issues(tx)]
        self.assertEqual(len(found), 2, found)
        self.assertTrue(any("session.commit()" in m and "session_scope" in m for m in found))
        self.assertTrue(any("requests.get" in m for m in found))
        routes = ast.parse(
            "@router.get('/files/{name}')\ndef download(name: str):\n    return FileResponse(DATA / name)\n\n"
            "@router.get('/safe/{name}')\ndef safe(name: str):\n    return FileResponse(safe_resolve_under(DATA, name))\n\n"
            "def helper(name):\n    return open(name)\n\n"
            "@router.get('/')\ndef page():\n    return FileResponse(WEB_PAGE)\n")
        found = [m for _, _, m in guard_web.path_traversal_issues(routes)]
        self.assertEqual(len(found), 1, found)
        self.assertIn("download", found[0])
        logs = ast.parse(
            "def call(api_key, token_count, user):\n    logger.info('key %s', api_key)\n    logger.info(f'used {token_count}')\n"
            "    logger.debug('auth %s', self.password)\n    logger.info('user %s', user.id)\n")
        found = [m for _, _, m in guard_security.log_secret_issues(logs)]
        self.assertEqual(len(found), 2, found)
        self.assertTrue(any("api_key" in m for m in found) and any("password" in m for m in found))

    def test_timeout_network_and_raises_checks(self) -> None:
        """R-22: RULE-CODE-071, RULE-TEST-001 and RULE-CODE-003 are found by code-review-guard instead of by hand."""
        calls = ast.parse(
            "def fetch(url):\n    return requests.get(url)\n\n"
            "def fetch_ok(url):\n    return httpx.post(url, json={}, timeout=10)\n\n"
            "def legacy(url):\n    return urllib.request.urlopen(url)\n\n"
            "def client(c, url):\n    return c.get(url)\n")
        found = [m for _, _, m in guard_rules.timeout_issues(calls)]
        self.assertEqual(len(found), 2, found)
        self.assertTrue(any("requests.get" in m for m in found) and any("urlopen" in m for m in found))
        test = ast.parse("def test_live():\n    requests.get('https://example.com', timeout=5)\n")
        self.assertEqual(len(guard_rules.network_in_test_issues(test, "tests/test_live.py")), 1)
        self.assertEqual(guard_rules.network_in_test_issues(test, "tests/e2e/browser_live.py"), [])
        self.assertEqual(guard_rules.network_in_test_issues(test, "src/app/adapters/http.py"), [])
        local = ast.parse("BASE = 'http://127.0.0.1:8765'\n\ndef test_api():\n    urllib.request.urlopen(BASE + '/health', timeout=5)\n")
        self.assertEqual(guard_rules.network_in_test_issues(local, "tests/test_api.py"), [], "its own local server is not the network")
        raises = ast.parse(
            'def parse(text):\n    """Parse.\n\n    Args:\n        text: Input.\n    """\n    if not text:\n        raise ValueError("empty")\n\n'
            'def parse_ok(text):\n    """Parse.\n\n    Raises:\n        ValueError: When empty.\n    """\n    raise ValueError("empty")\n\n'
            'def rethrow():\n    """Rethrow."""\n    try:\n        pass\n    except OSError:\n        raise\n\n'
            'def nested():\n    """Outer."""\n    def inner():\n        raise KeyError("x")\n    return inner\n\n'
            'def todo():\n    """Abstract."""\n    raise NotImplementedError\n\n'
            'def main():\n    """Run."""\n    raise SystemExit(1)\n')
        found = [m for _, _, m in guard_rules.raises_doc_issues(raises)]
        self.assertEqual(len(found), 2, found)
        self.assertTrue(any("parse" in m and "ValueError" in m for m in found))
        self.assertTrue(any("inner" in m for m in found))

    def test_design_checks(self) -> None:
        """R-24: RULE-CODE-027, RULE-WEB-024, RULE-CODE-030 and RULE-WEB-030 are found by code-review-guard instead of by hand."""
        classes = ast.parse("class A(Exception):\n    pass\n\nclass B(A):\n    pass\n\nclass C(B):\n    pass\n\n"
                            "class D(ABC):\n    pass\n\nclass E(D):\n    pass\n")
        found = [m for _, _, m in guard_design.inheritance_issues(classes)]
        self.assertEqual(len(found), 1, found)
        self.assertIn("C", found[0])
        mcp = ast.parse("import sys\n\n@server.tool()\ndef tool():\n    print('hi')\n    print('ok', file=sys.stderr)\n    sys.stdout.write('x')\n\n"
                        "def main():\n    if '--measure' in sys.argv:\n        print(42)\n")
        self.assertEqual(len(guard_design.mcp_stdout_issues(mcp, "src/app/entrypoints/mcp_server.py")), 2)
        self.assertEqual(guard_design.mcp_stdout_issues(mcp, "src/app/entrypoints/cli.py"), [])
        locks = ast.parse("def save(url):\n    with self._lock:\n        requests.get(url, timeout=5)\n"
                          "    with file_lock(path):\n        data = read(path)\n    with open(path) as fh:\n        httpx.get(url, timeout=5)\n")
        found = [m for _, _, m in guard_design.lock_network_issues(locks)]
        self.assertEqual(len(found), 1, found)
        self.assertIn("requests.get", found[0])
        orm = ast.parse("from app.adapters.db.models import Course\nfrom app.adapters.db.repository import CourseRepo\n")
        self.assertEqual(len(guard_design.orm_import_issues(orm, "src/app/services/courses.py")), 1)
        self.assertEqual(guard_design.orm_import_issues(orm, "src/app/adapters/db/repository.py"), [])
        self.assertEqual(guard_design.orm_import_issues(orm, "src/app/entrypoints/composition.py"), [])
        self.assertEqual(guard_design.orm_import_issues(orm, "alembic/env.py"), [])

    def test_structure_checks(self) -> None:
        """R-25: RULE-WEB-003, RULE-WEB-009, RULE-CODE-026 and RULE-CODE-021 are found by code-review-guard instead of by hand."""
        web = ast.parse("from fastapi import Request\nimport starlette.responses\nfrom app.domain import Course\n")
        self.assertEqual(len(guard_structure.web_in_services_issues(web, "services")), 2)
        self.assertEqual(guard_structure.web_in_services_issues(web, "entrypoints"), [])
        static = ast.parse("app.mount('/s', StaticFiles(directory=d))\napp.mount('/w', NoCacheStaticFiles(directory=d))\n"
                           "class NoCacheStaticFiles(StaticFiles):\n    pass\n")
        found = [m for _, _, m in guard_structure.static_cache_issues(static)]
        self.assertEqual(len(found), 1, found)
        dto = ast.parse("@dataclass\nclass A:\n    x: int\n\n@dataclass(frozen=True)\nclass B:\n    x: int\n\n"
                        "@dataclasses.dataclass(slots=True)\nclass C:\n    x: int\n")
        found = [m for _, _, m in guard_structure.mutable_dto_issues(dto, "domain")]
        self.assertEqual(len(found), 2, found)
        self.assertEqual(guard_structure.mutable_dto_issues(dto, "services"), [])
        branches = "".join(f"    elif kind == 'k{i}':\n        return {i}\n" for i in range(1, 5))
        chain = ast.parse("def pick(kind):\n    if kind == 'k0':\n        return 0\n" + branches)
        self.assertEqual(guard_structure.elif_chain_issues(chain), [])
        longer = ast.parse("def pick(kind):\n    if kind == 'k0':\n        return 0\n" + branches + "    elif kind in ('k6', 'k7'):\n        return 6\n")
        found = [m for _, _, m in guard_structure.elif_chain_issues(longer)]
        self.assertEqual(len(found), 1, found)
        self.assertIn("kind", found[0])
        mixed = ast.parse("def f(a, b):\n    if a == 1:\n        pass\n" + "".join(f"    elif b == {i}:\n        pass\n" for i in range(6)))
        self.assertEqual(guard_structure.elif_chain_issues(mixed), [], "different variables are not one dispatch")

    def test_project_checks(self) -> None:
        """R-26: RULE-ENV-033, RULE-UI-004 and RULE-ARCH-013 are found by code-review-guard instead of by hand."""
        urls = ast.parse("BASE = 'http://localhost:8000'\nOK = 'http://127.0.0.1:8000'\n"
                         "ORIGINS = ['http://127.0.0.1:*', 'http://localhost:*']\nHOSTS = {f'http://localhost:{port}', 'x'}\n")
        found = [m for _, _, m in guard_structure.localhost_issues(urls, "src/app/config/settings.py")]
        self.assertEqual(len(found), 1, found)
        self.assertEqual(guard_structure.localhost_issues(urls, "tests/test_api.py"), [])
        fstring = ast.parse("URL = f'http://localhost:{port}/api'\n")
        self.assertEqual(len(guard_structure.localhost_issues(fstring, "src/app/config/settings.py")), 1, "one f-string, one finding")
        code_text = ast.parse("APP_PY = \"\"\"\nallowed = ['http://127.0.0.1:*', 'http://localhost:*']\n\"\"\"\n")
        self.assertEqual(guard_structure.localhost_issues(code_text, "src/app/packs/templates.py"), [], "code kept as text is not a URL setting")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "web" / "vendor").mkdir(parents=True)
            (root / "web" / "index.html").write_text(
                '<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="stylesheet" href="vendor/a.css">\n'
                '<script src="https://cdn.example.com/lib.js"></script>\n<a href="https://example.com">doc</a>\n', encoding="utf-8")
            (root / "web" / "vendor" / "x.html").write_text('<script src="https://cdn.example.com/x.js"></script>\n', encoding="utf-8")
            found = [m for _, _, m in guard_project.cdn_asset_issues(root)]
            self.assertEqual(len(found), 2, found)
            self.assertTrue(all("web/index.html" in m for m in found))
            self.assertEqual(len(guard_project.graphify_ignore_issues(root)), 1, "no .graphifyignore at all")
            (root / ".graphifyignore").write_text("node_modules/\n.venv/\n", encoding="utf-8")
            found = [m for _, _, m in guard_project.graphify_ignore_issues(root)]
            self.assertEqual(len(found), 1, found)
            self.assertIn("vendor/", found[0])
            self.assertIn("site-packages/", found[0])
            (root / ".graphifyignore").write_text("web/vendor/\nnode_modules/\n.venv/\nsite-packages/\n", encoding="utf-8")
            self.assertEqual(guard_project.graphify_ignore_issues(root), [])

    def test_web_checks(self) -> None:
        """@spec SPEC-011 S14: module-level FastAPI, write tools without confirm and edited migrations are reported."""
        bad = ast.parse("from fastapi import FastAPI\napp = FastAPI()\n")
        good = ast.parse("from fastapi import FastAPI\n\ndef create_app():\n    app = FastAPI()\n    return app\n")
        self.assertTrue(guard_web.module_app_issues(bad))
        self.assertFalse(guard_web.module_app_issues(good))
        tools = ast.parse("@server.tool()\ndef delete_item(item_id: int) -> str:\n    return ''\n\n"
                          "@server.tool()\ndef create_item(name: str, confirm: bool = False) -> str:\n    return ''\n\n"
                          "@server.tool()\ndef list_items() -> list:\n    return []\n")
        found = guard_web.mcp_confirm_issues(tools, "src/app/entrypoints/mcp_server.py")
        self.assertEqual([m for _, _, m in found if "delete_item" in m] and len(found), 1)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run(root, "git", "init", "-q")
            mig = root / "alembic" / "versions" / "0001_init.py"
            mig.parent.mkdir(parents=True)
            mig.write_text("revision = '0001'\n", encoding="utf-8")
            run(root, "git", "add", "-A")
            run(root, "git", "commit", "-qm", "init", "--no-verify")
            self.assertEqual(guard_web.edited_migration_issues(root), [])
            mig.write_text("revision = '0001'\n# edited\n", encoding="utf-8")
            self.assertTrue(guard_web.edited_migration_issues(root))

    def test_hash_is_not_a_phone_number(self) -> None:
        """ISSUE-029: "09" + 8 digits inside a SHA-256 is not a Taiwan mobile number; a real one still is."""
        import secret_rules

        self.assertEqual(secret_rules.pii_findings('".agents/bin/x.py": "ab3f0912345678cd0e"'), [])
        self.assertTrue(secret_rules.pii_findings("電話 0912-345-678"))  # gitleaks:allow - a fake number that the phone rule must still catch

    def test_decisions_and_roadmap(self) -> None:
        """@spec SPEC-011 S16: ADR-012 exists (Proposed, later Accepted), the ROADMAP has the three items, ISSUE-006 is resolved."""
        decisions = (TEMPLATE_ROOT / "docs" / "adr" / "DECISIONS.md").read_text(encoding="utf-8")
        self.assertRegex(decisions, r"\[ADR-012\][^\n]*\| (Proposed|Accepted) \|")  # accepted on 2026-12-22 (option C)
        roadmap = (TEMPLATE_ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
        for words in ("external 模式", "框架訊息集中管理", "feature 級的最短流程"):
            self.assertIn(words, roadmap)
        issues = (TEMPLATE_ROOT / "docs" / "known-issues" / "KNOWN_ISSUES.md").read_text(encoding="utf-8")
        self.assertRegex(issues, r"\[ISSUE-006\][^\n]*🟢 已根治")


if __name__ == "__main__":
    unittest.main()
