#!/usr/bin/env python3
"""ISSUE-080: the seventh review — credential reads, remote changes, global installs and rsync --delete
slipped past the guard, long key names went unmasked, a second update batch was missing from the fleet log,
and CI checkout kept the GitHub token on disk."""

from __future__ import annotations

import logging
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
sys.path.insert(0, str(TEMPLATE_ROOT / "tests"))

import action_pins  # noqa: E402
import redaction as framework_redaction  # noqa: E402
import security_check  # noqa: E402
from bash_guard import judge  # noqa: E402

from project_template.config import redaction  # noqa: E402
from project_template.services import fleet_log  # noqa: E402
from project_template.services.update_all import ProjectPlan  # noqa: E402
from test_issue076 import generated_redacts  # noqa: E402

logger = logging.getLogger(__name__)

HEADER = "# log\n\n| 日期 | 版本 | 主要內容 | 已更新的專案 | 推送 | 備註 |\n|---|---|---|---|---|---|\n"


class GuardTest(unittest.TestCase):
    """Credential reads, remote changes and rsync --delete ask; global installs are blocked."""

    def test_credential_reads_ask(self) -> None:
        """Commands and files that hand out login tokens ask (RULE-CORE-005)."""
        for command in ("gh auth token", "gh auth status --show-token", "git credential fill",
                        "git credential-osxkeychain get", "cat ~/.config/gh/hosts.yml", "cat ~/.netrc",
                        "cat ~/.git-credentials", "cat ~/.npmrc", "cat $HOME/.pypirc", "cat ~/.pypirc", "cat ~/.docker/config.json",
                        "cat ~/.kube/config"):
            self.assertEqual(judge(command).decision, "ask", command)
        for command in ("gh auth status", "cat .npmrc.example", "git config user.name", "cat .npmrc",
                        "cat web/.npmrc"):
            self.assertEqual(judge(command).decision, "pass", command)

    def test_remote_changes_ask(self) -> None:
        """Changing where pushes go asks; reading the remotes passes."""
        for command in ("git remote set-url origin https://example.com/x.git", "git remote add evil https://e/x",
                        "git remote rename origin old", "git config remote.origin.url x",
                        "git config remote.origin.pushurl x", "git config --global url.https://e/.insteadOf x"):
            self.assertEqual(judge(command).decision, "ask", command)
        for command in ("git remote -v", "git remote get-url origin", "git config --get remote.origin.url",
                        "git config remote.origin.url"):
            self.assertEqual(judge(command).decision, "pass", command)

    def test_global_installs_blocked(self) -> None:
        """pnpm add -g / --global is blocked (RULE-CORE-008: no global installs); project installs pass."""
        for command in ("pnpm add -g x", "pnpm add --global x", "pnpm install -g x", "pnpm i -g x"):
            self.assertEqual(judge(command).decision, "block", command)
        for command in ("pnpm add x", "pnpm install", "pnpm add -D x"):
            self.assertEqual(judge(command).decision, "pass", command)

    def test_rsync_delete_asks(self) -> None:
        """rsync with a delete option asks (decision S9); a plain copy passes."""
        for command in ("rsync -a --delete src/ ./", "rsync -a --delete-after a b", "rsync --remove-source-files a b"):
            self.assertEqual(judge(command).decision, "ask", command)
        self.assertEqual(judge("rsync -a src/ dest/").decision, "pass")


class LongKeyTest(unittest.TestCase):
    """Key names with a long prefix are masked by every copy, and stay fast."""

    def test_long_prefix_masked(self) -> None:
        """A 70-character prefix before `_token` is masked."""
        value = "Zx9" + "q" * 10
        text = "a" * 70 + f"_token={value}"
        copies = [("product", redaction.redact), ("framework", framework_redaction.redact), *generated_redacts()]
        for name, fn in copies:
            self.assertNotIn(value, fn(text), name)


class FleetMergeTest(unittest.TestCase):
    """A later update_all batch of the same version joins the existing row."""

    def test_second_batch_merged(self) -> None:
        """Projects updated in a second run are added to the same version's row, once."""
        folder = Path(tempfile.mkdtemp(prefix="issue080-"))
        self.addCleanup(shutil.rmtree, folder, True)
        log = folder / "FLEET_UPDATE_LOG.md"
        log.write_text(HEADER, encoding="utf-8")
        first = [ProjectPlan(Path("/x/alpha"), target="9.9.9", status="✅ 已更新並 commit")]
        second = [ProjectPlan(Path("/x/beta"), target="9.9.9", status="✅ 已更新並 commit"),
                  ProjectPlan(Path("/x/gamma"), target="9.9.9", status="⏭️ 略過：有未 commit 的修改")]
        self.assertTrue(fleet_log.add_row(log, "9.9.9", first, day="2026-12-26"))
        self.assertTrue(fleet_log.add_row(log, "9.9.9", second, day="2026-12-26"))
        self.assertFalse(fleet_log.add_row(log, "9.9.9", second, day="2026-12-26"))
        third = [ProjectPlan(Path("/x/gamma"), target="9.9.9", status="✅ 已更新並 commit")]
        self.assertTrue(fleet_log.add_row(log, "9.9.9", third, day="2026-12-26"))
        rows = [line for line in log.read_text(encoding="utf-8").splitlines() if "| v9.9.9 |" in line]
        self.assertEqual(len(rows), 1)
        cells = rows[0].split("|")
        self.assertIn("alpha", cells[4])
        self.assertIn("beta", cells[4])
        self.assertIn("gamma", cells[4])
        self.assertNotIn("gamma", cells[6])  # skipped at first, updated later: the note is gone
        self.assertEqual(cells[6].strip(), "-")


class CheckoutCredentialsTest(unittest.TestCase):
    """CI checkout does not keep the GitHub token in .git/config."""

    def test_template_and_generated_workflows(self) -> None:
        """Every checkout step sets persist-credentials: false, and the hardening check asks for it."""
        from project_template.packs.ci_files import _ci_setup_steps

        text = (TEMPLATE_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertEqual(text.count("actions/checkout@"), text.count("persist-credentials: false"))
        steps = "\n".join(_ci_setup_steps({"languages": ["python"], "base": "python", "addons": []}))
        self.assertIn("persist-credentials: false", steps)
        gaps = security_check.ci_issues(text.replace("persist-credentials: false", "fetch-tags: true"), True, False)
        self.assertTrue(any("persist-credentials" in gap for gap in gaps))

    def test_update_adds_the_setting_to_project_workflows(self) -> None:
        """`action_pins.refresh` adds persist-credentials: false under each checkout, once."""
        root = Path(tempfile.mkdtemp(prefix="issue080-"))
        self.addCleanup(shutil.rmtree, root, True)
        folder = root / ".github" / "workflows"
        folder.mkdir(parents=True)
        workflow = folder / "ci.yml"
        workflow.write_text(
            "jobs:\n  a:\n    steps:\n      - uses: actions/checkout@v4\n        with:\n          fetch-depth: 0\n"
            "      - run: echo\n  b:\n    steps:\n      - uses: actions/checkout@v4\n      - run: echo\n",
            encoding="utf-8")
        action_pins.refresh(root, TEMPLATE_ROOT, dry_run=False)
        text = workflow.read_text(encoding="utf-8")
        self.assertEqual(text.count("persist-credentials: false"), 2)
        self.assertIn("        with:\n          persist-credentials: false\n          fetch-depth: 0", text)
        action_pins.refresh(root, TEMPLATE_ROOT, dry_run=False)
        self.assertEqual(workflow.read_text(encoding="utf-8").count("persist-credentials: false"), 2)

    def test_with_above_uses(self) -> None:
        """A step that writes `with:` before `uses:` gets the setting in that block, not a second `with:`."""
        lines = ["    steps:\n", "      - name: Checkout\n", "        with:\n", "          fetch-depth: 0\n",
                 "        uses: actions/checkout@v4\n", "      - run: echo\n"]
        out, added = action_pins.keep_token_off_disk(lines)
        self.assertEqual(added, 1)
        self.assertEqual(sum(1 for line in out if line.strip() == "with:"), 1)
        self.assertEqual(out[3], "          persist-credentials: false\n")


if __name__ == "__main__":
    unittest.main()
