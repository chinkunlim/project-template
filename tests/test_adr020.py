#!/usr/bin/env python3
"""ADR-020: no other web page may call the hub's write API by default; --allow-origin opens one on purpose."""

from __future__ import annotations

import logging
import sys
import unittest
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
sys.path.insert(0, str(TEMPLATE_ROOT / "tests"))

from project_template.entrypoints.web_ui import OPEN_WEBUI, create_app  # noqa: E402
from test_web_launcher import _asgi_call  # noqa: E402

logger = logging.getLogger(__name__)


class OriginDefaultTest(unittest.TestCase):
    """Default closed, opt-in open."""

    def test_open_webui_origin_is_refused_by_default(self) -> None:
        """A write from http://127.0.0.1:8080 is 403 unless that origin was allowed."""
        status, _, _ = _asgi_call(create_app(8766), "POST", "/api/data-preview", body={},
                                  headers={"Origin": OPEN_WEBUI})
        self.assertEqual(status, 403)
        status, _, _ = _asgi_call(create_app(8766, origins=[OPEN_WEBUI]), "POST", "/api/data-preview", body={},
                                  headers={"Origin": OPEN_WEBUI})
        self.assertNotEqual(status, 403)

    def test_the_hub_page_itself_still_writes(self) -> None:
        """The hub's own origin keeps working."""
        status, _, _ = _asgi_call(create_app(8766), "POST", "/api/data-preview", body={},
                                  headers={"Origin": "http://127.0.0.1:8766"})
        self.assertNotEqual(status, 403)


if __name__ == "__main__":
    unittest.main()
