#!/usr/bin/env python3
"""Regression tests for feedback from junior-project-hub (2026-12-01, 2026-12-03).

Each test names the feedback it covers: TypeScript function detection in code-review-guard,
personal-data scanning for public repos, and npm-only CLIs installed with pnpm.
"""

from __future__ import annotations

import logging
import sys
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "skills" / "code-review-guard" / "scripts"))

import review_guard  # noqa: E402
import secret_rules  # noqa: E402

logger = logging.getLogger(__name__)
CONFIG = {"architecture": {"env_access_layers": ["config"]},
          "quality": {"require_docstrings": True, "max_function_lines": 5, "hard_max_function_lines": 50,
                      "max_params": 4, "max_nesting": 3}}
HEADER = "/** @file Demo actions. */\n\n"


class TypeScriptDetectionTest(unittest.TestCase):
    """Feedback: guard missed undocumented TS exports with multi-line signatures, and mis-sized one-line arrows."""

    def test_multiline_signature_without_jsdoc_is_reported(self) -> None:
        """An exported function whose parameters span several lines still needs JSDoc."""
        src = HEADER + ("export function applyManagePhaseChecklist(\n  plan: Plan,\n  phase: string,\n): Plan {\n"
                        "  return plan;\n}\n")
        msgs = [i["msg"] for i in review_guard.audit_brace_file(src, "src/demoCollabActions.ts", None, CONFIG)]
        self.assertTrue(any("applyManagePhaseChecklist" in m and "JSDoc" in m for m in msgs), msgs)

    def test_multiline_signature_counts_every_parameter(self) -> None:
        """JSDoc with one @param for a two-parameter multi-line signature is reported as incomplete."""
        src = HEADER + ("/**\n * Apply.\n * @param plan The plan.\n */\nexport const apply = (\n  plan: Plan,\n  phase: string,\n)"
                        ": Plan => {\n  return plan;\n};\n")
        msgs = [i["msg"] for i in review_guard.audit_brace_file(src, "src/a.ts", None, CONFIG)]
        self.assertTrue(any("2 個參數" in m for m in msgs), msgs)

    def test_one_line_arrow_is_not_measured_into_the_next_function(self) -> None:
        """A one-line arrow without braces is one line long; the next function is measured on its own."""
        doc = "/**\n * Doc.\n * @param x Value.\n * @returns Value.\n */\n"
        src = HEADER + doc + "export const id = (x: number): number => x;\n\n" + doc + (
            "export function slow(x: number): number {\n  const a = x;\n  const b = a;\n  return b;\n}\n")
        msgs = [i["msg"] for i in review_guard.audit_brace_file(src, "src/b.ts", None, CONFIG)]
        self.assertFalse(any("`id`" in m and "[Size]" in m for m in msgs), msgs)


class PersonalDataTest(unittest.TestCase):
    """Feedback: public repos need personal-data scanning; fake data should use example.edu."""

    def test_example_edu_is_a_safe_domain(self) -> None:
        """Seed and test data under example.edu is not reported."""
        self.assertEqual(secret_rules.pii_findings('{"email": "s01@example.edu"}'), [])
        self.assertTrue(secret_rules.pii_findings('{"email": "wang.da' + '@gmail.com"}'))

    def test_gitleaks_allows_example_edu(self) -> None:
        """The gitleaks base config allows example.edu like the fallback rules do."""
        text = (TEMPLATE_ROOT / ".agents" / "lib" / "gitleaks-base.toml").read_text(encoding="utf-8")
        self.assertIn("example\\.(?:com|org|net|edu)", text)

    def test_project_specific_patterns_are_documented(self) -> None:
        """How to add a student-number rule for one project is written down."""
        text = (TEMPLATE_ROOT / "docs" / "standards" / "security" / "day_one.md").read_text(encoding="utf-8")
        self.assertIn("學號", text)
        self.assertIn(".gitleaks.toml", text)


class NpmOnlyCliTest(unittest.TestCase):
    """Feedback: CLIs without a PyPI release (Supabase, clasp) are installed with pnpm, not uv."""

    def test_rule_is_written(self) -> None:
        """The environment standard says how to install and run npm-only CLIs."""
        text = (TEMPLATE_ROOT / "docs" / "standards" / "ENVIRONMENT_AND_DEPENDENCIES.md").read_text(encoding="utf-8")
        self.assertIn("pnpm add -D", text)
        self.assertIn("pnpm exec", text)
        self.assertIn("PyPI", text)


if __name__ == "__main__":
    unittest.main()
