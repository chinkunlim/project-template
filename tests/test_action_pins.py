#!/usr/bin/env python3
"""A framework update moves the template's GitHub actions in a project's workflows to the pinned versions (TASK-030)."""

from __future__ import annotations

import logging
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))

import action_pins  # noqa: E402

logger = logging.getLogger(__name__)
CHECKOUT_SHA, CHECKOUT_TAG = action_pins.template_pins(TEMPLATE_ROOT)["actions/checkout"]
UV_SHA, UV_TAG = action_pins.template_pins(TEMPLATE_ROOT)["astral-sh/setup-uv"]
WORKFLOW = """jobs:
  check:
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86  # v5 — uv installs the Python from .python-version
        with:
          enable-cache: true
      - uses: actions/deploy-pages@v4
"""


class ActionPinsTest(unittest.TestCase):
    """Only actions the template pins are changed; the project's own actions are listed, not touched."""

    def setUp(self) -> None:
        """Write a project workflow with old action versions."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.ci = self.root / ".github" / "workflows" / "ci.yml"
        self.ci.parent.mkdir(parents=True)
        self.ci.write_text(WORKFLOW, encoding="utf-8")

    def tearDown(self) -> None:
        """Remove the project."""
        self.tmp.cleanup()

    def test_template_pins_are_read(self) -> None:
        """The pins come from the template's stack_files.py (40-character SHAs)."""
        pins = action_pins.template_pins(TEMPLATE_ROOT)
        self.assertIn("actions/setup-node", pins)
        self.assertTrue(all(len(sha) == 40 for sha, _ in pins.values()))

    def test_preview_then_apply(self) -> None:
        """Preview changes nothing; applying pins checkout and setup-uv, keeps comments and leaves deploy-pages."""
        messages = action_pins.refresh(self.root, TEMPLATE_ROOT, dry_run=True)
        self.assertEqual(self.ci.read_text(encoding="utf-8"), WORKFLOW)
        self.assertTrue(any("actions/checkout" in m and CHECKOUT_TAG in m for m in messages), messages)
        self.assertTrue(any("actions/deploy-pages" in m for m in messages), "the project's own action is listed")
        action_pins.refresh(self.root, TEMPLATE_ROOT, dry_run=False)
        text = self.ci.read_text(encoding="utf-8")
        self.assertIn(f"uses: actions/checkout@{CHECKOUT_SHA}  # {CHECKOUT_TAG}\n", text)
        self.assertIn(f"uses: astral-sh/setup-uv@{UV_SHA}  # {UV_TAG}; uv installs the Python from .python-version\n", text)
        self.assertIn("uses: actions/deploy-pages@v4\n", text)
        self.assertIn("          enable-cache: true\n", text)
        self.assertEqual([m for m in action_pins.refresh(self.root, TEMPLATE_ROOT, dry_run=True) if "→" in m], [],
                         "a second run has nothing to change")

    def test_no_workflows(self) -> None:
        """A project without .github/workflows gets no messages."""
        self.ci.unlink()
        self.assertEqual(action_pins.refresh(self.root, TEMPLATE_ROOT, dry_run=False), [])


if __name__ == "__main__":
    unittest.main()
