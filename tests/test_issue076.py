#!/usr/bin/env python3
"""ISSUE-076: redaction leaked AWS secret keys, JWTs, private key bodies, JSON secrets, cookies, Stripe keys,
`--password x` flags and Taiwanese phone / ID numbers; every copy now masks them."""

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
from project_template.config import redaction as product_redaction  # noqa: E402
from project_template.services.scaffold import scaffold_project  # noqa: E402

logger = logging.getLogger(__name__)

# Built at run time so the secrets scan does not flag this file.
SAMPLES = {
    "aws_secret": ("aws_secret_access_key = " + "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY", "bPxRfiCY"),
    "jwt": ("eyJhbGciOiJIUzI1NiJ9." + "eyJzdWIiOiIxMjM0NTY3ODkwIn0." + "dozjgNryP4J3jVmNHl0w5N_XgL0n3I9P", "dozjgNry"),
    "pem": ("-----BEGIN RSA " + "PRIVATE KEY-----\nMIIEowIBAAKCAQEA" + "Q" * 30 + "\n-----END RSA " + "PRIVATE KEY-----",
            "QQQQQQ"),
    "json": ('{"api_key": "' + "s3cr3tvalue12345" + '"}', "s3cr3tvalue"),
    "cookie": ("Cookie: session=" + "abcdef0123456789abcdef", "abcdef0123"),
    "stripe": ("key sk_" + "live_" + "abcdefghijklmnopqrstuvwx", "abcdefghijklmnop"),
    "flag": ("run --password " + "hunter2hunter2", "hunter2"),
    "phone": ("call 0912-" + "345-678 now", "345-678"),
    "tw_id": ("id " + "A" + "123456789" + " ok", "A" + "123456789"),  # a valid check digit
}
KEEP = ["max_tokens=100 and tokens: 5", "order " + "B" + "123456789" + " shipped", "version 3.26.1, issue 0912"]


def generated_redacts() -> list[tuple[str, object]]:
    """The redact functions of a freshly generated Python project (logging setup, run log, redaction).

    Returns:
        `(name, function)` pairs.
    """
    base = Path(tempfile.mkdtemp(prefix="issue076-"))
    pkg = "gen" + base.name.split("-")[-1].lower().replace("_", "")  # a fresh package name per call
    scaffold_project(base / "app", pkg, init_git_repo=False)
    sys.path.insert(0, str(base / "app" / "src"))
    found = []
    for module_name in (f"{pkg}.config.redaction", f"{pkg}.config.logging_setup", f"{pkg}.adapters.storage.run_status"):
        spec = importlib.util.find_spec(module_name)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        found.append((f"generated {module_name}", module.redact))
    sys.path.remove(str(base / "app" / "src"))
    shutil.rmtree(base, ignore_errors=True)
    return found


class RedactMoreTest(unittest.TestCase):
    """Every copy masks the new formats and leaves look-alikes alone."""

    def check(self, name: str, fn) -> None:  # noqa: ANN001 - any redact callable
        """Every sample's secret part is gone and the look-alikes are unchanged.

        Args:
            name: Which implementation (for the message).
            fn: The redact function.
        """
        for key, (text, secret) in SAMPLES.items():
            self.assertNotIn(secret, fn(text), f"{name} leaks {key}")
        for text in KEEP:
            self.assertEqual(fn(text), text, f"{name} masks a look-alike")

    def test_framework_copies(self) -> None:
        """The framework's redaction, log and transcripts."""
        for name, fn in (("redaction", redaction.redact), ("fw_log", fw_log.redact), ("transcripts", transcripts.redact)):
            self.check(name, fn)

    def test_template_copies(self) -> None:
        """The template's product-side rules, its logging setup and its run log."""
        for name, fn in (("config.redaction", product_redaction.redact), ("logging_setup", logging_setup.redact),
                         ("run_status", run_status.redact)):
            self.check(name, fn)

    def test_generated_project_copies(self) -> None:
        """A new Python project gets the same rules."""
        for name, fn in generated_redacts():
            self.check(name, fn)


if __name__ == "__main__":
    unittest.main()
