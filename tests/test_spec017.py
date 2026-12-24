#!/usr/bin/env python3
"""SPEC-017: framework messages come from one catalog in zh-TW or en (ROADMAP R-10, phase 1)."""
from __future__ import annotations

import logging
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))

import messages  # noqa: E402

logger = logging.getLogger(__name__)
CJK_PRINT = re.compile(r"print\(.*[\u4e00-\u9fff]")
FRAMEWORK_DIRS = (".agents/bin", ".agents/lib", ".agents/skills")
# R6: lines with Chinese text inside print(...) in framework code. Lower it when a batch moves to messages.t().
CJK_PRINT_CEILING = 0


def cjk_print_lines() -> int:
    """Count framework source lines that print Chinese text directly.

    Returns:
        The number of lines.
    """
    total = 0
    for folder in FRAMEWORK_DIRS:
        for path in (TEMPLATE_ROOT / folder).rglob("*.py"):
            if "__pycache__" not in path.parts and path.name != "messages.py":
                total += sum(1 for line in path.read_text(encoding="utf-8").splitlines() if CJK_PRINT.search(line))
    return total


class MessagesTest(unittest.TestCase):
    """R1–R4."""

    def setUp(self) -> None:
        """Forget the cached language between tests."""
        messages.language.cache_clear()
        self.addCleanup(messages.language.cache_clear)

    def test_english(self) -> None:
        """@spec SPEC-017 S1: AGENTCTL_LANG=en gives English, also for agentctl's unknown command."""
        with mock.patch.dict(os.environ, {"AGENTCTL_LANG": "en"}):
            self.assertEqual(messages.t("check.summary_ok", count=13), "✅ All passed (13 checks; tests not included: run `agentctl test` before reporting done)")
            res = subprocess.run([sys.executable, "scripts/agentctl.py", "no-such-command"], cwd=TEMPLATE_ROOT,
                                 capture_output=True, text=True, check=False, env={**os.environ, "AGENTCTL_LANG": "en"})
        self.assertIn("Unknown sub-command: no-such-command", res.stderr)

    def test_default_and_project_setting(self) -> None:
        """@spec SPEC-017 S2: [project] language = "en" is read; without any setting the text is the old Chinese."""
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("AGENTCTL_LANG", None)
            root = Path(tmp)
            (root / ".agents").mkdir()
            (root / ".agents" / "project.toml").write_text('[project]\nname = "x"\nlanguage = "en"\n', encoding="utf-8")
            self.assertEqual(messages.language(root), "en")
            (root / ".agents" / "project.toml").write_text('[project]\nname = "x"\n', encoding="utf-8")
            messages.language.cache_clear()
            self.assertEqual(messages.language(root), "zh-TW")
            self.assertEqual(messages.t("check.summary_ok", root=root, count=13), "✅ 全部通過（13 項檢查；不含測試，回報完成前另跑 `agentctl test`）")
            (root / ".agents" / "project.toml").write_text('[project]\nlanguage = "fr"\n', encoding="utf-8")
            messages.language.cache_clear()
            self.assertEqual(messages.language(root), "zh-TW", "an unknown language falls back to zh-TW")

    def test_fallback_and_unknown_key(self) -> None:
        """@spec SPEC-017 S3: a message missing in English falls back to Chinese; an unknown key returns itself."""
        catalog = {"zh-TW": {"demo.only_zh": "只有中文 {n}"}, "en": {}}
        with mock.patch.dict(os.environ, {"AGENTCTL_LANG": "en"}), mock.patch.object(messages, "CATALOG", catalog):
            self.assertEqual(messages.t("demo.only_zh", n=1), "只有中文 1")
            self.assertEqual(messages.t("demo.missing"), "demo.missing")

    def test_catalog_complete(self) -> None:
        """@spec SPEC-017 S4: every key exists in both languages with the same placeholders."""
        zh, en = messages.CATALOG["zh-TW"], messages.CATALOG["en"]
        self.assertEqual(sorted(zh), sorted(en))
        fields = re.compile(r"\{(\w+)\}")
        for key in zh:
            self.assertEqual(sorted(fields.findall(zh[key])), sorted(fields.findall(en[key])), key)


class SettingTest(unittest.TestCase):
    """R7."""

    def test_new_projects_and_defaults_have_the_setting(self) -> None:
        """New projects' project.toml and the configuration defaults carry `[project] language = "zh-TW"`."""
        sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
        import project_config

        from project_template.services.scaffold import scaffold_project

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "lang"
            with mock.patch.dict(os.environ, {"TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1"}):
                scaffold_project(root, "lang", stack="python", init_git_repo=False)
            self.assertEqual(project_config.load_config(root)["project"]["language"], "zh-TW")
            self.assertIn('language = "zh-TW"', (root / ".agents" / "project.toml").read_text(encoding="utf-8"))
        self.assertEqual(project_config.DEFAULT_CONFIG["project"]["language"], "zh-TW")


class CeilingTest(unittest.TestCase):
    """R6."""

    def test_hardcoded_chinese_prints_only_go_down(self) -> None:
        """@spec SPEC-017 S5: framework code does not print more hard-coded Chinese text than the ceiling."""
        count = cjk_print_lines()
        self.assertLessEqual(count, CJK_PRINT_CEILING, f"{count} 行直接印中文（上限 {CJK_PRINT_CEILING}）：新訊息改用 messages.t()")


if __name__ == "__main__":
    unittest.main()
