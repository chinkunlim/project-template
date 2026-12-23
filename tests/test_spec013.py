#!/usr/bin/env python3
"""SPEC-013: old projects upgrade without failing on retired files, an old AGENTS.md or their own findings."""

from __future__ import annotations

import json
import logging
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import agents_md  # noqa: E402
import framework_install  # noqa: E402
import update_framework  # noqa: E402

from project_template.config import framework  # noqa: E402
from project_template.services import update_all  # noqa: E402
from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)
RETIRED = "docs/standards/ARCHITECTURE_RULES.md"


def old_agents_md(name: str = "demo", description: str = "舊專案的說明") -> str:
    """An AGENTS.md in the v3.6 format: numbered rules, docs map, skills and tree blocks, over 4000 characters.

    Args:
        name: Project name in the title.
        description: The description line.

    Returns:
        Markdown text.
    """
    rules = "\n".join(f"{n}. **舊規則 {n}**：" + "這是 v3.6 的長版核心規則說明。" * 12 for n in range(1, 17))
    return (f"# AGENTS.md — {name}\n\n> {description}\n>\n> 本檔是唯一規則來源。\n\n<!-- RULES_START -->\n"
            f"## 1. 使用者說什麼 → 執行什麼\n\n| 使用者說 | 執行 |\n|---|---|\n| 「開工」 | `agentctl status` |\n\n"
            f"## 2. 核心規則（必須遵守）\n\n{rules}\n<!-- RULES_END -->\n\n## 2.5 Agent 分工（選填）\n\n| Agent | 負責 |\n|---|---|\n\n"
            "## 3. 文件放哪裡（Docs Map）\n\n說明。\n\n## 6. 目錄結構摘要\n\n<!-- TREE_START -->\n```text\ndemo/\n```\n<!-- TREE_END -->\n")


def write_lock_entry(root: Path, rel: str, version: str | None = None) -> None:
    """Record a file's current hash (and optionally the framework version) in the project's framework.lock.

    Args:
        root: Project root.
        rel: Repo-relative file path.
        version: Framework version to write, or None to keep it.
    """
    lock_path = root / framework_install.LOCK_RELATIVE_PATH
    data = json.loads(lock_path.read_text(encoding="utf-8"))
    data["files"][rel] = framework_install.sha256_of(root / rel)
    if version:
        data["framework_version"] = version
    lock_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class RetireFilesTest(unittest.TestCase):
    """R1: framework files the template removed are deleted when untouched, archived when edited."""

    def make(self, tmp: str, edited: bool) -> tuple[Path, dict[str, str]]:
        """A project with one retired framework file recorded in the lock.

        Args:
            tmp: Temporary folder.
            edited: Change the file after recording its hash.

        Returns:
            Project root and the lock's file hashes.
        """
        root = Path(tmp)
        path = root / RETIRED
        path.parent.mkdir(parents=True)
        path.write_text("# old rules\n", encoding="utf-8")
        lock = {RETIRED: framework_install.sha256_of(path)}
        if edited:
            path.write_text("# old rules\nproject note\n", encoding="utf-8")
        return root, lock

    def test_untouched_file_is_deleted(self) -> None:
        """@spec SPEC-013 S1: same hash as installed -> deleted, with a message."""
        with tempfile.TemporaryDirectory() as tmp:
            root, lock = self.make(tmp, edited=False)
            messages = update_framework.retire_files(root, lock, [RETIRED], framework_install.sha256_of, dry_run=False)
            self.assertFalse((root / RETIRED).exists())
            self.assertFalse((root / ".agents" / "retired" / RETIRED).exists())
            self.assertTrue(any("ARCHITECTURE_RULES.md" in m and "已移除" in m for m in messages), messages)

    def test_edited_file_is_archived_and_dry_run_changes_nothing(self) -> None:
        """@spec SPEC-013 S2: an edited file moves to .agents/retired/ unchanged; --dry-run only describes."""
        with tempfile.TemporaryDirectory() as tmp:
            root, lock = self.make(tmp, edited=True)
            preview = update_framework.retire_files(root, lock, [RETIRED], framework_install.sha256_of, dry_run=True)
            self.assertTrue((root / RETIRED).exists(), "dry run keeps the file")
            self.assertTrue(any("會封存" in m for m in preview), preview)
            update_framework.retire_files(root, lock, [RETIRED], framework_install.sha256_of, dry_run=False)
            archived = root / ".agents" / "retired" / RETIRED
            self.assertFalse((root / RETIRED).exists())
            self.assertEqual(archived.read_text(encoding="utf-8"), "# old rules\nproject note\n")
        with tempfile.TemporaryDirectory() as tmp:
            root, lock = self.make(tmp, edited=False)
            preview = update_framework.retire_files(root, lock, [RETIRED], framework_install.sha256_of, dry_run=True)
            self.assertTrue((root / RETIRED).exists())
            self.assertTrue(any("會移除" in m for m in preview), preview)


class MigrateAgentsMdTest(unittest.TestCase):
    """R2: an AGENTS.md in the old format is archived and rewritten in the new format."""

    def project(self, tmp: str, text: str) -> Path:
        """A minimal project with an AGENTS.md and a project.toml.

        Args:
            tmp: Temporary folder.
            text: AGENTS.md content.

        Returns:
            Project root.
        """
        root = Path(tmp)
        (root / ".agents").mkdir()
        (root / ".agents" / "project.toml").write_text(
            '[project]\nname = "demo"\ndescription = "toml 說明"\nstack = "python"\naddons = ["api"]\n', encoding="utf-8")
        (root / "AGENTS.md").write_text(text, encoding="utf-8")
        return root

    def test_old_format_is_replaced_and_archived(self) -> None:
        """@spec SPEC-013 S3: new rules, kept name and description, under 4000 characters, old file archived, extra sections listed."""
        with tempfile.TemporaryDirectory() as tmp:
            old = old_agents_md()
            root = self.project(tmp, old)
            messages = update_framework.migrate_agents_md(root, TEMPLATE_ROOT, "3.6.0", dry_run=False)
            new = (root / "AGENTS.md").read_text(encoding="utf-8")
            for n in range(1, 17):
                self.assertIn(f"**RULE-CORE-{n:03d}**", new)
            self.assertIn("# AGENTS.md — demo", new)
            self.assertIn("> 舊專案的說明", new)
            self.assertLessEqual(len(new), 4000)
            self.assertEqual((root / ".agents" / "retired" / "AGENTS.v3.6.0.md").read_text(encoding="utf-8"), old)
            text = "\n".join(messages)
            self.assertIn("2.5 Agent 分工", text)
            self.assertIn("PROJECT_RULES.md", text)

    def test_link_only_to_files_the_project_has(self) -> None:
        """@spec SPEC-013 S3: an api project without docs/INTEGRATIONS.md gets no link to it (ISSUE-038); with the file it does."""
        with tempfile.TemporaryDirectory() as tmp:
            root = self.project(tmp, old_agents_md())
            update_framework.migrate_agents_md(root, TEMPLATE_ROOT, "3.6.0", dry_run=False)
            self.assertNotIn("INTEGRATIONS.md", (root / "AGENTS.md").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            root = self.project(tmp, old_agents_md())
            (root / "docs").mkdir()
            (root / "docs" / "INTEGRATIONS.md").write_text("# 整合\n", encoding="utf-8")
            update_framework.migrate_agents_md(root, TEMPLATE_ROOT, "3.6.0", dry_run=False)
            self.assertIn("docs/INTEGRATIONS.md", (root / "AGENTS.md").read_text(encoding="utf-8"))

    def test_dry_run_and_new_format_leave_the_file(self) -> None:
        """@spec SPEC-013 S4: an AGENTS.md that already has RULE-CORE ids is not touched; a dry run touches nothing."""
        with tempfile.TemporaryDirectory() as tmp:
            current = agents_md.build_agents_md("demo", "已是新格式", ["python"]) + "\n## 專案自己加的段落\n"
            root = self.project(tmp, current)
            self.assertEqual(update_framework.migrate_agents_md(root, TEMPLATE_ROOT, "3.12.0", dry_run=False), [])
            self.assertEqual((root / "AGENTS.md").read_text(encoding="utf-8"), current)
        with tempfile.TemporaryDirectory() as tmp:
            root = self.project(tmp, old_agents_md())
            messages = update_framework.migrate_agents_md(root, TEMPLATE_ROOT, "3.6.0", dry_run=True)
            self.assertEqual((root / "AGENTS.md").read_text(encoding="utf-8"), old_agents_md())
            self.assertFalse((root / ".agents" / "retired").exists())
            self.assertTrue(any("會" in m for m in messages), messages)

    def test_one_template_for_new_projects_and_updates(self) -> None:
        """@spec SPEC-013 S5: the generator and the updater render the same AGENTS.md."""
        for langs in (["python"], ["python", "api", "mobile"], ["node", "web"]):
            self.assertEqual(framework.build_agents_md("demo", "說明", langs), agents_md.build_agents_md("demo", "說明", langs))
        self.assertNotIn("AGENTS_TEMPLATE", (TEMPLATE_ROOT / "src" / "project_template" / "packs" / "project_docs.py").read_text(encoding="utf-8"))
        self.assertTrue(agents_md.is_old_format(old_agents_md()))
        self.assertFalse(agents_md.is_old_format(agents_md.build_agents_md("demo", "說明", ["python"])))


def gate(name: str, ok: bool, reason: str = "原因") -> dict:
    """One gate of `agentctl check --json`.

    Args:
        name: Gate name.
        ok: Whether it passed.
        reason: First output line after the gate title.

    Returns:
        Gate dict.
    """
    return {"name": name, "returncode": 0 if ok else 1, "output": "" if ok else f"❌ {name}\n{reason}\nmore"}


class SplitFailuresTest(unittest.TestCase):
    """R5: failed checks are split into the project's own code and everything else."""

    def test_split(self) -> None:
        """Project-code gates go left with their first reason line; other gates right; unreadable output is a failure."""
        data = {"passed": False, "gates": [gate("graph", False, "逆向依賴：a -> b"), gate("imports", False, "未宣告的依賴：\n  - yaml"), gate("tree", True),
                                           gate("docs lint", False, "AGENTS.md 超過 4000 字")]}
        own, other = update_all.split_failures(json.dumps(data))
        self.assertEqual(own, ["graph：逆向依賴：a -> b", "imports：未宣告的依賴：- yaml"], "a line ending with a colon takes the next one")
        self.assertEqual(other, ["docs lint：AGENTS.md 超過 4000 字"])
        self.assertEqual(update_all.split_failures("not json")[1][0].split("：")[0], "check")
        self.assertEqual(update_all.roadmap_title("9.9.9", ["lint：a | b"]), "更新到 v9.9.9 後 agentctl check 未通過（專案自己的程式）：lint：a \\| b")


    def test_reason_skips_banners_and_prefers_the_worst(self) -> None:
        """@spec SPEC-013 S6: code-review-guard's banner is skipped; the most severe finding is shown with the count (ISSUE-039)."""
        output = ("❌ code-review-guard\n" + "=" * 64 + "\n🛡️  Code Review Guard\n" + "=" * 64
                  + "\n  ⚠️ [IMPORTANT] a.py:L1 ➔ [Size] 檔案太長\n  🚨 [CRITICAL] b.py:L9 ➔ [Except] 空的 except\n  ⚠️ [IMPORTANT] c.py:L3 ➔ [Size] 函式太長\n")
        own, _other = update_all.split_failures(json.dumps({"gates": [{"name": "code-review-guard", "returncode": 1, "output": output}]}))
        self.assertEqual(own, ["code-review-guard：🚨 [CRITICAL] b.py:L9 ➔ [Except] 空的 except（共 3 項）"])


def completed(code: int = 0, out: str = "") -> subprocess.CompletedProcess[str]:
    """A finished process for mocks.

    Args:
        code: Return code.
        out: Standard output.

    Returns:
        The completed process.
    """
    return subprocess.CompletedProcess([], code, out, "")


class ApplyTest(unittest.TestCase):
    """R5, R6: what `update_all --apply` does with the check result."""

    def run_apply(self, check_json: dict | str, conflicts: tuple[list[str], list[str]] = ([], [])) -> tuple[str, list[tuple[str, ...]], Path]:
        """Apply an update to a fake project whose plain check fails and whose JSON check returns `check_json`.

        Args:
            check_json: Parsed check result, or raw text.
            conflicts: Files the preview listed as conflicts, and those still left as `<file>.template` after the update.

        Returns:
            Status, the agentctl calls made, and the project root (inside a temporary folder that is removed afterwards).
        """
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name) / "demo"
        templates = root / ".agents" / "lib" / "scale_templates"
        templates.mkdir(parents=True)
        (templates / "ROADMAP.md").write_text("# ROADMAP — {name}\n\n| 編號 | 類別 | 項目 | 狀態 | 來源 | 備註 |\n|---|---|---|---|---|---|\n", encoding="utf-8")
        calls: list[tuple[str, ...]] = []
        raw = check_json if isinstance(check_json, str) else json.dumps(check_json)

        def fake_agentctl(project: Path, *args: str) -> subprocess.CompletedProcess[str]:
            calls.append(args)
            if args[:1] == ("check",):
                return completed(1, raw if "--json" in args else "❌")
            if args[:2] == ("roadmap", "add"):
                return completed(0, "✅ 已加入 ROADMAP：R-07")
            return completed()

        plan = update_all.ProjectPlan(root, "3.6.0", "3.13.2")
        plan.files["conflict"] = list(conflicts[0])
        for rel in conflicts[1]:
            (root / f"{rel}.template").parent.mkdir(parents=True, exist_ok=True)
            (root / f"{rel}.template").write_text("template copy\n", encoding="utf-8")
        with mock.patch.object(update_all, "update_framework", return_value=completed()), \
                mock.patch.object(update_all, "agentctl", side_effect=fake_agentctl):
            status = update_all.apply(plan, commit=True)
        return status, calls, root

    def test_project_findings_are_committed_with_a_roadmap_item(self) -> None:
        """@spec SPEC-013 S6: only graph and imports fail -> ROADMAP item (file created from the template), then commit."""
        status, calls, root = self.run_apply({"passed": False, "gates": [gate("graph", False), gate("imports", False), gate("docs lint", True)]})
        self.assertIn("專案程式有 2 項檢查待修（ROADMAP R-07）", status)
        self.assertTrue(status.startswith("✅"), status)
        names = [c[:2] for c in calls]
        self.assertLess(names.index(("roadmap", "add")), names.index(("commit", "--agent")), "the item goes into the same commit")
        roadmap_call = next(c for c in calls if c[:2] == ("roadmap", "add"))
        self.assertIn("v3.13.2", roadmap_call[3])
        self.assertIn("graph", roadmap_call[3])
        self.assertIn("# ROADMAP — demo", (root / "docs" / "ROADMAP.md").read_text(encoding="utf-8"))

    def test_framework_failures_are_not_committed(self) -> None:
        """@spec SPEC-013 S7: a docs lint failure, or output that is not JSON, leaves the update uncommitted."""
        status, calls, _root = self.run_apply({"passed": False, "gates": [gate("graph", False), gate("docs lint", False)]})
        self.assertTrue(status.startswith("⚠️"), status)
        self.assertIn("docs lint", status)
        self.assertFalse(any(c[:1] == ("commit",) for c in calls))
        status, calls, _root = self.run_apply("Traceback (most recent call last)")
        self.assertIn("check", status)
        self.assertFalse(any(c[:1] == ("commit",) for c in calls))


    def test_auto_merged_conflicts_are_committed(self) -> None:
        """ISSUE-048: conflicts the update merged by itself (no *.template left) do not block the commit."""
        ok = {"passed": False, "gates": [gate("graph", False)]}
        status, calls, _root = self.run_apply(ok, (["a.json", ".graphifyignore"], []))
        self.assertTrue(status.startswith("✅"), status)
        self.assertTrue(any(c[:1] == ("commit",) for c in calls))
        status, calls, _root = self.run_apply(ok, (["a.json", ".graphifyignore"], [".graphifyignore"]))
        self.assertIn("1 個衝突待合併", status)
        self.assertIn(".graphifyignore", status)
        self.assertFalse(any(c[:1] == ("commit",) for c in calls))


class RecordFindingsTest(unittest.TestCase):
    """R5: a repeat update does not pile up ROADMAP items for the same findings (ISSUE-041)."""

    def record(self, status: str, findings: list[str]) -> tuple[str, list[tuple[str, ...]]]:
        """Record findings in a project whose ROADMAP already has an update_all item from v9.9.8.

        Args:
            status: Status of the existing item.
            findings: Findings of the new update.

        Returns:
            The returned R-NN and the agentctl calls made.
        """
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "docs").mkdir()
        old = update_all.roadmap_title("9.9.8", ["graph：a -> b"])
        (root / "docs" / "ROADMAP.md").write_text(
            "| 編號 | 類別 | 項目 | 狀態 | 來源 | 備註 |\n|---|---|---|---|---|---|\n"
            f"| R-01 | 維運 | {old} | {status} | update_all v9.9.8 | |\n", encoding="utf-8")
        calls: list[tuple[str, ...]] = []

        def fake_agentctl(project: Path, *args: str) -> subprocess.CompletedProcess[str]:
            calls.append(args)
            return completed(0, "✅ 已加入 ROADMAP：R-02" if args[:2] == ("roadmap", "add") else "")

        with mock.patch.object(update_all, "agentctl", side_effect=fake_agentctl):
            item = update_all.record_findings(root, "9.9.9", findings)
        return item, calls

    def test_same_findings_keep_the_open_item(self) -> None:
        """An open item listing the same findings is reused; nothing is added."""
        item, calls = self.record("待辦", ["graph：a -> b"])
        self.assertEqual(item, "R-01")
        self.assertEqual(calls, [])

    def test_new_findings_supersede_the_open_item(self) -> None:
        """Different findings add a new item and mark the open one superseded by it."""
        item, calls = self.record("進行中", ["graph：c -> d"])
        self.assertEqual(item, "R-02")
        self.assertEqual(calls[0][:2], ("roadmap", "add"))
        self.assertEqual(calls[1], ("roadmap", "set", "R-01", "被取代", "--note", "被 R-02 取代（update_all v9.9.9）"))

    def test_finished_items_are_left_alone(self) -> None:
        """A finished item does not count: the same findings returning get a new item."""
        item, calls = self.record("完成", ["graph：a -> b"])
        self.assertEqual(item, "R-02")
        self.assertEqual(len(calls), 1)


class OldProjectUpgradeTest(unittest.TestCase):
    """S8: a project carrying v3.6 leftovers passes docs lint after the update."""

    def test_old_project_passes_docs_lint_after_update(self) -> None:
        """@spec SPEC-013 S8: old AGENTS.md + a retired standards file in the lock -> after the update docs lint passes."""
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "oldproj"
            scaffold_project(target, "oldproj", stack="python", init_git_repo=False)
            (target / "AGENTS.md").write_text(old_agents_md("oldproj"), encoding="utf-8")
            (target / RETIRED).write_text("# ARCHITECTURE_RULES\n\n舊規範。\n", encoding="utf-8")
            write_lock_entry(target, RETIRED, version="3.6.0")
            res = subprocess.run([sys.executable, str(TEMPLATE_ROOT / ".agents" / "bin" / "update_framework.py"),
                                  "--from", str(TEMPLATE_ROOT), "--project", str(target)], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertFalse((target / RETIRED).exists())
            self.assertTrue((target / ".agents" / "retired" / "AGENTS.v3.6.0.md").exists())
            lint = subprocess.run([sys.executable, ".agents/bin/docs_tool.py", "lint"], cwd=target, capture_output=True, text=True, check=False)
            self.assertEqual(lint.returncode, 0, lint.stdout + lint.stderr)


if __name__ == "__main__":
    unittest.main()
