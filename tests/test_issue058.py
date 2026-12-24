#!/usr/bin/env python3
"""ISSUE-058: push consent granted by the calling shell (ALLOW_PUSH=1) never reaches the tests."""

from __future__ import annotations

import logging
import os
import subprocess
import sys
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
logger = logging.getLogger(__name__)


class ConsentIsolationTest(unittest.TestCase):
    """The tests package drops ALLOW_PUSH before any test runs."""

    def test_consent_is_not_inherited(self) -> None:
        """A suite started with ALLOW_PUSH=1 still sees no consent, and the consent test still passes."""
        self.assertNotIn("ALLOW_PUSH", os.environ)
        done = subprocess.run(
            [sys.executable, "-m", "unittest", "tests.test_framework_workflow.RulesAndSafetyTest.test_pre_push_blocks_without_permission"],
            cwd=TEMPLATE_ROOT, env={**os.environ, "ALLOW_PUSH": "1"}, capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
