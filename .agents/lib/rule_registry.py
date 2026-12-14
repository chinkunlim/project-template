"""Registry of automated checks and the rule IDs they enforce (SPEC-003 R8.4, R8.17, R8.26).

Purpose:
    Every rule written in `AGENTS.md` or `docs/standards/` carries an ID such as `RULE-CORE-001`
    and a tag naming the check that enforces it (`[檢查：review_guard:docs]`) or `[人工]`.
    This module is the single list of valid check names. `docs_tool.py lint` validates tags
    against it; `review_guard.py` and the git hooks use it to print the rule ID and the fix
    with every finding, and to append rule hits to `DATA_DIR/logs/rule-hits.jsonl`.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

# check name -> (rule ID, how to fix)
CHECKS: dict[str, tuple[str, str]] = {
    "review_guard:docs": ("RULE-CORE-001", "補上檔案開頭用途說明、函式說明與每個參數（Python 用 Args:，JS 用 @param）"),
    "review_guard:security": ("RULE-CORE-005", "把秘密移到 .env，只在 config 層讀取"),
    "review_guard:layer": ("RULE-CORE-007", "改由上層注入依賴，或把讀環境變數移到 config 層"),
    "review_guard:logging": ("RULE-CORE-012", "在檔案開頭加 `logger = logging.getLogger(__name__)`"),
    "review_guard:size": ("RULE-CODE-010", "依職責拆成較小的函式或子模組"),
    "review_guard:params": ("RULE-CODE-011", "把多個參數改成一個資料物件（dataclass）"),
    "review_guard:nesting": ("RULE-CODE-012", "改用 early return 降低巢狀層數"),
    "review_guard:surgical": ("RULE-CODE-013", "不要刪除既有註解；搬移程式時原樣保留註解"),
    "review_guard:project_rule": ("RULE-ARCH-003", "依 .agents/project.toml 的 [project_rules] 修正"),
    "review_guard:syntax": ("RULE-CORE-015", "先修正語法錯誤"),
    "build_graph:layers": ("RULE-CORE-007", "改由上層注入依賴，下層不可 import 上層"),
    "pre-commit:secrets": ("RULE-CORE-005", "把秘密移到 .env，只在 config 層讀取"),
    "pre-commit:credential_files": ("RULE-CORE-005", "憑證檔放 ~/.config/<專案>/（權限 600），不要加入 git"),
    "pre-commit:data_files": ("RULE-CORE-006", "資料檔放 .env 的 DATA_DIR，不要加入 git"),
    "pre-push:consent": ("RULE-CORE-010", "先列出未推送的 commit 並取得使用者同意"),
    "auto_commit:english": ("RULE-CORE-010", "commit 訊息改用英文"),
    "setup_env:imports": ("RULE-CORE-008", "用 `uv add` / `pnpm add` 宣告依賴"),
    "scan:records": ("RULE-COLLAB-001", "用 `agentctl commit` 與 `agentctl task` 更新看板與任務卡"),
    "scan:iron_laws": ("RULE-CORE-014", "補上一鍵安裝與更新方式"),
    "docs_lint": ("RULE-DOCS-001", "依 `agentctl docs lint` 的訊息修正規範文件"),
}

# Prefix of a review_guard message -> check name
PREFIX_TO_CHECK: dict[str, str] = {
    "[Docs]": "review_guard:docs", "[Security]": "review_guard:security", "[Layer]": "review_guard:layer",
    "[Logging]": "review_guard:logging", "[Size]": "review_guard:size", "[Params]": "review_guard:params",
    "[Nesting]": "review_guard:nesting", "[Surgical]": "review_guard:surgical",
    "[Project Rule]": "review_guard:project_rule", "語法錯誤": "review_guard:syntax",
}


def check_for_message(msg: str) -> str:
    """Find the check name a review_guard message belongs to.

    Args:
        msg: Finding message such as `[Docs] 檔案開頭缺少...`.

    Returns:
        Check name, or `""` when the prefix is unknown.
    """
    return next((check for prefix, check in PREFIX_TO_CHECK.items() if msg.startswith(prefix)), "")


def describe(check: str) -> tuple[str, str]:
    """Return the rule ID and fix hint of a check.

    Args:
        check: Check name from `CHECKS`.

    Returns:
        `(rule_id, fix)`; empty strings for unknown checks.
    """
    return CHECKS.get(check, ("", ""))


def hits_file(root: Path) -> Path | None:
    """Locate `DATA_DIR/logs/rule-hits.jsonl`.

    Args:
        root: Project root directory.

    Returns:
        Path of the hits log, or None when DATA_DIR is not configured.
    """
    base = data_dir(root)
    return base / "logs" / "rule-hits.jsonl" if base else None


def data_dir(root: Path) -> Path | None:
    """Resolve DATA_DIR from the environment or the project's `.env` (framework scripts only).

    Args:
        root: Project root directory.

    Returns:
        Absolute DATA_DIR, or None when it is not configured.
    """
    data_dir = os.environ.get("DATA_DIR", "")
    env_file = root / ".env"
    if not data_dir and env_file.exists():
        for line in env_file.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip().startswith("DATA_DIR="):
                data_dir = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not data_dir:
        return None
    path = Path(data_dir).expanduser()
    return path if path.is_absolute() else root / path


def log_rule_hits(root: Path, rule_ids: list[str], source: str) -> int:
    """Append one line per blocked rule (rule ID, source, time only; never code or paths).

    Args:
        root: Project root directory.
        rule_ids: Rule IDs that were hit.
        source: Which tool blocked (e.g. `review_guard`, `pre-commit`).

    Returns:
        Number of lines written (0 when DATA_DIR is not configured).
    """
    target = hits_file(root)
    ids = [r for r in rule_ids if r]
    if target is None or not ids:
        return 0
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        with target.open("a", encoding="utf-8") as fh:
            for rule in ids:
                fh.write(json.dumps({"rule": rule, "source": source, "time": now}, ensure_ascii=False) + "\n")
    except OSError as exc:
        logger.warning("could not record rule hits: %s", exc)
        return 0
    return len(ids)


def main(argv: list[str]) -> int:
    """Record one rule hit from a shell hook: `python3 .agents/lib/rule_registry.py hit <check> [root]`.

    Args:
        argv: Command-line arguments (without the program name).

    Returns:
        Process exit code (always 0: logging never blocks a hook).
    """
    if len(argv) >= 2 and argv[0] == "hit":
        root = Path(argv[2]) if len(argv) > 2 else Path.cwd()
        rule, _fix = describe(argv[1])
        log_rule_hits(root, [rule], argv[1].split(":", 1)[0])
    return 0


if __name__ == "__main__":
    import sys

    raise SystemExit(main(sys.argv[1:]))
