#!/usr/bin/env python3
"""ISSUE-070: registering projects at the same time loses none of them (lock + atomic write)."""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent

logger = logging.getLogger(__name__)

WORKER = """
import sys
from pathlib import Path
sys.path.insert(0, {src!r})
from project_template.adapters import project_registry
base = Path({base!r})
for i in range(15):
    folder = base / f"p{{sys.argv[1]}}-{{i}}"
    folder.mkdir(parents=True, exist_ok=True)
    project_registry.register(folder, "existing")
"""


class ConcurrentRegisterTest(unittest.TestCase):
    """Four processes register 15 projects each into one registry."""

    def test_no_entry_is_lost(self) -> None:
        """All 60 projects end up in the registry and the file is valid JSON."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            registry = base / "data" / "projects.json"
            env = {**os.environ, "TEMPLATE_REGISTRY_FILE": str(registry), "DATA_DIR": str(base / "data")}
            env.pop("TEMPLATE_NO_REGISTRY", None)
            code = WORKER.format(src=str(TEMPLATE_ROOT / "src"), base=str(base / "projects"))
            procs = [subprocess.Popen([sys.executable, "-c", code, str(n)], env=env) for n in range(4)]
            self.assertEqual([p.wait(timeout=120) for p in procs], [0, 0, 0, 0])
            rows = json.loads(registry.read_text(encoding="utf-8"))
            self.assertEqual(len({r["name"] for r in rows}), 60)


if __name__ == "__main__":
    unittest.main()
