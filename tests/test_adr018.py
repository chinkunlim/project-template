#!/usr/bin/env python3
"""ADR-018: secrets live in ~/.config/<project>/secrets.env, found and moved without ever printing values."""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))

import agent_permissions  # noqa: E402
import secret_env  # noqa: E402

logger = logging.getLogger(__name__)
FAKE = "sk-" + "proj-" + "a" * 24  # built at run time: no literal key in the source


class SecretEnvTest(unittest.TestCase):
    """Finding and moving secret lines."""

    def setUp(self) -> None:
        """A project folder and a home folder."""
        self.tmp = Path(tempfile.mkdtemp(prefix="adr018-"))
        self.root, self.home = self.tmp / "proj", self.tmp / "home"
        self.root.mkdir()
        self.home.mkdir()

    def tearDown(self) -> None:
        """Delete them."""
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_secret_keys_by_name_and_value(self) -> None:
        """Named secrets and token-shaped values are found; empty values and DATA_DIR are not."""
        text = f"DATA_DIR=../data\nSERVICE_API_KEY=abc\nEMPTY_TOKEN=\nNOTE={FAKE}\n# OLD_TOKEN=x\nLOG_LEVEL=INFO\n"
        self.assertEqual(secret_env.secret_keys(text), ["SERVICE_API_KEY", "NOTE"])

    def test_paths_and_public_variables_are_not_secrets(self) -> None:
        """ISSUE-064: a path to a credential file, and front-end variables that are public by design, stay."""
        text = ("GOOGLE_CREDENTIALS_PATH=~/.config/app/credentials.json\nGOOGLE_TOKEN_PATH=/Users/me/.config/app/token.json\n"
                "VITE_SUPABASE_ANON_KEY=eyJhbGciOi\nNEXT_PUBLIC_API_KEY=abc\nEXPO_PUBLIC_KEY=abc\nREAL_TOKEN=abc123\n")
        self.assertEqual(secret_env.secret_keys(text), ["REAL_TOKEN"])

    def test_move_keeps_settings_and_backs_up_outside(self) -> None:
        """Secrets move to secrets.env (600); .env keeps the rest; the backup is in the credentials folder."""
        (self.root / ".env").write_text("DATA_DIR=../data\nSERVICE_API_KEY=abc\n", encoding="utf-8")
        keys, target, backup = secret_env.move(self.root, "My Proj", self.home)
        self.assertEqual(keys, ["SERVICE_API_KEY"])
        self.assertEqual(target, self.home / ".config" / "my-proj" / "secrets.env")
        self.assertEqual(target.read_text(encoding="utf-8"), "SERVICE_API_KEY=abc\n")
        self.assertEqual(oct(target.stat().st_mode & 0o777), "0o600")
        self.assertEqual((self.root / ".env").read_text(encoding="utf-8"), "DATA_DIR=../data\n")
        self.assertEqual(backup.parent, target.parent)
        self.assertEqual(list(self.root.iterdir()), [self.root / ".env"])  # no backup left in the project

    def test_nothing_to_move(self) -> None:
        """A clean .env is left alone."""
        (self.root / ".env").write_text("DATA_DIR=../data\n", encoding="utf-8")
        self.assertEqual(secret_env.move(self.root, "p", self.home)[0], [])


class CommandTest(unittest.TestCase):
    """`agentctl secrets check` and the deny list."""

    def test_check_names_keys_never_values(self) -> None:
        """check exits 1 and lists the key name only."""
        tmp = Path(tempfile.mkdtemp(prefix="adr018-cmd-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(TEMPLATE_ROOT / ".agents" / "bin", tmp / ".agents" / "bin")
        shutil.copytree(TEMPLATE_ROOT / ".agents" / "lib", tmp / ".agents" / "lib")
        shutil.copy(TEMPLATE_ROOT / ".agents" / "project.toml", tmp / ".agents" / "project.toml")
        (tmp / ".env").write_text(f"SERVICE_API_KEY={FAKE}\n", encoding="utf-8")
        done = subprocess.run([sys.executable, str(tmp / ".agents" / "bin" / "secrets_cmd.py"), "check"], cwd=tmp,
                              capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("SERVICE_API_KEY", done.stdout)
        self.assertNotIn(FAKE, done.stdout + done.stderr)

    def test_deny_covers_the_slug_folder(self) -> None:
        """A name with spaces denies both ~/.config/<name>/ and the slug folder the config layer uses."""
        items = agent_permissions.framework_deny("My Proj")
        self.assertIn("Read(~/.config/My Proj/**)", items)
        self.assertIn("Read(~/.config/my-proj/**)", items)


class GeneratedConfigTest(unittest.TestCase):
    """A new Python project reads secrets.env after .env."""

    def test_generated_config_loads_secrets_file(self) -> None:
        """load_config() picks up SERVICE_API_KEY from <CREDENTIALS_DIR>/secrets.env."""
        from project_template.services.scaffold import scaffold_project

        with tempfile.TemporaryDirectory(prefix="adr018-gen-") as tmp:
            root, creds = Path(tmp) / "app", Path(tmp) / "creds"
            with mock.patch.dict(os.environ, {"TEMPLATE_NO_REGISTRY": "1", "TEMPLATE_SKIP_UV_LOCK": "1"}):
                scaffold_project(root, "app", stack="python")
            creds.mkdir()
            (creds / "secrets.env").write_text("SERVICE_API_KEY=from-secrets-file\n", encoding="utf-8")
            code = ("import os; from app.config.settings import load_config; load_config(); "
                    "print(os.environ.get('SERVICE_API_KEY'))")
            env = {k: v for k, v in os.environ.items() if k not in ("SERVICE_API_KEY", "APP_SKIP_DOTENV")}
            env.update({"PYTHONPATH": str(root / "src"), "CREDENTIALS_DIR": str(creds), "DATA_DIR": str(Path(tmp) / "d")})
            done = subprocess.run([sys.executable, "-c", code], cwd=root, env=env, capture_output=True, text=True, check=False)
            self.assertEqual(done.stdout.strip(), "from-secrets-file", done.stderr[-1500:])


if __name__ == "__main__":
    unittest.main()
