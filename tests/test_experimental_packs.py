#!/usr/bin/env python3
"""ADR-021: go, rust, gas and mobile stay available as experimental: each can still be created, with a warning."""

from __future__ import annotations

import logging
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))

from project_template.packs.stack_config import EXPERIMENTAL, experimental_parts  # noqa: E402
from project_template.services import template_service as ts  # noqa: E402
from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)
ENV = {"TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1"}


class ExperimentalPackTest(unittest.TestCase):
    """One creation test per experimental module; no further feature tests (ADR-021)."""

    def test_each_experimental_stack_is_created_with_a_warning(self) -> None:
        """go, rust, gas and mobile scaffold a project with its lock file and log the experimental warning."""
        for stack in EXPERIMENTAL:
            with self.subTest(stack=stack), tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, ENV):
                target = Path(tmp) / f"exp-{stack}"
                with self.assertLogs("project_template.services.scaffold", level="WARNING") as logs:
                    scaffold_project(target, f"exp-{stack}", stack=stack, init_git_repo=False)
                self.assertTrue((target / ".agents" / "framework.lock").is_file())
                self.assertTrue(any("ADR-021" in line and stack in line for line in logs.output), logs.output)

    def test_parts_and_page_options(self) -> None:
        """Aliases and add-ons are recognised; the page and MCP options list them as experimental."""
        self.assertEqual(experimental_parts("all"), ["gas"])
        self.assertEqual(experimental_parts("python", ["mobile", "api"]), ["mobile"])
        self.assertEqual(experimental_parts("python", ["api"]), [])
        self.assertEqual(ts.info()["experimental"], list(EXPERIMENTAL))


if __name__ == "__main__":
    unittest.main()
