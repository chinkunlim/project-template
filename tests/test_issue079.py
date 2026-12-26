#!/usr/bin/env python3
"""ISSUE-079: the sixth review — tracebacks logged unmasked, masking rules that took quadratic time, a push
scan that passed when git failed, package managers and bulk deletes that slipped past the guard, a fleet
update log nobody wrote, a negative retention age, and masking fixes that could not reach older projects."""

from __future__ import annotations

import importlib
import io
import logging
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
sys.path.insert(0, str(TEMPLATE_ROOT / "tests"))

import conversations  # noqa: E402
import log_redaction  # noqa: E402
import push_scan  # noqa: E402
import redaction as framework_redaction  # noqa: E402
from bash_guard import judge  # noqa: E402

from project_template.config import logging_setup, redaction  # noqa: E402
from project_template.services import fleet_log  # noqa: E402
from project_template.services.update_all import ProjectPlan  # noqa: E402
from test_issue076 import generated_redacts  # noqa: E402
from test_issue078 import old_project  # noqa: E402

logger = logging.getLogger(__name__)

TOKEN = "sk-" + "a" * 40
SLOW_INPUTS = ("a." * 25000, "a" * 50000, "0" * 50000, "x@" * 20000, "https://" + "a:" * 20000, "-" * 50000)


def raise_with_token() -> BaseException:
    """An exception whose message holds a secret URL, with its traceback.

    Returns:
        The raised exception.
    """
    try:
        raise RuntimeError(f"call failed https://api.example.com/v1?api_key={TOKEN}")
    except RuntimeError as exc:
        return exc


def formatted(record: logging.LogRecord) -> str:
    """Format a record the way a file handler does.

    Args:
        record: The record.

    Returns:
        The formatted text, traceback included.
    """
    return logging.Formatter("%(message)s").format(record)


def exc_record() -> logging.LogRecord:
    """A record carrying an exception whose message holds a token.

    Returns:
        The record.
    """
    exc = raise_with_token()
    return logging.LogRecord("x", logging.ERROR, __file__, 1, "upstream failed", None,
                             (type(exc), exc, exc.__traceback__))


class TracebackMaskingTest(unittest.TestCase):
    """Exception text is masked too, not only the message."""

    def test_template_filter_masks_tracebacks(self) -> None:
        """The template's RedactFilter masks the traceback before a handler formats it."""
        record = exc_record()
        logging_setup.RedactFilter().filter(record)
        self.assertNotIn(TOKEN, formatted(record))
        self.assertIn("RuntimeError", formatted(record))

    def test_template_log_file_has_no_token(self) -> None:
        """`setup_logging` + `logger.exception` writes no token into app.log."""
        folder = Path(tempfile.mkdtemp(prefix="issue079-"))
        self.addCleanup(shutil.rmtree, folder, True)
        root = logging.getLogger()
        saved = root.handlers[:], root.level
        self.addCleanup(lambda: (setattr(root, "handlers", saved[0]), root.setLevel(saved[1])))
        logging_setup.setup_logging("INFO", folder)
        try:
            raise raise_with_token()
        except RuntimeError:
            logging.getLogger("issue079").exception("upstream failed")
        for handler in logging.getLogger().handlers:
            handler.flush()
        text = (folder / "app.log").read_text(encoding="utf-8")
        self.assertIn("upstream failed", text)
        self.assertNotIn(TOKEN, text)

    def test_generated_filter_masks_tracebacks(self) -> None:
        """A newly generated project's RedactFilter masks the traceback too."""
        for name, fn in generated_redacts():
            module = sys.modules[fn.__module__]
            if hasattr(module, "RedactFilter"):
                record = exc_record()
                module.RedactFilter().filter(record)
                self.assertNotIn(TOKEN, formatted(record), name)

    def test_adopted_hook_masks_tracebacks(self) -> None:
        """The block `redaction adopt` appends masks tracebacks."""
        root, pkg = old_project()
        self.addCleanup(shutil.rmtree, root, True)
        log_redaction.place_rules(root, TEMPLATE_ROOT)
        log_redaction.adopt(log_redaction.targets(root)[0])
        factory = logging.getLogRecordFactory()
        self.addCleanup(logging.setLogRecordFactory, factory)
        sys.path.insert(0, str(root / "src"))
        self.addCleanup(sys.path.remove, str(root / "src"))
        importlib.import_module(f"{pkg}.config.logging_setup")
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(logging.Formatter("%(message)s"))
        log = logging.getLogger(f"issue079.{pkg}")
        log.addHandler(handler)
        log.propagate = False
        try:
            raise raise_with_token()
        except RuntimeError:
            log.exception("upstream failed")
        self.assertIn("RuntimeError", stream.getvalue())
        self.assertNotIn(TOKEN, stream.getvalue())


class LinearMaskingTest(unittest.TestCase):
    """Long lines are masked in about linear time by every copy of the rules."""

    def test_every_copy_is_fast_on_long_lines(self) -> None:
        """50 KB of dots, letters, digits, `@` or `scheme://a:` takes well under a second."""
        copies = [("product", redaction.redact), ("framework", framework_redaction.redact),
                  *generated_redacts()]
        for name, fn in copies:
            for text in SLOW_INPUTS:
                start = time.perf_counter()
                fn(text)
                self.assertLess(time.perf_counter() - start, 1.0, f"{name}: {text[:12]}…")

    def test_long_key_names_still_masked(self) -> None:
        """The bounded key prefix still catches realistic names."""
        value = "abc" + "def" + "123456"  # built at run time so the secrets scan does not flag the sample
        for text in (f"MY_SERVICE_PRODUCTION_API_KEY={value}", f'"x.y.z.client.secret": "{value}"'):
            self.assertNotIn(value, redaction.redact(text))


class PushScanFailClosedTest(unittest.TestCase):
    """The push scan never treats a git failure as 'nothing to push'."""

    def test_unreadable_range_blocks(self) -> None:
        """Commits git cannot list block the push."""
        self.assertIsNone(push_scan.outgoing_commits([["1" * 40 + ".." + "2" * 40]]))
        self.assertEqual(push_scan.run([["1" * 40 + ".." + "2" * 40]]), 1)

    def test_unknown_remote_commit_scans_unpushed_work(self) -> None:
        """A remote commit missing locally falls back to `<local> --not --remotes`."""
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=TEMPLATE_ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
        line = f"refs/heads/main {head} refs/heads/main {'2' * 40}"
        self.assertEqual(push_scan.ranges_from_stdin(line), [[head, "--not", "--remotes"]])


class GuardTest(unittest.TestCase):
    """Other Node package managers are blocked; deletes of unknown targets ask."""

    def test_package_managers_blocked(self) -> None:
        """yarn, bun and corepack are blocked like npm (RULE-CORE-008); pnpm add passes."""
        for command in ("yarn add left-pad", "yarn", "yarn dlx x", "bunx x", "bun add x", "bun x y",
                        "corepack enable", "corepack npm i"):
            self.assertEqual(judge(command).decision, "block", command)
        self.assertEqual(judge("pnpm add left-pad").decision, "pass")

    def test_bulk_deletes_ask(self) -> None:
        """find -delete, find -exec rm, xargs rm, dd of=, truncate and shred ask (decision S9)."""
        for command in ("find . -delete", "find . -name '*.md' -exec rm {} +", "xargs rm -rf < list",
                        "dd if=/dev/zero of=.env", "truncate -s0 docs/adr/001.md", "shred notes.md"):
            self.assertEqual(judge(command).decision, "ask", command)
        for command in ("find . -name '*.py'", "dd if=a.img of=/dev/null", "rm -rf build", "xargs grep x"):
            self.assertEqual(judge(command).decision, "pass", command)


class FleetLogTest(unittest.TestCase):
    """update_all writes one row per release into FLEET_UPDATE_LOG.md."""

    def test_row_added_once(self) -> None:
        """Updated projects and the rest are listed; the same version is not added twice."""
        folder = Path(tempfile.mkdtemp(prefix="issue079-"))
        self.addCleanup(shutil.rmtree, folder, True)
        log = folder / "FLEET_UPDATE_LOG.md"
        log.write_text("# log\n\n| 日期 | 版本 | 主要內容 | 已更新的專案 | 推送 | 備註 |\n|---|---|---|---|---|---|\n",
                       encoding="utf-8")
        plans = [ProjectPlan(Path("/x/alpha"), target="9.9.9", status="✅ 已更新並 commit"),
                 ProjectPlan(Path("/x/beta"), target="9.9.9", status="⏭️ 略過：有未 commit 的修改")]
        self.assertTrue(fleet_log.add_row(log, "9.9.9", plans, day="2026-12-26"))
        self.assertFalse(fleet_log.add_row(log, "9.9.9", plans, day="2026-12-26"))
        row = log.read_text(encoding="utf-8").splitlines()[-1]
        self.assertIn("| 2026-12-26 | v9.9.9 |", row)
        self.assertIn("alpha", row.split("|")[4])
        self.assertIn("beta", row.split("|")[6])

    def test_template_log_has_every_release(self) -> None:
        """The v3.26 releases are in the template's log."""
        text = (TEMPLATE_ROOT / "docs" / "FLEET_UPDATE_LOG.md").read_text(encoding="utf-8")
        for version in ("v3.26.0", "v3.26.1", "v3.26.2", "v3.26.3"):
            self.assertIn(f"| {version} |", text)


class PruneAgeTest(unittest.TestCase):
    """`prune --older-than` needs a positive number of days."""

    def test_negative_age_rejected(self) -> None:
        """0 or a negative age exits with an error instead of listing every record."""
        for age in ("0", "-5"):
            with self.assertRaises(SystemExit) as raised:
                conversations.main(["prune", "--older-than", age])
            self.assertNotEqual(raised.exception.code, 0)


class RefreshTest(unittest.TestCase):
    """Unchanged copies of old masking code are replaced on update (user decision)."""

    def test_digests_follow_the_template(self) -> None:
        """The current-rules digest matches the template file and is never listed as old."""
        import hashlib

        rules = hashlib.sha256(log_redaction.template_rules(TEMPLATE_ROOT).read_bytes()).hexdigest()
        self.assertEqual(log_redaction.CURRENT_RULES_SHA256, rules,
                         "redaction.py changed: move the old digest to OLD_RULES_SHA256 and update the current one")
        self.assertNotIn(rules, log_redaction.OLD_RULES_SHA256)
        hook = hashlib.sha256(log_redaction.HOOK_BLOCK.strip().encode("utf-8")).hexdigest()
        self.assertNotIn(hook, log_redaction.OLD_HOOK_SHA256)

    def old_file(self, rev: str, path: str) -> str:
        """A file as it was in an earlier commit.

        Args:
            rev: Commit.
            path: Path in the repository.

        Returns:
            Its text (the test is skipped when history is missing).
        """
        res = subprocess.run(["git", "show", f"{rev}:{path}"], cwd=TEMPLATE_ROOT, capture_output=True,
                             text=True, check=False)
        if res.returncode != 0:
            self.skipTest("git history is not available")
        return res.stdout

    def test_unchanged_old_copies_replaced_changed_ones_kept(self) -> None:
        """The v3.26.2 rules and the v3.26.3 hook are swapped for the current ones; edited copies stay."""
        old_rules = self.old_file("97636d3", "src/project_template/config/redaction.py")
        namespace: dict[str, object] = {}
        exec(compile(self.old_file("5828aac", ".agents/lib/log_redaction.py"), "old", "exec"), namespace)  # noqa: S102
        old_block = str(namespace["HOOK_BLOCK"])
        root, _pkg = old_project()
        self.addCleanup(shutil.rmtree, root, True)
        setup = log_redaction.targets(root)[0].logging_setup
        (setup.parent / "redaction.py").write_text(old_rules, encoding="utf-8")
        setup.write_text(setup.read_text(encoding="utf-8").rstrip("\n") + "\n" + old_block, encoding="utf-8")
        target = log_redaction.targets(root)[0]
        self.assertEqual((target.rules_state, target.hook_state), ("old", "old"))
        changed = log_redaction.refresh(root, TEMPLATE_ROOT)
        self.assertEqual(len(changed), 2)
        target = log_redaction.targets(root)[0]
        self.assertEqual((target.rules_state, target.hook_state), ("current", "current"))
        self.assertEqual(log_redaction.refresh(root, TEMPLATE_ROOT), [])
        edited = setup.parent / "redaction.py"
        edited.write_text(old_rules + "\n# project change\n", encoding="utf-8")
        self.assertEqual(log_redaction.targets(root)[0].rules_state, "modified")
        self.assertEqual(log_redaction.refresh(root, TEMPLATE_ROOT), [])
        self.assertIn("# project change", edited.read_text(encoding="utf-8"))
        self.assertTrue(log_redaction.replace_modified(log_redaction.targets(root)[0], TEMPLATE_ROOT))
        self.assertEqual(log_redaction.targets(root)[0].rules_state, "current")


if __name__ == "__main__":
    unittest.main()
