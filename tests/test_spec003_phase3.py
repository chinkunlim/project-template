#!/usr/bin/env python3
"""Acceptance tests for SPEC-003 phase 3 (project scale, work scope, completion definition, CI tools).

Each test names the SPEC-003 requirement (R0.x / R3.x) or scenario (Sx) it covers. Projects are
scaffolded once per scale and copied for each test, so the suite stays fast.
"""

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
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import coverage_gate  # noqa: E402
import dod  # noqa: E402
import feature_inventory  # noqa: E402
import project_config  # noqa: E402
import readme_facts  # noqa: E402
import release_tag  # noqa: E402
import scale as sc  # noqa: E402
import work_scope  # noqa: E402

from project_template.packs.ci_files import build_ci_workflow  # noqa: E402
from project_template.packs.stack_config import project_settings  # noqa: E402
from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)

TEST_ENV = {
    "GIT_AUTHOR_NAME": "Template Test", "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Template Test", "GIT_COMMITTER_EMAIL": "test@example.com",
    "TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1",
}
CACHE: dict[str, Path] = {}
CACHE_ROOT = Path(tempfile.mkdtemp(prefix="spec003p3-cache-"))


def run(cwd: Path, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    """Run a command in `cwd` and capture its output.

    Args:
        cwd: Working directory.
        *args: Command and arguments; a leading `.py` path runs with the current Python.
        env: Extra environment variables.

    Returns:
        The completed process.
    """
    cmd = [sys.executable, *args] if args[0].endswith(".py") else list(args)
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False, env={**os.environ, **TEST_ENV, **(env or {})})


def agentctl(repo: Path, *args: str) -> subprocess.CompletedProcess:
    """Run `scripts/agentctl.py` inside a project.

    Args:
        repo: Project root.
        *args: Sub-command and options.

    Returns:
        The completed process.
    """
    return run(repo, "scripts/agentctl.py", *args)


def project(scale: str, dest: Path) -> Path:
    """Copy a scaffolded project of `scale` into `dest/proj` (scaffolding it once per scale).

    Args:
        scale: `feature`, `module` or `system`.
        dest: Folder that receives the copy.

    Returns:
        The project root.
    """
    if scale not in CACHE or not CACHE[scale].is_dir():  # other test modules reuse this after teardown
        for key, value in TEST_ENV.items():
            os.environ.setdefault(key, value)
        src = CACHE_ROOT / scale / "proj"
        scaffold_project(src, "scaleproj", stack="python", scale=scale)
        CACHE[scale] = src
    target = dest / "proj"
    shutil.copytree(CACHE[scale], target, symlinks=True)
    return target


def commit_all(repo: Path, message: str) -> None:
    """Stage everything and commit without hooks (test setup only).

    Args:
        repo: Repository root.
        message: Commit message.
    """
    run(repo, "git", "add", "-A")
    res = run(repo, "git", "commit", "-q", "--no-verify", "-m", message)
    if res.returncode != 0:
        raise AssertionError(res.stdout + res.stderr)


def load(repo: Path) -> dict:
    """Load a project's configuration.

    Args:
        repo: Project root.

    Returns:
        Configuration dict.
    """
    return project_config.load_config(repo)


class TempCase(unittest.TestCase):
    """A temporary folder per test."""

    def setUp(self) -> None:
        """Create the temporary folder."""
        self.tmp = Path(tempfile.mkdtemp(prefix="spec003p3-"))

    def tearDown(self) -> None:
        """Delete the temporary folder."""
        shutil.rmtree(self.tmp, ignore_errors=True)


class ProjectScaleTest(TempCase):
    """R0.1–R0.3, R3.2: S1, S2, S3, S10."""

    def test_s1_feature_project_stays_light(self) -> None:
        """S1: a feature project gets no system files, and `scale check` passes with suggestions only.

        @spec SPEC-003 S1
        """
        repo = project("feature", self.tmp)
        self.assertIn('scale = "feature"', (repo / ".agents" / "project.toml").read_text(encoding="utf-8"))
        for rel in ("update.sh", "SECURITY.md", "docs/ROADMAP.md", "docs/architecture/GLOSSARY.md"):
            self.assertFalse((repo / rel).exists(), rel)
        res = agentctl(repo, "scale", "check")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("更高級別才需要", res.stdout)

    def test_system_project_gets_its_files(self) -> None:
        """R0.2: `--scale system` (the default) writes update.sh, SECURITY.md, GLOSSARY and ROADMAP."""
        repo = project("system", self.tmp)
        for rel in ("update.sh", "SECURITY.md", "docs/ROADMAP.md", "docs/architecture/GLOSSARY.md"):
            self.assertTrue((repo / rel).is_file(), rel)
        self.assertTrue(os.access(repo / "update.sh", os.X_OK))

    def test_s3_invalid_scale_is_rejected(self) -> None:
        """S3: `scale = "huge"` stops every sub-command with the valid values and a non-zero code.

        @spec SPEC-003 S3
        """
        repo = project("feature", self.tmp)
        toml = repo / ".agents" / "project.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace('scale = "feature"', 'scale = "huge"'), encoding="utf-8")
        for args in (("status", "--brief"), ("check",), ("scale", "show")):
            res = agentctl(repo, *args)
            self.assertEqual(res.returncode, 2, args)
            self.assertIn("feature|module|system", res.stderr)
        self.assertIn('scale = "huge"', toml.read_text(encoding="utf-8"))

    def test_s2_update_adopts_system_with_baseline(self) -> None:
        """S2: a project without `scale` gets `system`; files it already lacked are suggestions, not errors.

        @spec SPEC-003 S2
        """
        repo = project("feature", self.tmp)
        toml = repo / ".agents" / "project.toml"
        toml.write_text("\n".join(ln for ln in toml.read_text(encoding="utf-8").splitlines() if not ln.startswith("scale =")) + "\n",
                        encoding="utf-8")
        commit_all(repo, "chore: old project without scale")
        res = run(TEMPLATE_ROOT, ".agents/bin/update_framework.py", "--from", str(TEMPLATE_ROOT), "--project", str(repo))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn('scale = "system"', toml.read_text(encoding="utf-8"))
        base = json.loads((repo / sc.BASELINE_FILE).read_text(encoding="utf-8"))
        self.assertEqual(base["origin"], "update")
        self.assertIn("update.sh", base["missing"])
        check = agentctl(repo, "scale", "check")
        self.assertEqual(check.returncode, 0, check.stdout)
        self.assertIn("建議補", check.stdout)
        report = dod.evaluate(repo, load(repo))
        failed = " ".join(text for ok, _c, text in report["results"] if not ok)
        self.assertIn("update.sh", failed)  # R0.5 step 4: the release bar is not relaxed

    def test_s10_completion_definition_by_scale(self) -> None:
        """S10: a system project without update.sh and SECURITY.md fails both items; a feature project is not asked.

        @spec SPEC-003 S10
        """
        repo = project("system", self.tmp)
        (repo / "update.sh").unlink()
        (repo / "SECURITY.md").unlink()
        failed = [text for ok, _c, text in dod.evaluate(repo, load(repo))["results"] if not ok]
        self.assertTrue(any("update.sh" in t for t in failed), failed)
        self.assertTrue(any("SECURITY.md" in t for t in failed), failed)
        small = project("feature", self.tmp / "f")
        texts = " ".join(text for _ok, _c, text in dod.evaluate(small, load(small))["results"])
        self.assertNotIn("update.sh", texts)
        self.assertNotIn("SECURITY.md", texts)
        self.assertTrue(dod.checklist("feature") and len(dod.checklist("system")) > len(dod.checklist("feature")))


class ScaleChangeTest(TempCase):
    """R0.5, R0.6: S17, S19, S22, S24."""

    def test_s17_upgrade_adds_templates_without_overwriting(self) -> None:
        """S17: module → system adds the missing files, opens ROADMAP items and records a baseline.

        @spec SPEC-003 S17
        """
        repo = project("module", self.tmp)
        for n in range(1, 6):
            (repo / "docs" / "adr" / f"00{n}-decision.md").write_text(f"# ADR-00{n}\n\nbody\n", encoding="utf-8")
        readme_before = (repo / "README.md").read_text(encoding="utf-8")
        commit_all(repo, "docs: five ADRs")
        dry = agentctl(repo, "scale", "set", "system")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertIn("dry-run", dry.stdout)
        self.assertFalse((repo / "SECURITY.md").exists())
        res = agentctl(repo, "scale", "set", "system", "--yes")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        for rel in ("SECURITY.md", "docs/ROADMAP.md", "docs/architecture/GLOSSARY.md"):
            self.assertTrue((repo / rel).is_file(), rel)
        self.assertEqual((repo / "README.md").read_text(encoding="utf-8"), readme_before)
        roadmap_text = (repo / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn("| R-01 | 核心 |", roadmap_text)
        self.assertIn("SECURITY.md", roadmap_text)
        self.assertTrue(sc.is_pre_baseline(repo, "docs/adr/001-decision.md"))
        (repo / "docs" / "adr" / "006-new.md").write_text("# ADR-006\n", encoding="utf-8")
        self.assertFalse(sc.is_pre_baseline(repo, "docs/adr/006-new.md"))
        self.assertEqual(sc.load_history(repo)[-1]["to"], "system")

    def test_s19_downgrade_needs_reason_and_keeps_files(self) -> None:
        """S19: no reason → refused; with a reason → files kept, out-of-date note, CHANGELOG entry.

        @spec SPEC-003 S19
        """
        repo = project("system", self.tmp)
        refused = agentctl(repo, "scale", "set", "module", "--yes")
        self.assertEqual(refused.returncode, 2)
        self.assertIn("--reason", refused.stderr)
        res = agentctl(repo, "scale", "set", "module", "--reason", "改為個人使用", "--yes")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("依事實繼續生效的保護", res.stdout)
        for rel in ("SECURITY.md", "docs/architecture/GLOSSARY.md", "update.sh"):
            self.assertTrue((repo / rel).exists(), rel)
        self.assertIn("最後一次由 system 級檢查", (repo / "docs" / "architecture" / "GLOSSARY.md").read_text(encoding="utf-8"))
        logged = "".join(f.read_text(encoding="utf-8") for f in (repo / "changelog.d").glob("*.md"))
        self.assertIn("改為個人使用", logged, "recorded as a CHANGELOG fragment (SPEC-008 R2)")
        self.assertEqual(run(repo, ".agents/bin/security_check.py").returncode, 0)

    def test_s22_system_to_feature_with_release_tag(self) -> None:
        """S22: one command applies both steps; the version tag keeps update.sh required.

        @spec SPEC-003 S22
        """
        repo = project("system", self.tmp)
        run(repo, "git", "tag", "v1.0.0")
        dry = agentctl(repo, "scale", "set", "feature", "--reason", "只剩自己用")
        self.assertIn("system → module", dry.stdout)
        self.assertIn("module → feature", dry.stdout)
        self.assertIn("有版本標籤 v1.0.0", dry.stdout)
        res = agentctl(repo, "scale", "set", "feature", "--reason", "只剩自己用", "--yes")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        for rel in ("docs/architecture/ARCHITECTURE.md", "docs/specs/SPECS.md", "docs/ROADMAP.md"):
            self.assertIn("最後一次由 module 級檢查", (repo / rel).read_text(encoding="utf-8"), rel)
        self.assertEqual(len(sc.load_history(repo)), 1)
        self.assertEqual(agentctl(repo, "scale", "check").returncode, 0)
        (repo / "update.sh").unlink()
        broken = agentctl(repo, "scale", "check")
        self.assertEqual(broken.returncode, 1)
        self.assertIn("已有版本標籤", broken.stdout)

    def test_s24_in_progress_card_keeps_its_scale(self) -> None:
        """S24: the dry-run lists the card; afterwards finish still checks at the card's system level.

        @spec SPEC-003 S24
        """
        repo = project("system", self.tmp)
        made = agentctl(repo, "task", "create", "Big work", "--agent", "claude-code", "--scope", "system")
        self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
        dry = agentctl(repo, "scale", "set", "module", "--reason", "smaller")
        self.assertIn("TASK-001", dry.stdout)
        agentctl(repo, "scale", "set", "module", "--reason", "smaller", "--yes")
        level, carried = dod.carried_scale(repo, load(repo))
        self.assertEqual(level, "system")
        self.assertEqual(carried, ["TASK-001 (system)"])

    def test_raise_again_removes_out_of_date_notes(self) -> None:
        """R0.6 step 7: raising again clears the notes and records a new baseline."""
        repo = project("system", self.tmp)
        agentctl(repo, "scale", "set", "module", "--reason", "pause", "--yes")
        res = agentctl(repo, "scale", "set", "system", "--yes")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertNotIn(sc.STALE_PREFIX, (repo / "docs" / "architecture" / "GLOSSARY.md").read_text(encoding="utf-8"))
        self.assertEqual(sc.load_baseline(repo)["origin"], "upgrade")


class WorkScopeTest(TempCase):
    """R0.7: S25, S26, S27."""

    def test_quick_creates_a_feature_card_with_the_short_flow(self) -> None:
        """R-11: `agentctl quick` claims a feature card and prints the four steps; no SPEC or plan is created."""
        repo = project("system", self.tmp)
        res = agentctl(repo, "quick", "Fix date display", "--agent", "claude-code", "--paths", "src/scaleproj/services")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        card = json.loads(next((repo / ".agents" / "tasks").glob("TASK-001-*.json")).read_text(encoding="utf-8"))
        self.assertEqual((card["scope"], card["status"], card["paths"]), ("feature", "in_progress", ["src/scaleproj/services"]))
        for step in ("RED", "GREEN", "test --changed", "commit"):
            self.assertIn(step, res.stdout)
        self.assertEqual(sorted(p.name for p in (repo / "docs" / "specs").glob("0*.md")), [])
        self.assertEqual(sorted(p.name for p in (repo / "docs" / "plans").glob("0*.md")), ["001-kickoff.md"])  # only the kickoff plan every project starts with (SPEC-023)

    def test_s25_small_change_in_one_module_passes(self) -> None:
        """S25: a feature card that only changes one services module passes the scope check.

        @spec SPEC-003 S25
        """
        repo = project("system", self.tmp)
        agentctl(repo, "task", "create", "Fix date display", "--agent", "claude-code", "--scope", "feature")
        target = repo / "src" / "scaleproj" / "services" / "greeting.py"
        target.write_text(target.read_text(encoding="utf-8") + "\n# tweak\n", encoding="utf-8")
        res = agentctl(repo, "scale", "check")
        self.assertEqual(res.returncode, 0, res.stdout)

    def test_s26_under_reported_scope_is_caught(self) -> None:
        """S26: a feature card that changes a route and a data model must be re-scoped or explained.

        @spec SPEC-003 S26
        """
        repo = project("system", self.tmp)
        agentctl(repo, "task", "create", "Small fix", "--agent", "claude-code", "--scope", "feature")
        pkg = repo / "src" / "scaleproj"
        (pkg / "entrypoints" / "api_routes.py").write_text('"""Routes."""\n', encoding="utf-8")
        models = pkg / "domain" / "models.py"
        models.write_text(models.read_text(encoding="utf-8") + "\n# new field\n", encoding="utf-8")
        res = agentctl(repo, "scale", "check")
        self.assertEqual(res.returncode, 1)
        self.assertIn("需要 module", res.stdout)
        self.assertIn("agentctl task scope TASK-001", res.stdout)
        explained = agentctl(repo, "task", "scope", "TASK-001", "feature", "--reason", "rename only")
        self.assertEqual(explained.returncode, 0, explained.stderr)
        self.assertEqual(agentctl(repo, "scale", "check").returncode, 0)
        agentctl(repo, "task", "scope", "TASK-001", "module")
        self.assertEqual(agentctl(repo, "scale", "check").returncode, 0)

    def test_s27_scope_above_project_scale_hints_upgrade(self) -> None:
        """S27: a system card in a feature project is created, with the upgrade dry-run shown.

        @spec SPEC-003 S27
        """
        repo = project("feature", self.tmp)
        res = agentctl(repo, "task", "create", "Release pipeline", "--agent", "claude-code", "--scope", "system")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("可能該升級", res.stdout)
        self.assertIn("feature → system（dry-run）", res.stdout)
        card = json.loads(next((repo / ".agents" / "tasks").glob("TASK-001-*.json")).read_text(encoding="utf-8"))
        self.assertEqual((card["scope"], card["scale_at_create"]), ("system", "feature"))
        self.assertTrue(card["base_commit"])

    def test_classify_rules(self) -> None:
        """R0.7: system files, MCP tools and two modules raise the required scope."""
        config = {"project": {}, "architecture": {"source_roots": ["src/app"], "layers": ["entrypoints", "services", "domain", "config"]}}
        merged = project_config._deep_merge(project_config.DEFAULT_CONFIG, config)
        self.assertEqual(work_scope.required_scope(work_scope.classify(["src/app/services/a.py"], merged)), "feature")
        two = work_scope.classify(["src/app/services/a.py", "src/app/services/b.py"], merged)
        self.assertIn("模組", two)
        self.assertIn("MCP 工具", work_scope.classify(["src/app/entrypoints/mcp_server.py"], merged))
        self.assertEqual(work_scope.required_scope(work_scope.classify(["update.sh"], merged)), "system")


class TestRemovalTest(TempCase):
    """R0.6 table: S23 — tests only grow, at every scale."""

    def test_s23_deleting_a_test_needs_reason_and_refs(self) -> None:
        """S23: the commit is refused without `Reason:` and `Refs:`, accepted with both.

        @spec SPEC-003 S23
        """
        repo = project("feature", self.tmp)
        run(repo, "git", "config", "core.hooksPath", ".agents/hooks")
        run(repo, "git", "rm", "-q", "tests/test_greeting.py")
        blocked = run(repo, "git", "commit", "-q", "-m", "chore: drop greeting test")
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("RULE-TEST-022", blocked.stdout + blocked.stderr)
        ok = run(repo, "git", "commit", "-q", "-m", "chore: drop greeting test\n\nReason: feature removed\nRefs: ISSUE-001")
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)


class ToolsTest(TempCase):
    """R3.3–R3.5: update.sh, coverage gate, README facts, CI jobs, inventory, release notes."""

    def test_update_script_dry_run_and_dirty_tree(self) -> None:
        """R3.3: --dry-run lists every step; a real run stops on uncommitted changes."""
        repo = project("system", self.tmp)
        dry = run(repo, "bash", "update.sh", "--dry-run", "--branch")
        self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
        for step in ("1. 檢查工作目錄", "3. 備份 DATA_DIR", "4. 更新程式", "6. 資料遷移"):
            self.assertIn(step, dry.stdout)
        (repo / "scratch.txt").write_text("x", encoding="utf-8")
        real = run(repo, "bash", "update.sh", "--branch")
        self.assertEqual(real.returncode, 1)
        self.assertIn("未提交的修改", real.stdout)

    def test_coverage_gate(self) -> None:
        """R3.4: overall and per-module minimums."""
        report = {"totals": {"percent_covered": 82.0}, "files": {
            "src/app/services/a.py": {"summary": {"covered_lines": 9, "num_statements": 10}},
            "src/app/adapters/b.py": {"summary": {"covered_lines": 1, "num_statements": 10}},
        }}
        ok = coverage_gate.evaluate(report, {"coverage_min": 80, "coverage_modules": {"src/app/services": 85}})
        self.assertTrue(all(p for p, _m in ok))
        bad = coverage_gate.evaluate(report, {"coverage_min": 90, "coverage_modules": {"src/app/adapters": 50}})
        self.assertEqual([p for p, _m in bad], [False, False])

    def test_readme_facts(self) -> None:
        """R3.4 (F8): README numbers are compared with reality and fixed on request."""
        (self.tmp / "tests").mkdir()
        (self.tmp / "tests" / "test_x.py").write_text("def test_a():\n    pass\n\ndef test_b():\n    pass\n", encoding="utf-8")
        (self.tmp / "README.md").write_text("We have <!-- fact:tests -->1<!-- /fact --> tests.\n", encoding="utf-8")
        self.assertEqual(len(readme_facts.review(self.tmp, fix=False)), 1)
        self.assertEqual(readme_facts.review(self.tmp, fix=True), [])
        self.assertIn("-->2<!--", (self.tmp / "README.md").read_text(encoding="utf-8"))

    def test_ci_jobs_run_in_parallel(self) -> None:
        """R3.4: check and tests are separate jobs; Python tests run under coverage; e2e only when set."""
        settings = project_settings("ciproj", "python", [])
        text = build_ci_workflow(settings)
        self.assertIn("\n  check:\n", text)
        self.assertIn("\n  tests:\n", text)
        self.assertIn("coverage_gate.py", text)
        self.assertNotIn("\n  e2e:\n", text)
        self.assertIn("\n  e2e:\n", build_ci_workflow({**settings, "e2e": "uv run python -m unittest discover -s tests/e2e -t ."}))

    def test_feature_inventory_scan(self) -> None:
        """R3.5: routes, MCP tools and CLI commands are found."""
        src = self.tmp / "routes.py"
        src.write_text('@router.get("/api/items")\ndef items():\n    pass\n\n@mcp.tool()\ndef add_item():\n    pass\n'
                       'sub.add_parser("sync")\n', encoding="utf-8")
        rows = feature_inventory.scan_file(src, "src/app/entrypoints/routes.py")
        self.assertIn(("HTTP", "GET /api/items", "src/app/entrypoints/routes.py"), rows)
        self.assertIn(("MCP", "add_item", "src/app/entrypoints/routes.py"), rows)
        self.assertIn(("CLI", "sync", "src/app/entrypoints/routes.py"), rows)

    def test_tracker_keeps_backslashes(self) -> None:
        """ISSUE-008 follow-up: regex text such as `\\w` in --cause / --fix is written as-is, not parsed."""
        repo = project("feature", self.tmp)
        res = run(repo, ".agents/skills/adr-issue-tracker/scripts/tracker_cli.py", "--add-issue", "regex-note", "--title", "t",
                  "--cause", r"lookbehind (?<![\w.+\\-])", "--fix", r"use \d+", "--prevention", r"test \n case")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        text = next((repo / "docs" / "known-issues").glob("*-regex-note.md")).read_text(encoding="utf-8")
        self.assertIn(r"(?<![\w.+\\-])", text)
        self.assertIn(r"use \d+", text)
        self.assertIn(r"test \n case", text)

    def test_release_notes_section(self) -> None:
        """R3.5: the GitHub Release body is the CHANGELOG section of that version."""
        text = "# Changelog\n\n## [1.1.0] - 2026-12-15\n\n### Added\n- thing\n\n## [1.0.0] - 2026-12-01\n\n- old\n"
        self.assertEqual(release_tag.section_for(text, "1.1.0"), "### Added\n- thing")
        self.assertEqual(release_tag.section_for(text, "9.9.9"), "")


def tearDownModule() -> None:
    """Delete the scaffolded projects shared by the tests."""
    shutil.rmtree(CACHE_ROOT, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
