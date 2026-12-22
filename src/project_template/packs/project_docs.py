"""Project documents every new project starts with: AGENTS.md, README.md, CHANGELOG.md, the handoff board.

Purpose:
    `services/scaffold.py` writes these files when it creates a project. The long texts are
    module-level templates (`AGENTS_TEMPLATE`, `README_TEMPLATE`) filled with `str.format()`, so the
    functions only decide which stack-specific sentences apply.
"""
from __future__ import annotations

import datetime as dt
import logging
from typing import Any

from project_template.packs.common import slugify_package_name

logger = logging.getLogger(__name__)

AGENTS_TEMPLATE = """# AGENTS.md — {project_name}

> {description}
>
> 本檔與 [`.agents/project.toml`](.agents/project.toml) 是 Claude Code 與 Antigravity 的唯一規則來源（母版的 ADR-007）；`CLAUDE.md`、`GEMINI.md` 由 `python3 scripts/agentctl.py sync` 產生，請勿直接修改。

<!-- RULES_START -->
## 1. 開工

- 每次對話先執行 `python3 scripts/agentctl.py status --brief`，再讀 [`PROJECT_RULES.md`](docs/standards/PROJECT_RULES.md)。
- 使用者的說法對應哪個指令：`python3 scripts/agentctl.py help <說法>`（例：`help 收工`）。能用指令完成的事直接執行並貼出結果。

## 2. 規則衝突時的優先順序

使用者當下的明確指令（和 Accepted 的 ADR 衝突時先停下來問）＞ `docs/adr/` 的 ADR ＞ `PROJECT_RULES.md` ＞ 本檔核心規則 ＞ `docs/standards/` ＞ skill 內文。

## 3. 核心規則

- **RULE-CORE-001**：每個程式檔開頭寫用途；每個函數／類別寫功能、每個參數與回傳值。[檢查：review_guard:docs]
- **RULE-CORE-002**：不能只說「已完成／已修好」，要貼出測試或指令的實際輸出。[人工]
- **RULE-CORE-003**：動手前看 `docs/adr/` 中 Accepted 的決策；指令或做法和它衝突時停下來問（`commit`、`check --changed` 會列出改到的檔案相關的 ADR）。[檢查：commit:adr_hints]
- **RULE-CORE-004**：找到錯誤根因立刻寫 ISSUE，做了架構取捨立刻寫 ADR（`agentctl issue new`／`adr new`，改狀態用 `issue status`／`adr status`）；沒有紀錄的修正與決策 commit 會被擋下，真的不需要時寫 `--no-issue`／`--no-adr "原因"`。[檢查：commit:record_gate]
- **RULE-CORE-005**：API key、token 只放 `.env`，只在 `config` 層讀取；憑證檔放 `~/.config/<專案>/`（權限 600）。[檢查：review_guard:security, pre-commit:secrets, pre-commit:credential_files]
- **RULE-CORE-006**：輸入、輸出、資料庫、log 放 `.env` 的 `DATA_DIR`（專案資料夾外），程式透過 config 取得路徑。[檢查：pre-commit:data_files]
- **RULE-CORE-007**：依 `[architecture] layers` 單向分層，上層可依賴下層，反之禁止。[檢查：review_guard:layer, build_graph:layers]
- **RULE-CORE-008**：Python 只用 `uv add`／`uv run`，Node 只用 `pnpm add`／`pnpm exec`；禁止 `pip install`、`npm`、`npx`、全域安裝與 `sudo`。[檢查：setup_env:imports]
- **RULE-CORE-009**：本機服務只綁 `127.0.0.1`，網址寫 `http://127.0.0.1:<port>`。{mobile_rule}[檢查：scan:iron_laws]
- **RULE-CORE-010**：完成可通過測試的修改就用 `agentctl commit`，訊息用英文；未經同意不 push，「收工」代表同意推送。[檢查：auto_commit:english, pre-push:consent]
- **RULE-CORE-011**：「以後每個專案都要這樣」寫進 `docs/TEMPLATE_FEEDBACK.md`；只適用本專案的寫進 `PROJECT_RULES.md`。[人工]
- **RULE-CORE-012**：有函式的程式檔建立模組 logger；記錄開始與結束、外部呼叫、跳過與重試、例外，不記秘密與個資。{log_how}。[檢查：review_guard:logging]
- **RULE-CORE-013**：使用者要網頁、API 或給 AI 工具用時，先依 [`LOCAL_AI_ENVIRONMENT.md`](docs/standards/LOCAL_AI_ENVIRONMENT.md) §2 確認需求，再用 FastAPI，同一組 `services` 接 HTTP、MCP、網頁三個入口；改資料的 MCP 工具要有 `confirm`{integrations_link}。[人工]
- **RULE-CORE-014**：專案最後要能一鍵安裝與平滑更新，不覆蓋使用者設定與資料。[檢查：scan:iron_laws, scale:files]
- **RULE-CORE-015**：檢查回報的任何警告或錯誤，當次就修正，不忽略、不延後（`[quality] warnings_fail = true` 時警告也讓 `check` 不通過）。[檢查：review_guard:strict]
- **RULE-CORE-016**：任務卡標工作規模（`task create --scope`）：`feature` 修 bug／重構走 TDD；`module` 新功能、改 API／資料結構／MCP、跨模組先寫 `docs/specs/` 規格再 BDD → TDD；`system` 改分層、部署、安裝更新或發版，另加多角色計畫與完成定義。[檢查：scale:scope]
<!-- RULES_END -->

## 4. 索引

- 規範：[`docs/standards/STANDARDS.md`](docs/standards/STANDARDS.md)（由 skill 依任務載入，不需一次讀完）；單一規則：`agentctl docs show RULE-…`。
- Skills：`.agents/skills/`（Claude Code 與 Antigravity 自動載入）。
- 文件放哪裡：決策 `docs/adr/`、問題 `docs/known-issues/`、規格 `docs/specs/`、架構與目錄樹 `docs/architecture/`、交接 `.agents/handoff/LATEST.md`、任務卡 `.agents/tasks/`、資料 `DATA_DIR`。
"""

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


def build_agents_md(project_name: str, description: str, languages: list[str] | None = None) -> str:
    """Render the root `AGENTS.md` (rules every agent reads first).

    Args:
        project_name: Project name shown in the title.
        description: One-line project description.
        languages: Base stack plus add-ons; stack-specific sentences are added only when they apply.

    Returns:
        Markdown text (≤ 4,000 characters, SPEC-003 R8.6).
    """
    langs = languages or []
    integrations_link = "（各工具怎麼接：[`docs/INTEGRATIONS.md`](docs/INTEGRATIONS.md)）" if "api" in langs else ""
    integrations_row = (
        "\n| 讓 AI 工具使用本專案（Open WebUI、Claude Code、Antigravity、OpenCode…） | `docs/INTEGRATIONS.md`、`.mcp.json` 等設定檔 | 建立專案時產生 |"
    ) if "api" in langs else ""
    mobile_rule = (
        "手機 App 預設在 iOS 模擬器 / Android 模擬器測試（`adb reverse` 轉接後端 port）；用真的手機時只用 `expo start --tunnel`，"
        "後端不開放到網路（見 `mobile/MOBILE.md`）。"
    ) if "mobile" in langs else ""
    log_how = "；".join(part for part in (
        "Python 每個模組用 `logger = logging.getLogger(__name__)`，只有 entrypoints 可 `print`，log 檔在 `DATA_DIR/logs/`，用 run id 追蹤一次執行"
        if "python" in langs else "",
        "Node 每個模組用 `const logger = createLogger(\"<模組>\")`（`src/config/logger.js`，entrypoint 呼叫 `setupLogging(config)`）" if "node" in langs else "",
        "網頁用 `web/logger.js` 的 `createLogger`" if "web" in langs else "",
        "GAS 在函式內 `var log = createLogger(\"<模組>\")`（`src/Log.js`，不要用 `Logger.log`）" if "gas" in langs else "",
        "手機 App 每個模組 `const logger = createLogger(\"<層>/<模組>\")`" if "mobile" in langs else "",
        "Go 每個 package 用 `func logger() *slog.Logger`（log/slog），`main` 呼叫 `config.SetupLogging`" if "go" in langs else "",
        "Rust 用 `log` crate（`use log::info;`），`main` 呼叫 `logging::setup_logging`" if "rust" in langs else "",
    ) if part) or "依語言使用標準的 logger"
    return AGENTS_TEMPLATE.format(
        project_name=project_name, description=description, mobile_rule=mobile_rule, log_how=log_how,
        integrations_link=integrations_link, integrations_row=integrations_row,
    )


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
