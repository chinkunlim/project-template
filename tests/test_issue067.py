#!/usr/bin/env python3
"""ISSUE-067: every redact() masks the same secrets — AWS keys, Bearer tokens, URL passwords and e-mail too."""

from __future__ import annotations

import importlib.util
import logging
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))

import fw_log  # noqa: E402
import redaction  # noqa: E402
import transcripts  # noqa: E402

from project_template.adapters.storage import run_status  # noqa: E402
from project_template.config import logging_setup  # noqa: E402
from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)

SAMPLES = {
    "github": "token " + "ghp_" + "A" * 36,
    "aws": "key " + "AKIA" + "ABCDEFGHIJKLMNOP",
    "anthropic": "sk-" + "ant-api03-" + "x" * 40,
    "assigned": "password=" + "hunter2xyz",
    "bearer": "Authorization: Bearer " + "abc.def." + "g" * 20,
    "url": "https://user:" + "pa55word" + "@host.example/x",
    "email": "mail a.b@example.com",
}
SECRETS = {"github": "ghp_", "aws": "AKIA", "anthropic": "ant-api03", "assigned": "hunter2", "bearer": "ggggg",
           "url": "pa55word", "email": "a.b@example.com"}


class RedactTest(unittest.TestCase):
    """The framework and template copies all use the shared rules."""

    def check(self, name: str, fn) -> None:  # noqa: ANN001 - any redact callable
        """Every sample's secret part is gone.

        Args:
            name: Which implementation (for the message).
            fn: The redact function.
        """
        for key, text in SAMPLES.items():
            self.assertNotIn(SECRETS[key], fn(text), f"{name} leaks {key}")

    def test_shared_and_framework_copies(self) -> None:
        """redaction, fw_log and transcripts mask all seven samples."""
        for name, fn in (("redaction", redaction.redact), ("fw_log", fw_log.redact), ("transcripts", transcripts.redact)):
            self.check(name, fn)
        self.assertEqual(redaction.redact("plain text, https://example.com/a"), "plain text, https://example.com/a")

    def test_template_copies(self) -> None:
        """The template's run log and logging setup mask all seven samples."""
        self.check("run_status", run_status.redact)
        self.check("logging_setup", logging_setup.redact)

    def test_generated_project_copy(self) -> None:
        """A generated Python project's logging setup and run log mask all seven samples too (self-contained copies)."""
        base = Path(tempfile.mkdtemp(prefix="issue067-"))
        self.addCleanup(shutil.rmtree, base, True)
        scaffold_project(base / "app", "app", init_git_repo=False)
        for name in ("logging_setup.py", "run_status.py"):
            path = next((base / "app" / "src").rglob(name))
            spec = importlib.util.spec_from_file_location(f"generated_{path.stem}", path)
            assert spec and spec.loader
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module  # dataclasses look the module up while the class is created
            spec.loader.exec_module(module)
            self.check(f"generated {name}", module.redact)


if __name__ == "__main__":
    unittest.main()
