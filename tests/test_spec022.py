#!/usr/bin/env python3
"""SPEC-022: generated output fully checked, one action policy, I/O through adapters, fleet health."""

from __future__ import annotations

import ast
import logging
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "skills" / "code-review-guard" / "scripts"))

import guard_injection  # noqa: E402

from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)
ENV = {"TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1"}
# Every non-experimental stack, and every Python add-on at least once (ADR-021 keeps go/rust/gas/mobile out)
COMBOS = [("python", []), ("python", ["api", "db", "web", "ollama", "evals"]), ("python", ["api"]),
          ("node", ["web"]), ("generic", []), ("both", [])]


def injection_findings(root: Path) -> list[str]:
    """Run the three injection checks over a generated project's own code.

    Args:
        root: Generated project.

    Returns:
        `path:line message` for every finding that has no reasoned allow comment.
    """
    found: list[str] = []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if not path.is_file() or rel.startswith((".agents/", ".venv/", "node_modules/")) or "/tests/" in f"/{rel}":
            continue
        if path.suffix == ".py":
            text = path.read_text(encoding="utf-8")
            tree = ast.parse(text)
            issues = guard_injection.unsafe_exec_issues(tree) + guard_injection.prompt_mix_issues(tree)
        elif path.suffix in (".js", ".mjs", ".ts", ".html"):
            text = path.read_text(encoding="utf-8")
            issues = guard_injection.untrusted_html_issues(text, rel)
        else:
            continue
        found += [f"{rel}:{line} {msg[:70]}" for _sev, line, msg in guard_injection.apply_allow(issues, text)]
    return found


class GeneratedOutputTest(unittest.TestCase):
    """S1: the string templates are checked through what they generate."""

    def test_every_combination_passes_its_own_checks(self) -> None:
        """@spec SPEC-022 S1: each stack / add-on combination generates code that passes ruff and the injection checks."""
        for stack, addons in COMBOS:
            with self.subTest(stack=stack, addons=addons), tempfile.TemporaryDirectory(prefix="spec022-") as tmp:
                root = Path(tmp) / "app"
                with mock.patch.dict(os.environ, ENV):
                    scaffold_project(root, "app", stack=stack, addons=addons, init_git_repo=False)
                self.assertEqual(injection_findings(root), [])
                if (root / "pyproject.toml").is_file():
                    res = subprocess.run([sys.executable, "-m", "ruff", "check", "--output-format", "concise", "."],
                                         cwd=root, capture_output=True, text=True, check=False)
                    self.assertEqual(res.returncode, 0, res.stdout[-3000:] + res.stderr[-1000:])


class PolicyTest(unittest.TestCase):
    """S2, S3: one policy decides confirmation and trusted folders for MCP and HTTP."""

    def test_confirmation(self) -> None:
        """@spec SPEC-022 S2: a write needs confirm; read actions do not; unknown actions are a programming error."""
        from project_template.services import policy

        self.assertEqual(policy.check("push_project", False).reason, "needs_confirm")
        self.assertTrue(policy.check("push_project", True).allowed)
        self.assertTrue(policy.check("fetch", False).allowed)
        with self.assertRaises(KeyError):
            policy.check("no_such_action", True)
        with self.assertRaises(PermissionError):
            policy.require("create_project", False)

    def test_untrusted_folder(self) -> None:
        """@spec SPEC-022 S3: an untracked folder is refused until confirmed, through check() and require()."""
        from project_template.services import policy

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(policy, "trusted_projects", return_value=set()):
            decision = policy.check("project_command_read", False, [Path(tmp)])
            self.assertEqual(decision.reason, "untrusted_folder")
            with self.assertRaises(policy.UntrustedFolderError):
                policy.require("fetch", False, [Path(tmp)])
            self.assertTrue(policy.check("fetch", True, [Path(tmp)]).allowed)

    def test_entry_points_do_not_decide_on_their_own(self) -> None:
        """@spec SPEC-022 S3: MCP tools and HTTP routes hold no confirm logic of their own any more."""
        folder = TEMPLATE_ROOT / "src" / "project_template" / "entrypoints"
        offenders = [f"{p.name}:{n}" for p in folder.glob("*.py") if p.name != "openwebui_tool.py"  # a client, not a gate
                     for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
                     if "need_confirm(" in line or "if not confirm" in line or "if confirm else" in line]
        self.assertEqual(offenders, [])


class LayeringTest(unittest.TestCase):
    """S4: services decide, adapters run commands (RULE-ARCH-001)."""

    def test_services_do_not_call_subprocess(self) -> None:
        """@spec SPEC-022 S4: no services module imports or calls subprocess directly."""
        offenders = []
        for path in sorted((TEMPLATE_ROOT / "src" / "project_template" / "services").glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else []
                module = node.module if isinstance(node, ast.ImportFrom) else ""
                if "subprocess" in names or module == "subprocess":
                    offenders.append(f"{path.name}:{node.lineno}")
        self.assertEqual(offenders, [])


class ProjectConfigSplitTest(unittest.TestCase):
    """S5: project_config split by responsibility without breaking its callers."""

    def test_names_still_importable_and_file_smaller(self) -> None:
        """@spec SPEC-022 S5: the moved names import from project_config; the file is under 500 lines."""
        import project_config

        for name in ("load_config", "parse_toml", "bump_semver", "add_unreleased_entry", "resolve_agent_identity",
                     "AUTO_VERSION_FILES", "FRAMEWORK_VERSION", "_read_version_from", "_MiniToml", "SECRET_PATTERNS"):
            self.assertTrue(hasattr(project_config, name), name)
        lines = (TEMPLATE_ROOT / ".agents" / "lib" / "project_config.py").read_text(encoding="utf-8").count("\n")
        self.assertLess(lines, 500)


class FleetHealthTest(unittest.TestCase):
    """S6: lag, CI, stuck and lifecycle per project; attention first."""

    def test_lag_stuck_ci_and_order(self) -> None:
        """@spec SPEC-022 S6: two releases behind with autosaves only; CI unknown without gh; problems sort first."""
        from project_template.adapters import github_ci
        from project_template.services import fleet_health

        releases = [(1, 1, 1), (1, 3, 0), (1, 4, 0)]  # made-up versions: the test must not depend on the release
        self.assertEqual(fleet_health.version_lag("1.1.1", releases), 2)
        self.assertEqual(fleet_health.version_lag("1.4.0", releases), 0)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / "docs" / "history").mkdir(parents=True)
            (root / "docs" / "history" / "x.md").write_text("x\n", encoding="utf-8")
            self.assertEqual(fleet_health.stuck(root), "autosave")
            (root / "README.md").write_text("x\n", encoding="utf-8")
            self.assertEqual(fleet_health.stuck(root), "changes")
            github_ci._CACHE.clear()
            with mock.patch("shutil.which", return_value=None):
                self.assertEqual(github_ci.latest(root), "unknown")
        rows = [{"name": "b", "ci": "success", "stuck": "", "version_lag": 0},
                {"name": "a", "ci": "success", "stuck": "", "version_lag": 0},
                {"name": "z", "ci": "failure", "stuck": "", "version_lag": 0}]
        self.assertEqual([r["name"] for r in fleet_health.problem_first(rows)], ["z", "a", "b"])

    def test_ci_answer_is_cached(self) -> None:
        """@spec SPEC-022 S6: a second look within ten minutes does not call gh again."""
        from project_template.adapters import github_ci

        github_ci._CACHE.clear()
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(github_ci, "_ask", return_value="success") as ask:
            github_ci.latest(Path(tmp), now=100.0)
            github_ci.latest(Path(tmp), now=200.0)
            github_ci.latest(Path(tmp), now=100.0 + github_ci.CACHE_SECONDS + 1)
        self.assertEqual(ask.call_count, 2)


if __name__ == "__main__":
    unittest.main()
