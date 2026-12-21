"""Routes that serve the hub page itself: index.html, its ES modules and stylesheets (SPEC-006 R2).

Purpose:
    Kept apart from the JSON API in `web_routes.py`. The page is `no-store`; modules and stylesheets
    are `no-cache` (revalidated on every load, so an update never leaves an old file in the browser).
    Only plain lowercase names inside `web/` are served, so no request can reach another folder.
    Security headers (strict CSP) are added for every response by `web_ui.add_security_headers`.
"""
from __future__ import annotations

import logging
import re

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from project_template.config.settings import WEB_PAGE

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/", include_in_schema=False)
def page() -> FileResponse:
    """Serve the page.

    Returns:
        index.html.
    """
    return FileResponse(WEB_PAGE, headers={"Cache-Control": "no-store"})


# Page modules and styles served from web/ (SPEC-006 R2): plain names only, so no path can leave the folder.
PAGE_FILE_RE = re.compile(r"^[a-z][a-z0-9-]*$")
PAGE_FILE_TYPES = {"js": "text/javascript", "css": "text/css"}


def page_file(name: str, ext: str) -> FileResponse:
    """Serve one page module or stylesheet, revalidated on every load.

    Args:
        name: File name without extension (lowercase letters, digits and dashes).
        ext: `js` or `css`.

    Returns:
        The file.

    Raises:
        HTTPException: 404 when the name is not allowed or the file does not exist.
    """
    path = WEB_PAGE.with_name(f"{name}.{ext}")
    if not PAGE_FILE_RE.match(name) or not path.is_file():
        logger.info("page file not found: %s.%s", name, ext)
        raise HTTPException(status_code=404, detail="Not Found")
    return FileResponse(path, media_type=PAGE_FILE_TYPES[ext], headers={"Cache-Control": "no-cache"})


@router.get("/{name}.js", include_in_schema=False)
def page_script(name: str) -> FileResponse:
    """Serve a page module such as /app.js (ES module).

    Args:
        name: Module name.

    Returns:
        The module.
    """
    return page_file(name, "js")


@router.get("/{name}.css", include_in_schema=False)
def page_styles(name: str) -> FileResponse:
    """Serve a page stylesheet such as /app.css.

    Args:
        name: Stylesheet name.

    Returns:
        The stylesheet.
    """
    return page_file(name, "css")
