#!/usr/bin/env python3
"""Framework logging (RULE-CORE-012 for the framework): file under DATA_DIR/logs, redaction, guard events."""

from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))

import fw_log  # noqa: E402

logger = logging.getLogger(__name__)


class RedactTest(unittest.TestCase):
    """Credential-looking values never reach the log."""

    def test_known_formats_and_assignments_are_masked(self) -> None:
        """Token formats, key=value secrets and bearer tokens become ***; ordinary text stays."""
        google, github = "AI" + "zaSyA1234567890abcdefghijk", "gh" + "p_abcdefghijklmnopqrstuvwxyz12"  # built: no literal key
        line = f"key={google} token: {github} Authorization: Bearer abc.def.ghi123 password=hunter22 plain words stay"
        out = fw_log.redact(line)
        for secret in (google, github, "abc.def.ghi123", "hunter22"):
            self.assertNotIn(secret, out)
        self.assertIn("plain words stay", out)


class DataDirTest(unittest.TestCase):
    """The single DATA_DIR reader."""

    def test_order_matches_doctor(self) -> None:
        """`.env` beats an inherited DATA_DIR (Open WebUI); the variable beats `.env.example`; relative = project."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env.example").write_text("DATA_DIR=../example-data\n", encoding="utf-8")
            env = dict(os.environ)
            os.environ.pop("AGENTCTL_DATA_DIR", None)
            os.environ.pop("DATA_DIR", None)
            try:
                self.assertEqual(fw_log.data_dir(root), (root / "../example-data").resolve())
                os.environ["DATA_DIR"] = "/inherited/variable"
                self.assertEqual(fw_log.data_dir(root), Path("/inherited/variable"))
                (root / ".env").write_text("API_KEY=x\nDATA_DIR=/tmp/real-data\n", encoding="utf-8")
                self.assertEqual(fw_log.data_dir(root), Path("/tmp/real-data"))
            finally:
                os.environ.clear()
                os.environ.update(env)


class SetupTest(unittest.TestCase):
    """setup(): writes to DATA_DIR/logs only when DATA_DIR exists, masks secrets, runs once per process."""

    def setUp(self) -> None:
        """Remember the logging state and allow setup() to run again."""
        self.saved = (logging.getLogger().handlers[:], logging.getLogger().level, fw_log._CONFIGURED,
                      os.environ.get("AGENTCTL_DATA_DIR"), os.environ.get("AGENTCTL_RUN_ID"))
        fw_log._CONFIGURED = False
        self.tmp = Path(tempfile.mkdtemp(prefix="fwlog-setup-"))

    def tearDown(self) -> None:
        """Close our handlers and restore the logging state."""
        root = logging.getLogger()
        for handler in root.handlers:
            if handler not in self.saved[0]:
                handler.close()
        root.handlers, root.level, fw_log._CONFIGURED = self.saved[0], self.saved[1], self.saved[2]
        for key, value in (("AGENTCTL_DATA_DIR", self.saved[3]), ("AGENTCTL_RUN_ID", self.saved[4])):
            os.environ.pop(key, None) if value is None else os.environ.__setitem__(key, value)
        shutil.rmtree(self.tmp, True)

    def test_missing_data_dir_is_not_created(self) -> None:
        """A DATA_DIR that does not exist yet: stderr only, and the folder is left for `doctor --fix`."""
        os.environ["AGENTCTL_DATA_DIR"] = str(self.tmp / "missing")
        self.assertIsNone(fw_log.setup(self.tmp, "x.py"))
        self.assertFalse((self.tmp / "missing").exists())

    def test_log_file_masks_and_runs_once(self) -> None:
        """An existing DATA_DIR gets logs/agentctl.log with the script and run id; secrets are masked; setup runs once."""
        os.environ["AGENTCTL_DATA_DIR"] = str(self.tmp)
        os.environ["AGENTCTL_RUN_ID"] = "run12345"
        target = fw_log.setup(self.tmp, "demo.py")
        self.assertEqual(target, self.tmp / "logs" / fw_log.LOG_FILE)
        address = "a" + "@" + "b.example"  # built at run time so the secrets scan does not flag the test itself
        logging.getLogger("demo").info("token=%s mail %s", "ghp_" + "Z" * 36, address)
        for handler in logging.getLogger().handlers:
            handler.flush()
        text = target.read_text(encoding="utf-8")
        self.assertIn("run=run12345 demo.py", text)
        self.assertNotIn("ZZZZ", text)
        self.assertNotIn(address, text)
        self.assertIsNone(fw_log.setup(self.tmp, "again.py"))


class GuardEventLoggedTest(unittest.TestCase):
    """What the Bash guard blocks is written to DATA_DIR/logs/agentctl.log."""

    def test_blocked_command_is_logged_without_the_command(self) -> None:
        """A block leaves a line with the rule; the command text (which may hold secrets) is not written."""
        tmp = Path(tempfile.mkdtemp(prefix="fwlog-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        env = {**os.environ, "AGENTCTL_DATA_DIR": str(tmp), "DATA_DIR": "/should/be/ignored"}
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": "sudo cat /secret-token-value"}})
        done = subprocess.run([sys.executable, "scripts/agentctl.py", "guard", "bash"], input=payload, text=True,
                              capture_output=True, cwd=TEMPLATE_ROOT, env=env, check=False)
        self.assertEqual(done.returncode, 2)
        log = (tmp / "logs" / "agentctl.log").read_text(encoding="utf-8")
        self.assertIn("guard: blocked rule=RULE-CORE-008", log)
        self.assertIn("guard_bash", log)
        self.assertNotIn("secret-token-value", log)


if __name__ == "__main__":
    unittest.main()
