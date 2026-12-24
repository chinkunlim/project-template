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


if __name__ == "__main__":
    unittest.main()
