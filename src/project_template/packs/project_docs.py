"""Project documents every new project starts with: README.md, CHANGELOG.md, the handoff board.

Purpose:
    `services/scaffold.py` writes these files when it creates a project. The long texts are
    module-level templates (`README_TEMPLATE`) filled with `str.format()`, so the
    functions only decide which stack-specific sentences apply. `AGENTS.md` is rendered by the
    framework library (`.agents/lib/agents_md.py`, through `config.framework`) because the framework
    updater renders the same file for old projects (SPEC-013 R3).
"""
from __future__ import annotations

import datetime as dt
import logging
from pathlib import Path
from typing import Any

from project_template.config.framework import review_roles
from project_template.packs.common import slugify_package_name, write_file

logger = logging.getLogger(__name__)

README_TEMPLATE = """# {project_name}

{description}

> 請把上面兩行改寫成這個專案的說明（`agentctl finish` 會檢查）。以下是開發環境與日常操作。

## 第一次在這台電腦使用

1. 取得程式（已經在本機就略過）

```bash
git clone <repo-url> && cd {project_name}
```

2. 檢查並修復環境：{doctor_what}

```bash
python3 scripts/agentctl.py doctor --fix
```

3. 打開 `.env` 填入金鑰與設定（`.env` 不會被 commit）{mobile_env_note}。
{install_block}
> 換電腦時：資料不在 git 裡，另外複製整個 `DATA_DIR`（路徑寫在 `.env`）。
> 搬移或改名專案資料夾後：執行一次 `python3 scripts/agentctl.py doctor --fix`（重建記住舊位置的 `.venv`）。
{python_note}
## 確認一切正常

註解、分層、秘密、lint、型別、目錄樹

```bash
python3 scripts/agentctl.py check
```
{test_block}
## 和 AI Agent 一起開發

用 Claude Code、Antigravity、Cursor 等工具打開這個資料夾，Agent 會自動讀 `AGENTS.md`。直接用口語下指令：

| 你說 | Agent 會做 |
|---|---|
| 「開工」「繼續上次的」 | 看交接看板、上次的下一步、未完成的任務 |
| 「新功能：…」 | 建任務卡，寫測試與程式 |
| 「commit」 | 檢查後本機 commit（英文訊息，不會推送） |
| 「去上課」「先暫停」 | 記下進度，下次接著做 |
| 「收工」 | 更新所有文件、測試、寫對話紀錄與摘要、更新交接看板、commit 並推送到 GitHub |
| 「推上去」 | 列出要推送的 commit，等你同意 |
| 「出版本」「專案完成了」 | 完成驗收；`--tag` 時升版並打 tag |

完整對照表見 [`AGENTS.md`](AGENTS.md) §1。

## 常用指令

```bash
python3 scripts/agentctl.py status
```

```bash
python3 scripts/agentctl.py task create "標題" --agent <名字>
```

```bash
python3 scripts/agentctl.py commit --agent <名字>
```

```bash
python3 scripts/agentctl.py closeout --agent <名字>
```

全部子指令

```bash
python3 scripts/agentctl.py --help
```
{guides_block}
## 文件索引

- [`AGENTS.md`](AGENTS.md) — Agent 規則與「文件放哪裡」對照表
- [`.agents/handoff/LATEST.md`](.agents/handoff/LATEST.md) — 交接看板
- `.agents/conversations/` — 每次對話的逐字稿與摘要（本機，不進 git）
- [`docs/adr/DECISIONS.md`](docs/adr/DECISIONS.md) — 架構決策
- [`docs/known-issues/KNOWN_ISSUES.md`](docs/known-issues/KNOWN_ISSUES.md) — 已知問題
- [`docs/specs/SPECS.md`](docs/specs/SPECS.md) — 需求規格
- [`docs/architecture/ARCHITECTURE.md`](docs/architecture/ARCHITECTURE.md) — 系統架構與目錄樹（依賴圖、審計報告需要時用 `agentctl graph` / `agentctl audit` 產生）
- [`docs/standards/PROJECT_RULES.md`](docs/standards/PROJECT_RULES.md) — 本專案特有的規則
- [`CHANGELOG.md`](CHANGELOG.md) — 版本變更
"""


def _utc_now() -> str:
    """Return the current UTC time for document headers.

    Returns:
        Timestamp such as `2026-10-19 08:30 UTC`.
    """
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


README_GUIDES = (
    ("web", "web/WEB.md", "網頁前端（本機預覽）"),
    ("gas", "gas/GAS.md", "Google Apps Script（測試、打包、clasp 推送）"),
    ("mobile", "mobile/MOBILE.md", "手機 App（Expo：模擬器、實機 tunnel、上架）"),
    ("api", "src/{pkg}/entrypoints/http/API.md", "HTTP API（FastAPI，啟動與 /docs）"),
    ("db", "alembic/DB.md", "資料庫（SQLAlchemy + Alembic：改資料表的流程）"),
    ("ollama", "docs/PROMPT_TEMPLATES.md", "本機模型的 prompt 版本"),
    ("evals", "evals/EVALS.md", "輸出品質評估"),
)


def _readme_env_phrases(langs: list[str]) -> tuple[str, str, str]:
    """Compute doctor/install/python environment phrases for `README.md`.

    Args:
        langs: Active stack and add-on language identifiers.

    Returns:
        Tuple of `(doctor_what, install_what, python_note)`.
    """
    has_js = bool({"node", "gas", "mobile"} & set(langs))
    tools = [
        name for name, needed in (
            ("uv", "python" in langs),
            ("Node / pnpm", has_js),
            ("Xcode / Android SDK", "mobile" in langs),
        ) if needed
    ]
    mobile_env = " 與 `mobile/.env`" if "mobile" in langs else ""
    doctor_what = f"啟用 git hook、建立 `.env`{mobile_env}、建立 DATA_DIR、檢查 {'、'.join(tools)}（只修這個專案，不安裝全域工具）"
    install_items = [
        label for label, needed in (
            ("uv sync（專案內 `.venv/`）", "python" in langs),
            ("pnpm install（各資料夾內的 `node_modules/`）", has_js),
        ) if needed
    ]
    python_note = (
        "\n新增 Python 套件：`uv add <套件>`（開發工具 `uv add --dev <套件>`）；執行程式：`uv run ...`。"
        "Python 版本由 uv 依 `.python-version` 自動下載，不會動到主機的 Python / pip。\n"
        if "python" in langs
        else ""
    )
    return doctor_what, "、".join(install_items), python_note


def _readme_optional_blocks(settings: dict[str, Any], install_what: str, guides: list[str]) -> tuple[str, str, str]:
    """Render conditional install, test, and guide Markdown sections for `README.md`.

    Args:
        settings: Output of `project_settings()`.
        install_what: Joined dependency-install phrase (empty if none).
        guides: Bulleted Markdown links to stack/add-on guides.

    Returns:
        Tuple of `(install_block, test_block, guides_block)`.
    """
    test_cmd = settings.get("test")
    test_block = f"\n專案測試\n\n```bash\n{test_cmd}\n```\n" if test_cmd else ""
    install_block = (
        f"\n4. 安裝依賴：{install_what}\n\n```bash\npython3 scripts/agentctl.py setup --install\n```\n"
        if install_what
        else ""
    )
    guides_block = "\n## 各部分說明\n\n" + "\n".join(guides) + "\n" if guides else ""
    return install_block, test_block, guides_block


def build_readme_md(project_name: str, description: str, settings: dict[str, Any] | None = None) -> str:
    """Render the starter `README.md` for humans: setup on a new computer, daily use, guides.

    Args:
        project_name: Project name.
        description: One-line project description.
        settings: Output of `project_settings()` (languages and test command); None for a minimal README.

    Returns:
        Markdown text.
    """
    settings = settings or {"languages": [], "test": ""}
    langs = settings["languages"]
    pkg = slugify_package_name(project_name)
    doctor_what, install_what, python_note = _readme_env_phrases(langs)
    guides = [
        f"- [`{path.format(pkg=pkg)}`]({path.format(pkg=pkg)}) — {desc}"
        for key, path, desc in README_GUIDES
        if key in langs[1:]
    ]
    if langs[:1] == ["gas"]:
        guides.insert(0, "- [`GAS.md`](GAS.md) — Google Apps Script（測試、打包、clasp 推送）")
    install_block, test_block, guides_block = _readme_optional_blocks(settings, install_what, guides)
    mobile_env_note = "；App 的設定在 `mobile/.env`（會打包進 App，不放秘密）" if "mobile" in langs else ""
    return README_TEMPLATE.format(
        project_name=project_name,
        description=description,
        doctor_what=doctor_what,
        mobile_env_note=mobile_env_note,
        install_block=install_block,
        python_note=python_note,
        test_block=test_block,
        guides_block=guides_block,
    )


def build_changelog_md(project_name: str, framework_version: str) -> str:
    """Render the initial `CHANGELOG.md`.

    Args:
        project_name: Project name.
        framework_version: Template framework version the project starts with.

    Returns:
        Markdown text with the `0.1.0` entry.
    """
    return f"""# Changelog

All notable changes to **{project_name}** are documented here
(format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions: [SemVer](https://semver.org/)).

## [Unreleased]

## [0.1.0] - {dt.date.today().isoformat()}
### Added
- Initial project scaffold (framework v{framework_version}).
"""


def build_changelog_readme() -> str:
    """Render `changelog.d/_TEMPLATE.md`: what the fragment folder is for and the format (SPEC-008 R8).

    Returns:
        Markdown text; the same text `.agents/lib/changelog_fragments.py` writes when the folder is missing.
    """
    return (
        "# changelog.d 片段範本\n\n"
        "每個變更一個片段檔，由 `agentctl commit` 自動建立；`agentctl finish --tag` 發版時合併進\n"
        "`CHANGELOG.md` 並刪除（SPEC-008、ADR-010）。平行工作的 session 各寫各的檔案，不會衝突。\n\n"
        "格式：第一行 `### Added|Changed|Fixed|...`，第二行 `- 摘要`。請勿手動合併。\n\n"
        "```markdown\n### Added\n- feat(scope): what changed (by `@agent`)\n```\n"
    )


def build_handoff_md(framework_version: str) -> str:
    """Render the initial `.agents/handoff/LATEST.md`.

    Args:
        framework_version: Template framework version the project starts with.

    Returns:
        Markdown text in the format maintained by `agent_task.py`.
    """
    now = _utc_now()
    return f"""# 🤝 Agent 狀態看板與交接紀錄 (`LATEST.md`)

> **AI Agent 開工必讀**：進入對話時請先閱讀下方「即時狀態看板」，確認上一位 Agent 的完成進度、待接手任務 (`handed_off`) 與注意事項；詳細過程請看本機的 `.agents/conversations/`。

<!-- LIVE_STATE_START -->
## 📊 即時狀態看板 (Live Snapshot)

> 分支與最新 commit 不寫在這裡（每次 commit 都會變，平行工作會衝突；SPEC-008 R6），請執行 `agentctl status`。

### 🎯 進行中 / 待接手任務 (Active & Handed-Off Tasks)

> 目前無進行中或待接手任務。可執行 `python3 scripts/agentctl.py task create "任務名稱" --agent <name>` 建立任務。

<!-- LIVE_STATE_END -->

## 📜 交接與活動時間軸 (Handoff & Activity Timeline)

### [{now}] Initial Bootstrap (by `init_project`)
- **狀態**: 專案已初始化（框架 v{framework_version}）。
- **下一步**: 檢視 `.agents/project.toml`，再用 `agentctl task create` 建立第一個任務。
"""


def write_plans(target_dir: Path, project_name: str) -> None:
    """Copy the plan template and write the kickoff plan (SPEC-003 R4.7, SPEC-023 R6).

    Args:
        target_dir: Project folder (the framework is still inside it at this point).
        project_name: Project name, used in the kickoff plan's title.
    """
    plan_template = target_dir / ".agents" / "skills" / "multi-role-plan" / "assets" / "_PLAN_TEMPLATE.md"
    if plan_template.is_file():  # projects may edit their own copy
        write_file(target_dir / "docs" / "plans" / "_PLAN_TEMPLATE.md", plan_template.read_text(encoding="utf-8"))
    if not review_roles.has_kickoff(target_dir):  # every project starts with a plan from every role
        write_file(target_dir / "docs" / "plans" / "001-kickoff.md", review_roles.kickoff_plan(f"{project_name} 啟動計畫", "001"))
    logger.info("plans written for %s", project_name)
