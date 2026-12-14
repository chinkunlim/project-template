# 本專案專屬規則 (PROJECT_RULES)

> 規則分兩層：`docs/standards/` 的其他文件是**所有專案通用**的規範（由專案模板提供，`agentctl update` 會更新）；
> 本檔是**只適用這個專案**的規則，由這個專案自己維護，模板更新時不會被覆蓋。每次開工都要讀。

## 1. 領域知識與術語

- **母版**：這個資料夾（`01 project_template`）。它本身也是一個用自己產生的專案（見 [ADR-001](../adr/001-template-uses-project-layout.md)）。
- **框架檔案**：每個專案都會拿到、由 `agentctl update` 更新的檔案：`.agents/{bin,hooks,lib,skills}/`、`docs/standards/`（本檔除外）、`scripts/agentctl.py`。在母版改它們，就是在改所有專案。
- **母版自己的程式**：`src/project_template/`（產生器、語言範本 `packs/`、網頁、MCP），以及 `scripts/` 裡的啟動器。不會複製到專案。

## 2. 本專案特有的規則

- 改框架檔案時，同時想清楚**已存在的專案**怎麼拿到這個修改（`scripts/update_all.py`）；改了檔案位置或更新流程，要升 `FRAMEWORK_VERSION`（`.agents/lib/project_config.py`）並同步 `pyproject.toml` 的 `version`。
- 框架檔案只用 Python 標準函式庫（專案可能還沒有 `.venv`）。只有網頁與 MCP 用 FastAPI / MCP。
- `scripts/` 的啟動器只負責把 `src/` 加進 import 路徑並呼叫 `entrypoints`，不放邏輯。
- 改了產生的檔案內容（`packs/`），用 `uv run python -m unittest discover -s tests -t . -b` 跑完整測試；需要網路的實裝測試見 README §7。
- 網頁、JSON API、MCP 三個入口呼叫同一組 `services/template_service.py`；新增功能時三個一起接。

## 3. 和通用規範不同的例外（要寫理由）

- **不跑 `ruff format`、行長 160**：`packs/` 裡大部分是新專案檔案的文字範本，它們的換行就是產生出來的檔案的換行；`packs/` 與 `tests/`（測試資料）不檢查 E501。
- **母版的 log**：母版也遵守核心規則 12，log 在母版 `.env` 的 `DATA_DIR`（預設 `../../projects-data/project_template`）的 `logs/app.log`、`logs/errors.log`，由 `config/logging_setup.py` 設定（和產生的專案相同：run id、輪替檔案、未捕捉例外）。兩個和專案不同的地方：(1) 只看 `TEMPLATE_DATA_DIR` 或母版 `.env` 的 `DATA_DIR`，**不讀繼承來的 `DATA_DIR` 環境變數**（Open WebUI 會 export 一個，母版又要把它從專案指令的環境中移除）；測試用 `TEMPLATE_DATA_DIR` 指到暫存資料夾。(2) 終端機只顯示 WARNING 以上、只有訊息文字（使用者讀的是 `print` 輸出）；指令已經印給使用者看的警告加 `extra=FILE_ONLY`，只寫進 log 檔。每個入口的 `main()` 用 `run_command()` 包起來（記錄開始、結束碼、例外）。MCP stdio 的 stdout 是通訊通道，log 只能寫 stderr 和檔案。
- **`.local/projects.json`**（建立過的專案清單）放在母版內、不進 git，而不是 `DATA_DIR`：它記錄的是這台電腦上的專案位置，跟著母版走。

## 4. 禁止事項

- 不要在 `docs/standards/` 放只適用母版的內容（會被複製到每個專案）；母版專屬的寫在本檔。
- 不要讓 `src/project_template/` 以外的地方 import 母版程式；框架檔案不可依賴 `src/`。

## 5. 本機總控台與各專案網頁啟動速查（免搜尋直跑）

使用者在 Antigravity / Claude Code 要求開啟或關閉母版或子專案網頁時，**直接執行以下單一指令，勿多餘翻找檔案**：

| 需求 | 單一指令 |
|---|---|
| 背景啟動母版總控台（`http://127.0.0.1:8766`，就緒開瀏覽器並立即返回） | `python3 scripts/hub.py start` |
| 關閉總控台（含 `--all` 一併關閉子專案網頁） | `python3 scripts/hub.py stop` / `python3 scripts/hub.py stop --all` |
| 查看總控台與各子專案網頁燈號、PID | `python3 scripts/hub.py status` |
| 啟動並開啟單一專案網頁 | `python3 scripts/hub.py launch <專案名>` |
| 停止單一或全部由總控台啟動的子專案網頁 | `python3 scripts/hub.py stop-project <專案名>` / `python3 scripts/hub.py stop-all` |
| 開啟 / 關閉總控台 macOS 登入自動常駐（`launchd`） | `python3 scripts/hub.py autostart on` / `python3 scripts/hub.py autostart off` |
| 從母版直接更新子專案 AST + Graphify 圖譜 | `python3 scripts/hub.py graphify [專案]`（留空 = 全部追蹤專案；加 `--include-master` 含母版） |
| 從母版直接掃描子專案架構合規分數 | `python3 scripts/hub.py scan [專案]`（留空 = 全部追蹤專案） |
| 從母版直接新增建議到專案的 `TEMPLATE_FEEDBACK.md` | `python3 scripts/hub.py feedback-add <專案> "<建議內容>"`（可填 `master`） |

目前作用中（Active）追蹤專案的固定埠號與實際啟動指令（總控台按需背景喚起，閒置不佔記憶體）：

- `01 project_template` 總控台 (`http://127.0.0.1:8766`)：`python3 scripts/hub.py start`（或前景 `python3 scripts/web_ui.py`）
- `literature-parser` (`http://127.0.0.1:8767`)：`uv run literature-parser web --port 8767 --no-open`
- `notebooklm-batch-studio` (`http://127.0.0.1:8768`)：`uv run notebooklm-batch-studio-web`
- `video-studio` (`http://127.0.0.1:8772`)：`uv run video-studio-api`
- `literature-fetch` (`8765`)、`note-studio` (`8771`) 已於 `.local/projects.json` / `.agents/project.toml` 標記為 `terminated`（整併至 `notebooklm-batch-studio`），總控台會依 `tracked_projects()` 自動排除；`ndhu-course-rush` 為純 CLI 專案。
- 日誌與 PID 存放位置：`<DATA_DIR>/hub/`（不進 git）
