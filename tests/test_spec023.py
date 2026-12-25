#!/usr/bin/env python3
"""SPEC-023: review roles — a kickoff plan with every role, then roles suggested from the change."""

from __future__ import annotations

import argparse
import json
import logging
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))

import review_roles  # noqa: E402

from project_template.services import update_all  # noqa: E402
from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)


def agentctl(root: Path, *args: str) -> subprocess.CompletedProcess:
    """Run the project's agentctl.

    Args:
        root: Project root.
        *args: agentctl arguments.

    Returns:
        The finished process (text output).
    """
    return subprocess.run([sys.executable, str(root / "scripts" / "agentctl.py"), *args], cwd=root,
                          capture_output=True, text=True, check=False)


class CatalogTest(unittest.TestCase):
    """The role catalog and the suggestions (pure functions)."""

    def test_catalog(self) -> None:
        """@spec SPEC-023 S1: 25 roles with unique ids, each described and triggerable; baselines use known ids."""
        ids = [role.id for role in review_roles.ROLES]
        self.assertEqual(len(ids), 25)
        self.assertEqual(len(set(ids)), 25)
        for role in review_roles.ROLES:
            self.assertTrue(role.name and role.focus, role.id)
            self.assertTrue(role.paths or role.keywords, role.id)
        for scope, base in review_roles.BASELINE.items():
            self.assertTrue(set(base) <= set(ids), scope)
        self.assertEqual(review_roles.BASELINE["module"], ("product", "qa", "security"))
        self.assertTrue(set(review_roles.BASELINE["module"]) < set(review_roles.BASELINE["system"]))

    def test_suggest(self) -> None:
        """@spec SPEC-023 S2: baseline roles plus roles matched by path or words, each extra one with a reason."""
        found = review_roles.suggest(["src/app/entrypoints/mcp_server.py"], "新增 MCP 工具", "module")
        by_id = {item.role.id: item for item in found}
        for rid in ("product", "qa", "security"):
            self.assertTrue(by_id[rid].baseline, rid)
        for rid in ("threat-model", "ai-context"):
            self.assertIn(rid, by_id)
            self.assertFalse(by_id[rid].baseline)
        for item in found:
            if not item.baseline:
                self.assertTrue(item.reasons, item.role.id)

    def test_feature_scope_has_no_baseline_but_code_brings_qa(self) -> None:
        """A feature-scope code change has no baseline, yet testing is always suggested for code."""
        found = review_roles.suggest(["src/app/services/x.py"], "", "feature")
        self.assertIn("qa", [item.role.id for item in found])
        self.assertFalse(any(item.baseline for item in found))


class CommandTest(unittest.TestCase):
    """agentctl roles / plan / check in a generated project."""

    @classmethod
    def setUpClass(cls) -> None:
        """Generate one project shared by the command tests."""
        cls.base = Path(tempfile.mkdtemp(prefix="spec023-"))
        cls.root = cls.base / "app"
        scaffold_project(cls.root, "app", init_git_repo=False)

    @classmethod
    def tearDownClass(cls) -> None:
        """Remove the project."""
        shutil.rmtree(cls.base, True)

    def test_roles_suggest_from_task(self) -> None:
        """@spec SPEC-023 S3: `roles suggest --task … --json` lists ids, baseline flags and reasons."""
        tasks = self.root / ".agents" / "tasks"
        tasks.mkdir(parents=True, exist_ok=True)
        card = {"id": "TASK-001", "title": "新增 MCP 工具", "scope": "module",
                "paths": ["src/app/entrypoints/mcp_server.py"], "status": "in_progress"}
        (tasks / "TASK-001-mcp.json").write_text(json.dumps(card, ensure_ascii=False), encoding="utf-8")
        res = agentctl(self.root, "roles", "suggest", "--task", "TASK-001", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        rows = json.loads(res.stdout)
        ids = {row["id"]: row for row in rows}
        self.assertTrue(ids["security"]["baseline"])
        self.assertIn("threat-model", ids)
        self.assertTrue(ids["threat-model"]["reasons"])
        listing = agentctl(self.root, "roles")
        self.assertIn("threat-model", listing.stdout)

    def test_kickoff_plan(self) -> None:
        """@spec SPEC-023 S4: `plan --kickoff` writes every role with the kickoff mark."""
        res = agentctl(self.root, "plan", "App kickoff again", "--kickoff")
        self.assertEqual(res.returncode, 0, res.stderr)
        plan = max((self.root / "docs" / "plans").glob("[0-9][0-9][0-9]-*.md"))
        text = plan.read_text(encoding="utf-8")
        self.assertIn(review_roles.KICKOFF_MARK, text)
        for role in review_roles.ROLES:
            self.assertIn(f"### {role.name}", text)
        self.assertEqual(text.count("- **現況診斷**："), 25)

    def test_module_plan_and_feature(self) -> None:
        """@spec SPEC-023 S5: module = baseline + suggested + --roles; feature writes no file but suggests."""
        res = agentctl(self.root, "plan", "Login with password", "--scope", "module", "--roles", "privacy")
        self.assertEqual(res.returncode, 0, res.stderr)
        plan = max((self.root / "docs" / "plans").glob("[0-9][0-9][0-9]-login*.md"))
        text = plan.read_text(encoding="utf-8")
        for rid in ("product", "qa", "security", "privacy"):
            self.assertIn(f"### {review_roles.BY_ID[rid].name}", text)
        before = sorted((self.root / "docs" / "plans").iterdir())
        res = agentctl(self.root, "plan", "Fix typo in help", "--scope", "feature")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(before, sorted((self.root / "docs" / "plans").iterdir()))
        self.assertIn("roles suggest", res.stdout)

    def test_new_project_has_kickoff(self) -> None:
        """@spec SPEC-023 S6: a new project starts with docs/plans/001-kickoff.md and the gate passes."""
        kickoff = self.root / "docs" / "plans" / "001-kickoff.md"
        self.assertTrue(kickoff.is_file())
        self.assertIn(review_roles.KICKOFF_MARK, kickoff.read_text(encoding="utf-8"))
        self.assertEqual(agentctl(self.root, "roles", "kickoff-check").returncode, 0)


class GateTest(unittest.TestCase):
    """The kickoff gate in check, and update_all treating it as the project's own gate."""

    def test_missing_kickoff_fails(self) -> None:
        """@spec SPEC-023 S7: no kickoff plan → the gate fails and names the command; update_all still commits."""
        base = Path(tempfile.mkdtemp(prefix="spec023-gate-"))
        self.addCleanup(shutil.rmtree, base, True)
        root = base / "app"
        scaffold_project(root, "app", init_git_repo=False)
        (root / "docs" / "plans" / "001-kickoff.md").unlink()
        res = agentctl(root, "roles", "kickoff-check")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("plan", res.stdout + res.stderr)
        self.assertIn("--kickoff", res.stdout + res.stderr)
        self.assertFalse(review_roles.has_kickoff(root))
        self.assertIn("kickoff", update_all.PROJECT_CODE_GATES)
        sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))
        import check_runner  # noqa: E402

        names = [name for name, _cmd in check_runner.build_gates(argparse.Namespace(changed=False), [])]
        self.assertIn("kickoff", names)


if __name__ == "__main__":
    unittest.main()
