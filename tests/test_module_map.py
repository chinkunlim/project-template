#!/usr/bin/env python3
"""The module map lists every module with its purpose and the records that name it (third review, docs)."""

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

import module_map  # noqa: E402

logger = logging.getLogger(__name__)


class ModuleMapTest(unittest.TestCase):
    """A tiny project with two modules and one record."""

    def test_purpose_and_links(self) -> None:
        """The documented module shows its purpose and the record naming it; the other is marked."""
        root = Path(tempfile.mkdtemp(prefix="modmap-"))
        self.addCleanup(shutil.rmtree, root, True)
        (root / "src" / "app").mkdir(parents=True)
        (root / "src" / "app" / "cache.py").write_text('"""Cache of fetched pages."""\n', encoding="utf-8")
        (root / "src" / "app" / "orphan.py").write_text("x = 1\n", encoding="utf-8")
        (root / "docs" / "adr").mkdir(parents=True)
        (root / "docs" / "adr" / "001-cache.md").write_text("Decision touches `src/app/cache.py`.\n", encoding="utf-8")
        text = module_map.render(root)
        self.assertIn("| `src/app/cache.py` | Cache of fetched pages. | ADR-001 |", text)
        self.assertIn("| `src/app/orphan.py` | （沒有說明） | ⚠️ 沒有紀錄 |", text)

    def test_template_map_is_current(self) -> None:
        """The committed map matches the code (commit refreshes it)."""
        self.assertEqual((TEMPLATE_ROOT / module_map.TARGET).read_text(encoding="utf-8"), module_map.render(TEMPLATE_ROOT))


if __name__ == "__main__":
    unittest.main()
