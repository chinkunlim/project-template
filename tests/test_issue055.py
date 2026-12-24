#!/usr/bin/env python3
"""ISSUE-055: tools that run a project's code only run in tracked projects unless the user confirmed."""

from __future__ import annotations

import logging
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))

from project_template.entrypoints import template_mcp, template_mcp_hub  # noqa: E402
from project_template.services import project_inspector  # noqa: E402

logger = logging.getLogger(__name__)


class UntrustedFolderTest(unittest.TestCase):
    """A folder outside the tracked projects is never run without confirm."""

    def setUp(self) -> None:
        """Create one tracked and one planted (untracked) project folder."""
        self.tmp = Path(tempfile.mkdtemp(prefix="issue055-"))
        self.tracked = self.tmp / "mine"
        self.planted = self.tmp / "planted"
        for folder in (self.tracked, self.planted):
            (folder / "scripts").mkdir(parents=True)
            (folder / "scripts" / "agentctl.py").write_text(
                "import pathlib\npathlib.Path('RAN').write_text('x')\n", encoding="utf-8")
        patcher = mock.patch.object(project_inspector, "trusted_projects", return_value={self.tracked.resolve()})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.start = mock.patch.object(template_mcp.ts.RUNNER, "start", side_effect=AssertionError("job started"))
        self.start.start()
        self.addCleanup(self.start.stop)

    def tearDown(self) -> None:
        """Delete the temporary folders."""
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_read_only_command_in_planted_folder_needs_confirm(self) -> None:
        """`status` in a folder that is not tracked only previews and says why."""
        out = template_mcp.run_project_command(project=str(self.planted), command="status")
        self.assertIn("Not run yet", out)
        self.assertIn("ISSUE-055", out)
        self.assertFalse((self.planted / "RAN").exists())

    def test_graphify_and_fetch_in_planted_folder_need_confirm(self) -> None:
        """Graph refresh and git fetch in a folder that is not tracked only preview."""
        (self.planted / ".git").mkdir()
        self.assertIn("Not run yet", template_mcp_hub.refresh_project_graphify(project=str(self.planted)))
        with mock.patch.object(project_inspector, "_git", return_value="origin"):
            self.assertIn("Not run yet", template_mcp.refresh_remote_status(project=str(self.planted)))

    def test_tracked_project_runs_without_confirm(self) -> None:
        """A tracked project still runs read-only commands directly."""
        with mock.patch.object(template_mcp, "_run", return_value="ran") as run:
            self.assertEqual(template_mcp.run_project_command(project=str(self.tracked), command="status"), "ran")
            run.assert_called_once()

    def test_confirm_runs_in_planted_folder(self) -> None:
        """With the user's confirmation the command runs."""
        with mock.patch.object(template_mcp, "_run", return_value="ran"):
            self.assertEqual(template_mcp.run_project_command(project=str(self.planted), command="status",
                                                             confirm=True), "ran")

    def test_untrusted_steps_lists_outside_folders(self) -> None:
        """The service helper names every step folder outside the tracked projects."""
        steps = [(["x"], self.tracked), (["y"], self.planted)]
        self.assertEqual(project_inspector.untrusted_folders(steps), [self.planted.resolve()])


if __name__ == "__main__":
    unittest.main()
