#!/usr/bin/env python3
"""ISSUE-049: `agentctl status` warns that the graphify graph is stale only after a commit that changed code."""

from __future__ import annotations

import importlib.util
import logging
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
GIT_ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
logger = logging.getLogger(__name__)


def load_agentctl():
    """Load the framework's `.agents/bin/agentctl.py` without running it.

    Returns:
        The module.
    """
    spec = importlib.util.spec_from_file_location("agentctl_bin", TEMPLATE_ROOT / ".agents" / "bin" / "agentctl.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def commit(root: Path, rel: str, when: int) -> None:
    """Write a file and commit it at a fixed time.

    Args:
        root: Repository.
        rel: File to write.
        when: Commit time (Unix seconds).
    """
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{rel} {when}\n", encoding="utf-8")
    env = {**GIT_ENV, "GIT_AUTHOR_DATE": f"@{when}", "GIT_COMMITTER_DATE": f"@{when}"}
    subprocess.run(["git", "add", rel], cwd=root, check=True, env=env)
    subprocess.run(["git", "commit", "-qm", f"change {rel}", "--no-verify"], cwd=root, check=True, env=env)


class GraphStalenessTest(unittest.TestCase):
    """The graph is compared with the latest commit that changed code, not with docs-only commits."""

    def setUp(self) -> None:
        """Create a repository with a code commit, then a graph built after it."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.base = int(time.time()) - 1000
        commit(self.root, "src/app/main.py", self.base)
        self.graph = self.root / "graphify-out" / "graph.json"
        self.graph.parent.mkdir()
        self.graph.write_text("{}", encoding="utf-8")
        os.utime(self.graph, (self.base + 10, self.base + 10))
        self.agentctl = load_agentctl()

    def tearDown(self) -> None:
        """Remove the repository."""
        self.tmp.cleanup()

    def test_docs_only_commit_does_not_make_the_graph_stale(self) -> None:
        """A later commit that only changes Markdown or docs/ leaves the graph fresh."""
        commit(self.root, "docs/ROADMAP.md", self.base + 100)
        commit(self.root, "README.md", self.base + 200)
        self.assertEqual(self.agentctl.graph_staleness(self.root), "")

    def test_code_commit_makes_the_graph_stale(self) -> None:
        """A later commit that changes code is reported."""
        commit(self.root, "src/app/main.py", self.base + 100)
        self.assertIn("graphify update", self.agentctl.graph_staleness(self.root))

    def test_no_graph(self) -> None:
        """Without a graph there is nothing to warn about."""
        self.graph.unlink()
        self.assertEqual(self.agentctl.graph_staleness(self.root), "")


if __name__ == "__main__":
    unittest.main()
