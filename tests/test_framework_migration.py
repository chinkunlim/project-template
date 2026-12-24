#!/usr/bin/env python3
"""Migration tests: old projects and a Flask project moved into the new structure.

Run:
    python3 -m unittest tests.test_framework_migration -v
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from framework_support import (  # noqa: E402  (also isolates the tests from this machine)
    PY_CMD,
    TEMPLATE_ROOT,
    make_flask_project,
    make_old_project,
    run,
)


class MigrationTest(unittest.TestCase):
    """migrate_project.py + legacy-migration skill."""

    def setUp(self) -> None:
        """Create an old project and migrate it into a new folder."""
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.old = make_old_project(base)
        self.new = base / "shop_v2"
        res = run(TEMPLATE_ROOT, "scripts/migrate_project.py", "--from", str(self.old), "--target", str(self.new))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def tearDown(self) -> None:
        """Remove the temporary folders."""
        self.tmp.cleanup()

    def test_history_plan_and_old_project_untouched(self) -> None:
        """History is kept, files sit in legacy/, the plan lists batches/deps/risks, old repo is unchanged."""
        self.assertEqual(run(self.old, "git", "status", "--porcelain").stdout.strip(), "")
        self.assertIn("init shop", run(self.new, "git", "log", "--follow", "--oneline", "--", "legacy/utils.py").stdout)
        self.assertEqual(run(self.new, "git", "status", "--porcelain").stdout.strip(), "", "everything is committed")
        self.assertTrue((self.new / "legacy" / "app.py").exists())
        self.assertFalse((self.new / "app.py").exists())
        plan = (self.new / "docs" / "migration" / "MIGRATION.md").read_text(encoding="utf-8")
        self.assertIn("uv add 'requests>=2.31'", plan)
        self.assertIn("`TAX_RATE`", plan)
        self.assertIn("legacy/credentials.json", plan.split("## 5. 風險")[1].split("## 6")[0])
        self.assertNotIn("legacy/.env.example` 看起來是機密檔", plan)
        self.assertIn("| ☐ | `legacy/utils.py` | `src/shop_v2/services/` | services |", plan)
        self.assertIn("| ☐ | `legacy/app.py` | `src/shop_v2/entrypoints/` | entrypoints |", plan)
        self.assertTrue((self.new / ".agents" / "skills" / "legacy-migration" / "SKILL.md").exists())
        self.assertFalse((self.new / "legacy" / "data").exists(), "data is not moved into legacy/")
        self.assertFalse((self.new / "data").exists())
        self.assertNotIn("catalog.pdf", run(self.new, "git", "ls-files").stdout)
        self.assertTrue((self.old / "data" / "input" / "catalog.pdf").exists(), "old project keeps its data")
        self.assertIn("rsync -a", plan)
        self.assertIn("../../projects-data/shop-v2/input/", plan)
        self.assertIn("遷移批次", run(self.new, ".agents/bin/agent_task.py", "list").stdout)
        self.assertEqual(run(self.new, "scripts/agentctl.py", "check").returncode, 0, "legacy/ does not break the checks")

    def test_plan_suggests_concrete_targets(self) -> None:
        """Real-world files get a fitting target: I/O code → adapters, known docs → their folder, data → DATA_DIR."""
        from project_template.packs.migration_plan import PlanContext, classify

        ctx = PlanContext(pkg="app")
        cases = {
            ("src/x/hardware.py", ""): "src/app/adapters/",
            ("src/x/ssd1306.py", "import framebuf\nfrom machine import I2C\n"): "src/app/adapters/",
            ("src/x/controller.py", "import time\n"): "src/app/services/",
            ("DECISIONS.md", ""): "docs/adr/",
            ("KNOWN_ISSUES.md", ""): "docs/known-issues/",
            ("AGENTS.md", ""): "docs/standards/PROJECT_RULES.md",
            ("conversations/raw/001_x.md", ""): ".agents/conversations/",
            ("evals/README.md", ""): "evals/EVALS.md",
            (".cursorrules", ""): "docs/standards/PROJECT_RULES.md",
            ("shop.sqlite", ""): "DATA_DIR/db/",
        }
        for (rel, text), expected in cases.items():
            self.assertIn(expected, classify(rel, ctx, text).target, rel)

    def test_move_then_fix_keeps_history(self) -> None:
        """Unchanged move out of legacy/ commits once; the next commit must fix it; `--follow` keeps the history."""
        dest = "src/shop_v2/services/pricing.py"
        run(self.new, "git", "mv", "legacy/utils.py", dest)
        move = run(self.new, "scripts/agentctl.py", "commit", "--agent", "tester", "--bump", "none", "-m", "refactor(migration): move utils from legacy")
        self.assertEqual(move.returncode, 0, move.stdout + move.stderr)
        self.assertEqual(run(self.new, "scripts/agentctl.py", "check").returncode, 1, "check still demands docs")
        (self.new / "README.md").write_text("# Shop v2\n", encoding="utf-8")
        blocked = run(self.new, "scripts/agentctl.py", "commit", "--agent", "tester", "-m", "docs: readme")
        self.assertNotEqual(blocked.returncode, 0, "the next commit is blocked until the moved file is fixed")
        (self.new / dest).write_text(
            '"""Price calculations (migrated from legacy/utils.py)."""\n\nimport logging\n\nlogger = logging.getLogger(__name__)\n\n\ndef price_with_tax(price: float, rate: float) -> float:\n'
            '    """Add tax to a price.\n\n    Args:\n        price: Net price.\n        rate: Tax rate, e.g. 0.05.\n\n'
            '    Returns:\n        Gross price rounded to 2 decimals.\n    """\n    return round(price * (1 + rate), 2)\n', encoding="utf-8")
        fixed = run(self.new, "scripts/agentctl.py", "commit", "--agent", "tester", "-m", "refactor(services): document pricing")
        self.assertEqual(fixed.returncode, 0, fixed.stdout + fixed.stderr)
        self.assertIn("init shop", run(self.new, "git", "log", "--follow", "--oneline", "--", dest).stdout)

    def test_changed_move_is_not_exempt(self) -> None:
        """A move that also edits the file (not a 100% rename) gets no exemption."""
        run(self.new, "git", "mv", "legacy/utils.py", "src/shop_v2/services/pricing.py")
        moved = self.new / "src" / "shop_v2" / "services" / "pricing.py"
        moved.write_text(moved.read_text(encoding="utf-8") + "\n\ndef extra(x):\n    return x\n", encoding="utf-8")
        res = run(self.new, "scripts/agentctl.py", "commit", "--agent", "tester", "-m", "refactor(migration): move and edit")
        self.assertNotEqual(res.returncode, 0)

    def test_verify_requires_full_compliance(self) -> None:
        """--verify fails until legacy/ is gone and the project meets every rule, then passes."""
        verify = lambda: run(self.new, "scripts/agentctl.py", "migration", "--verify")  # noqa: E731
        self.assertEqual(verify().returncode, 1)
        toml = self.new / ".agents" / "project.toml"
        # Offline like every test (UV_OFFLINE=1, SPEC-010 R17): test, lint and typecheck run with this interpreter's
        # tools, so a CI runner whose uv cache lacks mypy does not need the network (ISSUE-028)
        text = toml.read_text(encoding="utf-8").replace("uv run python -m unittest", f"{PY_CMD} -m unittest")
        text = text.replace("uv run ruff", f"{PY_CMD} -m ruff").replace('"uv run mypy"', f'"{PY_CMD} -m mypy"')
        toml.write_text(text, encoding="utf-8")
        self.assertNotIn("uv run", "".join(ln for ln in text.splitlines() if ln.startswith(("test ", "lint ", "typecheck "))))
        pkg = self.new / "src" / "shop_v2"
        run(self.new, "git", "mv", "legacy/utils.py", "src/shop_v2/services/pricing.py")
        (pkg / "services" / "pricing.py").write_text(
            '"""Price calculations."""\n\nimport logging\n\nlogger = logging.getLogger(__name__)\n\n\ndef price_with_tax(price: float, rate: float) -> float:\n'
            '    """Add tax to a price.\n\n    Args:\n        price: Net price.\n        rate: Tax rate, e.g. 0.05.\n\n'
            '    Returns:\n        Gross price rounded to 2 decimals.\n    """\n    return round(price * (1 + rate), 2)\n', encoding="utf-8")
        for rel in ("src/shop_v2/services/greeting.py", "src/shop_v2/entrypoints/cli.py", "tests/test_greeting.py"):
            run(self.new, "git", "rm", "-q", rel)
        (self.new / "tests" / "test_pricing.py").write_text(
            '"""Tests for pricing."""\n\nimport sys\nimport unittest\nfrom pathlib import Path\n\n'
            'sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))\n\n'
            'from shop_v2.services.pricing import price_with_tax  # noqa: E402\n\n\n'
            'class PricingTest(unittest.TestCase):\n    """Tax maths."""\n\n'
            '    def test_tax(self) -> None:\n        """5% tax on 100."""\n        self.assertEqual(price_with_tax(100, 0.05), 105.0)\n', encoding="utf-8")
        run(self.new, "git", "rm", "-q", "-r", "legacy")
        (self.new / "README.md").write_text("# Shop v2\n\nPricing tools for the shop.\n", encoding="utf-8")
        arch = self.new / "docs" / "architecture" / "ARCHITECTURE.md"
        arch.write_text(arch.read_text(encoding="utf-8").replace("TODO: 用幾句話或一張圖說明主要元件", "services/pricing 計算含稅價"), encoding="utf-8")
        plan = self.new / "docs" / "migration" / "MIGRATION.md"
        plan.write_text(plan.read_text(encoding="utf-8").replace("| ☐ |", "| ☑ |"), encoding="utf-8")
        for task in json.loads("[]") or [p.name.split("-")[0] + "-" + p.name.split("-")[1] for p in (self.new / ".agents" / "tasks").glob("TASK-*.json")]:
            run(self.new, ".agents/bin/agent_task.py", "done", task, "--agent", "tester", "--summary", "migrated")
        run(self.new, ".agents/bin/update_tree.py")  # normally done by `agentctl commit`
        res = verify()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("遷移完成", res.stdout)


class FlaskMigrationTest(unittest.TestCase):
    """Maintain mode keeps Flask; develop mode requires FastAPI."""

    def setUp(self) -> None:
        """Create the old Flask project."""
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.old = make_flask_project(self.base)

    def tearDown(self) -> None:
        """Remove the temporary folders."""
        self.tmp.cleanup()

    def migrate(self, name: str, mode: str) -> tuple[Path, str]:
        """Migrate the old project in the given mode.

        Args:
            name: New folder name.
            mode: `maintain` or `develop`.

        Returns:
            Tuple of the new project path and its MIGRATION.md text.
        """
        target = self.base / name
        res = run(TEMPLATE_ROOT, "scripts/migrate_project.py", "--from", str(self.old), "--target", str(target), "--mode", mode)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        return target, (target / "docs" / "migration" / "MIGRATION.md").read_text(encoding="utf-8")

    def test_maintain_keeps_flask(self) -> None:
        """Maintain mode: Flask allowed, routes stay Flask, DB files go to the db batch, no FastAPI scaffold."""
        target, plan = self.migrate("keep", "maintain")
        toml = (target / ".agents" / "project.toml").read_text(encoding="utf-8")
        self.assertIn("forbidden_imports = []", toml)
        self.assertIn("維護模式", plan)
        self.assertIn("| ☐ | `legacy/app.py` | `src/keep/entrypoints/http/（保留 Flask）` | entrypoints |", plan)
        self.assertIn("| ☐ | `legacy/models.py` | `src/keep/adapters/db/` | db |", plan)
        self.assertIn("| ☐ | `legacy/migrations/versions/abc123_items.py` | `alembic/versions/（保留舊的 revision，取代範例 0001）` | db |", plan)
        self.assertIn("src/keep/entrypoints/http/templates/", plan)
        self.assertTrue((target / "src" / "keep" / "adapters" / "db" / "session.py").exists(), "db add-on detected")
        self.assertFalse((target / "src" / "keep" / "entrypoints" / "http" / "app.py").exists(), "no FastAPI in maintain mode")
        switch = run(target, "scripts/agentctl.py", "migration", "--develop")
        self.assertEqual(switch.returncode, 0, switch.stdout + switch.stderr)
        self.assertIn('"flask:', (target / ".agents" / "project.toml").read_text(encoding="utf-8"))
        self.assertIn("Flask → FastAPI", run(target, ".agents/bin/agent_task.py", "list").stdout)

    def test_develop_requires_fastapi(self) -> None:
        """Develop mode: Flask forbidden, conversion batch planned, FastAPI scaffold present."""
        target, plan = self.migrate("grow", "develop")
        self.assertIn('"flask:', (target / ".agents" / "project.toml").read_text(encoding="utf-8"))
        self.assertIn("開發模式", plan)
        self.assertIn("Flask → FastAPI 改寫", plan)
        self.assertIn("（改寫成 FastAPI）", plan)
        self.assertTrue((target / "src" / "grow" / "entrypoints" / "http" / "app.py").exists())
        self.assertTrue((target / ".agents" / "skills" / "legacy-migration" / "FLASK_TO_FASTAPI.md").exists())
        (target / "src" / "grow" / "services" / "bad.py").write_text('"""Uses Flask."""\n\nimport flask  # noqa: F401\n', encoding="utf-8")
        guard = run(target, ".agents/skills/code-review-guard/scripts/review_guard.py")
        self.assertNotEqual(guard.returncode, 0)
        self.assertIn("禁止使用 `flask`", guard.stdout)


if __name__ == "__main__":
    unittest.main()
