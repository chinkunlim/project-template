#!/usr/bin/env python3
"""ISSUE-077: what the v3.26 release showed — CI took 35 minutes, a local run could not measure coverage like
CI, `release ship` gave up before CI finished, the Release notes left out v3.26.0, `issue new` left TODO
silently, the kickoff message cited records child projects do not have, and `commit "msg"` was refused."""

from __future__ import annotations

import logging
import sys
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))

import auto_commit  # noqa: E402
import release_tag  # noqa: E402
import test_cmd  # noqa: E402
from messages import t  # noqa: E402

logger = logging.getLogger(__name__)

CHANGELOG = """# Changelog

## [3.27.0] - 2026-12-26
- new

## [3.26.1] - 2026-12-25
- ci fix

## [3.26.0] - 2026-12-25
- security fixes

## [3.25.0] - 2026-12-20
- older
"""


class ReleaseLessonsTest(unittest.TestCase):
    """R1–R4, C1, C2."""

    def test_ci_measures_coverage_once(self) -> None:
        """R2: only the run marked `coverage: true` runs under coverage; the others run the parallel tests."""
        ci = (TEMPLATE_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertEqual(ci.count("coverage: true"), 1)
        self.assertIn("if: ${{ matrix.coverage }}", ci)
        self.assertIn("if: ${{ !matrix.coverage }}", ci)
        self.assertIn("parallel_tests.py", ci)

    def test_local_coverage_matches_ci(self) -> None:
        """R1: `test --coverage` runs CI's commands with the data outside the checkout."""
        data = Path("/tmp/x")
        run, combine, report = test_cmd.coverage_commands(TEMPLATE_ROOT, data)
        self.assertIn("--source=src,.agents", run)
        self.assertIn("coverage==7.18.0", run)
        self.assertEqual(combine[-2:], ["combine", "-q"])
        self.assertEqual(report[-1], str(data / "coverage.json"))
        project = Path("/tmp/not-the-template")
        self.assertIn("--source=src", test_cmd.coverage_commands(project, data)[0])

    def test_release_waits_long_enough(self) -> None:
        """R2: a release waits up to 30 minutes for CI."""
        self.assertGreaterEqual(release_tag.RELEASE_CI_TIMEOUT, 1800)

    def test_notes_include_unpublished_versions(self) -> None:
        """R4: versions between this one and the last published Release are included."""
        tags = ["v3.25.0", "v3.26.0", "v3.26.1", "v3.27.0"]
        self.assertEqual(release_tag.unpublished_before("v3.27.0", tags, {"v3.25.0", "v3.26.1"}), [])
        self.assertEqual(release_tag.unpublished_before("v3.26.1", tags, {"v3.25.0"}), ["v3.26.0"])
        notes = release_tag.release_notes(CHANGELOG, "v3.26.1", tags, {"v3.25.0"})
        self.assertIn("ci fix", notes)
        self.assertIn("security fixes", notes)
        self.assertNotIn("older", notes)
        self.assertNotIn("security fixes", release_tag.release_notes(CHANGELOG, "v3.26.1", tags, None))

    def test_kickoff_message_names_a_rule_projects_have(self) -> None:
        """C1: the message shown in child projects cites RULE-CORE-016, not template-only records."""
        text = t("roles.kickoff_missing", TEMPLATE_ROOT)
        self.assertIn("RULE-CORE-016", text)
        self.assertNotIn("SPEC-023", text)
        self.assertNotIn("ADR-024", text)

    def test_issue_new_warns_about_todo_code(self) -> None:
        """R3: `issue new` says when the index row's code column is TODO, and offers --code."""
        self.assertIn("--code", t("records.code_refs_todo", TEMPLATE_ROOT, kind="ISSUE"))
        source = (TEMPLATE_ROOT / ".agents" / "bin" / "state_cmd.py").read_text(encoding="utf-8")
        self.assertIn('"--code", dest="code_refs"', source)

    def test_commit_takes_a_plain_message(self) -> None:
        """C2: `agentctl commit "fix: x"` works like `-m`."""
        self.assertEqual(auto_commit.parse_args(["fix: x"]).message, "fix: x")
        self.assertEqual(auto_commit.parse_args(["-m", "fix: y"]).message, "fix: y")


if __name__ == "__main__":
    unittest.main()
