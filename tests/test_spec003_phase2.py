#!/usr/bin/env python3
"""Acceptance tests for SPEC-003 phase 2 (security baseline, R2.1–R2.8).

Each test names the SPEC-003 requirement (R2.x) or scenario (Sx) it covers. Fake secrets are
assembled at run time so this file never contains one (the template's own hooks would block it).
"""

from __future__ import annotations

import ast
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "skills" / "code-review-guard" / "scripts"))

import guard_security  # noqa: E402
import secret_rules  # noqa: E402
import security_check  # noqa: E402

from project_template.packs.ci_files import build_ci_workflow  # noqa: E402
from project_template.packs.python_config_templates import PY_LOGGING  # noqa: E402
from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)

TEST_ENV = {
    "GIT_AUTHOR_NAME": "Template Test", "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Template Test", "GIT_COMMITTER_EMAIL": "test@example.com",
    "TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1",
}
NO_GITLEAKS_PATH = "/usr/bin:/bin"  # git lives here; Homebrew's gitleaks does not
FAKE_KEY = "sk-" + "Q" * 8 + "abcdefghijklmnop" + "1234"
FAKE_TOKEN = "gh" + "p_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4"
AT_GMAIL = "@" + "gmail.com"


def run(cwd: Path, *args: str, env: dict | None = None, stdin: str | None = None) -> subprocess.CompletedProcess:
    """Run a command in `cwd` and capture its output.

    Args:
        cwd: Working directory.
        *args: Command and arguments; a leading `.py` path runs with the current Python.
        env: Extra environment variables.
        stdin: Text sent to standard input.

    Returns:
        The completed process.
    """
    cmd = [sys.executable, *args] if args[0].endswith(".py") else list(args)
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, input=stdin,
                          env={**os.environ, **TEST_ENV, **(env or {})})


def commit_file(repo: Path, rel: str, content: str, message: str) -> None:
    """Write a file and commit it without hooks.

    Args:
        repo: Repository root.
        rel: File path inside the repo.
        content: File content ("" deletes the file).
        message: Commit message.
    """
    path = repo / rel
    if content:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        run(repo, "git", "add", rel)
    else:
        run(repo, "git", "rm", "-q", rel)
    res = run(repo, "git", "commit", "-q", "--no-verify", "-m", message)
    if res.returncode != 0:
        raise AssertionError(res.stderr)


class ProjectCase(unittest.TestCase):
    """Base class: a scaffolded Python project with a bare remote."""

    def setUp(self) -> None:
        """Scaffold a project, add a bare `origin`, and push the first commit."""
        self.tmp = Path(tempfile.mkdtemp(prefix="spec003p2-"))
        self.repo = self.tmp / "proj"
        scaffold_project(self.repo, "secproj", stack="python")
        run(self.tmp, "git", "init", "-q", "--bare", "remote.git")
        run(self.repo, "git", "remote", "add", "origin", str(self.tmp / "remote.git"))
        run(self.repo, "git", "config", "core.hooksPath", ".agents/hooks")
        res = run(self.repo, "git", "push", "-q", "origin", "HEAD:main", env={"ALLOW_PUSH": "1", "PATH": NO_GITLEAKS_PATH})
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        run(self.repo, "git", "branch", "-u", "origin/main")

    def tearDown(self) -> None:
        """Delete the temporary folder."""
        shutil.rmtree(self.tmp, ignore_errors=True)

    def push(self) -> subprocess.CompletedProcess:
        """Push with consent and without gitleaks on PATH (deterministic fallback engine).

        Returns:
            The completed `git push`.
        """
        return run(self.repo, "git", "push", "origin", "HEAD:main", env={"ALLOW_PUSH": "1", "PATH": NO_GITLEAKS_PATH})


class PushScanTest(ProjectCase):
    """R2.1, R2.8: S7, S18, S20 — the pre-push scan of outgoing commits."""

    def test_s7_key_added_then_removed_is_still_blocked(self) -> None:
        """S7: commit 2 adds a key, commit 3 deletes it; the push names commit 2 and hides the key.

        @spec SPEC-003 S7
        """
        commit_file(self.repo, "notes.txt", "hello\n", "docs: notes")
        commit_file(self.repo, "src/leak.py", f'KEY = "{FAKE_KEY}"\n', "feat: add key")
        leak_commit = run(self.repo, "git", "rev-parse", "--short=8", "HEAD").stdout.strip()
        commit_file(self.repo, "src/leak.py", "", "fix: remove key")
        res = self.push()
        out = res.stdout + res.stderr
        self.assertNotEqual(res.returncode, 0, out)
        self.assertIn("PRE-PUSH BLOCKED", out)
        self.assertIn(f"{leak_commit}  src/leak.py:1", out)
        self.assertNotIn(FAKE_KEY, out)

    def test_s18_without_gitleaks_fallback_blocks_and_hints(self) -> None:
        """S18: no gitleaks installed, a `ghp_` token is blocked and `brew bundle` is suggested.

        @spec SPEC-003 S18
        """
        commit_file(self.repo, "config.txt", f"token={FAKE_TOKEN}\n", "chore: config")
        res = self.push()
        out = res.stdout + res.stderr
        self.assertNotEqual(res.returncode, 0, out)
        self.assertIn("brew bundle", out)
        self.assertNotIn(FAKE_TOKEN, out)

    def test_s20_email_blocks_only_in_public_repos(self) -> None:
        """S20 / R2.8: a real-looking email warns in a private repo and blocks once it is public.

        @spec SPEC-003 S20
        """
        commit_file(self.repo, "tests/fixtures/people.json", '{"mail": "jane.doe' + AT_GMAIL + '"}\n', "test: fixture")
        private = self.push()
        self.assertEqual(private.returncode, 0, private.stdout + private.stderr)
        self.assertIn("RULE-SEC-002", private.stdout + private.stderr)
        toml = self.repo / ".agents" / "project.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace('visibility = "private"', 'visibility = "public"'), encoding="utf-8")
        commit_file(self.repo, "tests/fixtures/more.json", '{"mail": "john.roe' + AT_GMAIL + '"}\n', "test: more")
        public = self.push()
        self.assertNotEqual(public.returncode, 0, public.stdout + public.stderr)

    @unittest.skipUnless(shutil.which("gitleaks"), "gitleaks is not installed")
    def test_gitleaks_email_rule_matches_fallback(self) -> None:
        """ISSUE-008: `\\n@mcp.tool` in code is not an email for gitleaks either; real emails still are."""
        commit_file(self.repo, "src/code.py", "S = 'pass\\n\\n@mcp.tool()'\n", "feat: code")
        commit_file(self.repo, "tests/fixtures/p.json", '{"mail": "jane.doe' + AT_GMAIL + '"}\n', "test: fixture")
        res = run(self.repo, ".agents/bin/push_scan.py", "--range", "origin/main..HEAD")
        out = res.stdout + res.stderr
        self.assertEqual(res.returncode, 0, out)  # private repo: emails only warn
        self.assertIn("tests/fixtures/p.json", out)
        self.assertNotIn("src/code.py", out)

    @unittest.skipUnless(shutil.which("gitleaks"), "gitleaks is not installed")
    def test_fresh_project_passes_gitleaks(self) -> None:
        """ISSUE-007: hashes in .agents/framework.lock are not reported as keys by gitleaks."""
        res = run(self.repo, ".agents/bin/push_scan.py", "--range", "HEAD")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("gitleaks", res.stdout)

    def test_clean_push_passes_and_consent_is_still_required(self) -> None:
        """R2.1: clean commits pass the scan; without consent the push is still refused."""
        commit_file(self.repo, "notes.txt", "contact: user@example.com\n", "docs: notes")
        refused = run(self.repo, "git", "push", "origin", "HEAD:main", env={"PATH": NO_GITLEAKS_PATH})
        self.assertIn("RULE-CORE-010", refused.stdout + refused.stderr)
        ok = self.push()
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertIn("推送前掃描通過", ok.stdout + ok.stderr)


class StagedScanTest(ProjectCase):
    """R-08 / ISSUE-018: commit time uses the same gitleaks rules as push time."""

    def stage(self, rel: str, content: str) -> None:
        """Write a file and stage it.

        Args:
            rel: File path inside the repo.
            content: File content.
        """
        (self.repo / rel).write_text(content, encoding="utf-8")
        run(self.repo, "git", "add", rel)

    @unittest.skipUnless(shutil.which("gitleaks"), "gitleaks is not installed")
    def test_generic_token_is_blocked_at_commit(self) -> None:
        """A `token=<value>` the built-in grep misses is blocked before the commit, value masked."""
        value = "abcd1234" + "secret"
        self.stage("config.txt", f"url=https://x/?token={value}\n")
        res = run(self.repo, "git", "commit", "-q", "-m", "chore: config")
        out = res.stdout + res.stderr
        self.assertNotEqual(res.returncode, 0, out)
        self.assertIn("PRE-COMMIT BLOCKED", out)
        self.assertIn("config.txt:1", out)
        self.assertNotIn(value, out)

    @unittest.skipUnless(shutil.which("gitleaks"), "gitleaks is not installed")
    def test_email_only_warns_in_private_repo_at_commit(self) -> None:
        """Same policy as push: an email warns in a private repo and the commit goes through."""
        self.stage("people.txt", "mail: jane.doe" + AT_GMAIL + "\n")
        res = run(self.repo, "git", "commit", "-q", "-m", "docs: people")
        out = res.stdout + res.stderr
        self.assertEqual(res.returncode, 0, out)
        self.assertIn("RULE-SEC-002", out)

    def test_staged_scan_without_gitleaks_is_silent(self) -> None:
        """Without gitleaks the hook's built-in patterns already ran; --staged adds nothing."""
        self.stage("notes.txt", "hello\n")
        res = run(self.repo, ".agents/bin/push_scan.py", "--staged", env={"PATH": NO_GITLEAKS_PATH})
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(res.stdout.strip(), "")


class GeneratedProjectTest(ProjectCase):
    """R2.2–R2.4, R2.7, R2.8: S8, S9 and the day-one checklist of a new project."""

    def test_day_one_files_and_checks_pass(self) -> None:
        """R2.3, R2.7, R2.8: Brewfile, .gitleaks.toml, SECURITY.md exist and the security gate passes."""
        brewfile = (self.repo / "Brewfile").read_text(encoding="utf-8")
        self.assertIn('brew "gitleaks"', brewfile)
        self.assertIn("gitleaks-base.toml", (self.repo / ".gitleaks.toml").read_text(encoding="utf-8"))
        self.assertTrue((self.repo / "SECURITY.md").exists())
        self.assertIn('visibility = "private"', (self.repo / ".agents" / "project.toml").read_text(encoding="utf-8"))
        res = run(self.repo, ".agents/bin/security_check.py")
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertNotIn("RULE-SEC-009", res.stdout)
        self.assertNotIn("RULE-SEC-005", res.stdout)

    def test_s8_hard_coded_password_blocks(self) -> None:
        """S8: `password = "abc123"` as a default in services/ is CRITICAL and blocks.

        @spec SPEC-003 S8
        """
        svc = self.repo / "src" / "secproj" / "services" / "login.py"
        svc.write_text('"""Login service."""\n\nimport logging\n\nlogger = logging.getLogger(__name__)\n'
                       'password = "abc' + '123"\n', encoding="utf-8")
        res = run(self.repo, ".agents/skills/code-review-guard/scripts/review_guard.py", str(self.repo))
        self.assertNotEqual(res.returncode, 0, res.stdout)
        self.assertIn("RULE-SEC-003", res.stdout)
        self.assertNotIn("abc123", res.stdout)

    def test_s9_tests_are_isolated(self) -> None:
        """S9: tests get a temp DATA_DIR, never read the real .env, and cannot reach the internet.

        @spec SPEC-003 S9
        """
        (self.repo / ".env").write_text("DATA_DIR=/should/never/be/used\n", encoding="utf-8")
        probe = self.repo / "tests" / "test_isolation_probe.py"
        probe.write_text('''"""Probe for the isolation guard."""
import socket, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from secproj.config.settings import load_config
from tests import ExternalNetworkBlocked


class Probe(unittest.TestCase):
    """Isolation probe."""

    def test_data_dir_is_temporary(self):
        """DATA_DIR comes from the guard, not the real .env."""
        cfg = load_config()
        self.assertTrue(str(cfg.data_dir).startswith(tempfile.gettempdir().rstrip("/")) or "tests-isolated-" in str(cfg.data_dir))
        self.assertNotIn("should/never", str(cfg.data_dir))

    def test_external_network_is_blocked(self):
        """Connecting outside this computer fails."""
        with self.assertRaises(ExternalNetworkBlocked):
            socket.create_connection(("93.184.216.34", 80), timeout=1)
''', encoding="utf-8")
        res = run(self.repo, sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-v")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        for probe in ("test_data_dir_is_temporary", "test_external_network_is_blocked"):  # they ran (and passed:
            self.assertIn(probe, res.stderr)  # returncode 0); no fixed total, starter tests keep being added
        self.assertIn("blocked external connection", res.stderr)
        self.assertNotIn("ResourceWarning", res.stderr)


class GuardRulesTest(unittest.TestCase):
    """R2.2, R2.5, R2.6: rule functions used by code-review-guard."""

    def test_credentials_detected_and_placeholders_ignored(self) -> None:
        """R2.2: real values are flagged (masked); placeholders, env names and test names pass."""
        hits = [ln for ln in ('pin = "4321"', 'url = "https://bob:' + 's3cretpw' + '@' + 'db.local/x"', 'API = "https://x.io/v1?api_key=' + 'abcdef123456"')
                if secret_rules.credential_findings(ln)]
        self.assertEqual(len(hits), 3)
        for line in ('password = "<your password>"', 'password: str = ""', 'PASSWORD_ENV = "APP_PASSWORD"',
                     'GreetingRequest(user_name="Alice")', 'password = os.environ["PASSWORD"]'):
            self.assertEqual(secret_rules.credential_findings(line), [], line)

    def test_config_loading_only_in_allowed_layers(self) -> None:
        """R2.5: `.env` loaders below config and `load_config()` in services are CRITICAL."""
        tree = ast.parse("from dotenv import load_dotenv\nload_dotenv()\ncfg = load_config()\np = cfg.data_dir / 'x'\n")
        found = guard_security.config_issues(tree, "services", {"config"})
        self.assertEqual([sev for sev, _l, _m in found], ["CRITICAL", "CRITICAL", "IMPORTANT"])
        self.assertEqual(guard_security.config_issues(tree, "config", {"config"}), [])
        entry = guard_security.config_issues(ast.parse("cfg = load_config()\n"), "entrypoints", {"config"})
        self.assertEqual(entry, [])

    def test_except_must_log_or_raise(self) -> None:
        """R2.6: `except: pass` is CRITICAL, silent fallback IMPORTANT, logged / re-raised passes."""
        code = ("try:\n    a()\nexcept Exception:\n    pass\n"
                "try:\n    a()\nexcept ValueError:\n    x = 1\n"
                "try:\n    a()\nexcept OSError:\n    logger.warning('x')\n"
                "try:\n    a()\nexcept KeyError:\n    raise\n")
        severities = [sev for sev, _l, _m in guard_security.except_issues(ast.parse(code))]
        self.assertEqual(severities, ["CRITICAL", "IMPORTANT"])

    def test_pii_rules(self) -> None:
        """R2.1: national IDs need a valid checksum; example emails are allowed."""
        self.assertTrue(secret_rules.tw_id_valid("A" + "123456789"))
        self.assertFalse(secret_rules.tw_id_valid("A" + "123456788"))
        self.assertEqual(secret_rules.pii_findings("mail user@example.com"), [])
        kinds = {k for k, _v in secret_rules.pii_findings("call 0912-" + "345-678")}
        self.assertEqual(kinds, {"phone"})


class CiAndLoggingTest(unittest.TestCase):
    """R2.6, R2.7: hardened CI and token-masking logs."""

    def test_rendered_ci_is_hardened(self) -> None:
        """R2.7: permissions read-only, SHA-pinned actions, pip-audit, licenses, pnpm audit."""
        for base, addons in (("python", []), ("node", []), ("python", ["gas"])):
            langs = ["python"] if base == "python" else ["node"]
            langs += ["gas"] if "gas" in addons else []
            settings = {"languages": langs, "base": base, "addons": addons, "test": "true"}
            text = build_ci_workflow(settings)
            gaps = security_check.ci_issues(text, base == "python", base == "node" or bool(addons))
            self.assertEqual(gaps, [], f"{base} {addons}: {gaps}")

    def test_template_ci_is_hardened(self) -> None:
        """R2.7: the template's own workflow passes the same check."""
        text = (TEMPLATE_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertEqual(security_check.ci_issues(text, True, False), [])

    def test_log_redaction(self) -> None:
        """R2.6: tokens in URLs and Bearer headers are masked in every log line."""
        self.assertIn("from .redaction import redact", PY_LOGGING)  # ISSUE-076: the copied rule file
        source = (TEMPLATE_ROOT / "src" / "project_template" / "config" / "redaction.py").read_text(encoding="utf-8")
        ns: dict = {"__name__": "generated_redaction"}
        exec(compile(source, "redaction", "exec"), ns)  # noqa: S102 - template source under test
        line = ns["redact"]("GET /cb?token=" + "abc123secret&x=1 Authorization: Bearer " + "eyJabc.def")
        self.assertNotIn("abc123secret", line)
        self.assertNotIn("eyJabc.def", line)
        self.assertIn("token=***", line)


class MiniTomlTest(unittest.TestCase):
    """R2.1: the pre-push hook may run on macOS's /usr/bin/python3 (3.9, no tomllib)."""

    def test_fallback_parser_reads_template_config(self) -> None:
        """The built-in TOML parser reads arrays of tables and matches tomllib."""
        import tomllib

        import project_config

        text = (TEMPLATE_ROOT / ".agents" / "project.toml").read_text(encoding="utf-8")
        self.assertEqual(project_config._MiniToml(text).parse(), tomllib.loads(text))
        doc = project_config._MiniToml('[[a.b]]\nx = 1\n[[a.b]]\nx = 2\n[c]\ny = "z"\n').parse()
        self.assertEqual(doc, {"a": {"b": [{"x": 1}, {"x": 2}]}, "c": {"y": "z"}})


if __name__ == "__main__":
    unittest.main()
