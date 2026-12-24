#!/usr/bin/env python3
"""Status words are accepted in any case for ADRs, specs and issues (third review, developer experience)."""

from __future__ import annotations

import logging
import sys
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import state_cmd  # noqa: E402

logger = logging.getLogger(__name__)


class StatusWordTest(unittest.TestCase):
    """One vocabulary, any case."""

    def test_adr_and_spec_words_any_case(self) -> None:
        """accepted / ACCEPTED / Superseded by … become the canonical spelling; unknown words still fail."""
        self.assertEqual(state_cmd.status_value("adr", "accepted"), "Accepted")
        self.assertEqual(state_cmd.status_value("adr", "superseded by ADR-013"), "Superseded by ADR-013")
        self.assertEqual(state_cmd.status_value("spec", "IMPLEMENTED"), "Implemented")
        with self.assertRaises(state_cmd.StateError):
            state_cmd.status_value("adr", "done")

    def test_issue_words_any_case(self) -> None:
        """Resolved / OPEN work like resolved / open."""
        self.assertEqual(state_cmd.status_value("issue", "Resolved"), state_cmd.status_value("issue", "resolved"))
        self.assertEqual(state_cmd.status_value("issue", "OPEN"), state_cmd.status_value("issue", "open"))


class DefaultTitleTest(unittest.TestCase):
    """New records never get the placeholder title."""

    def test_title_from_symptom_or_slug(self) -> None:
        """The first clause of --symptom, else the slug in words."""
        self.assertEqual(state_cmd.default_title("x", "快取過期，導致重抓"), "快取過期")
        self.assertEqual(state_cmd.default_title("cache-expiry", ""), "cache expiry")


if __name__ == "__main__":
    unittest.main()
