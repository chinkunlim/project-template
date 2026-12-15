# 系統架構 (Architecture)

> 手動維護本檔的「系統概覽」；以下報告由工具自動產生，請勿手動修改。

| 文件 | 內容 | 產生方式 |
|---|---|---|
| [`PROJECT_TREE.md`](PROJECT_TREE.md) | 完整目錄樹 | `agentctl sync` / 每次 commit |
| `GRAPH_REPORT.md` | 模組依賴圖、分層檢查、函式大小 | 需要時 `agentctl graph`（不進 git） |
| `AGENT_AUDIT_REPORT.md` | 各 Agent 的 commit 與任務 | 需要時 `agentctl audit`（不進 git） |

## 系統概覽

母版用自己的結構：框架檔案放在專案會拿到它們的同一個位置，母版自己的程式在 `src/project_template/`。

```text
scripts/*.py（啟動器：agentctl、hub、web_ui、template_mcp、init_project、migrate_project、update_all、collect_feedback、sync_skills）
  └─ entrypoints/   init_cli、migrate_cli、feedback_cli、update_all_cli、skills_sync_cli、hub_cli（指令列）
                    web_ui + web_routes + web_launcher_routes + linkage_routes（FastAPI 網頁、JSON API、/mcp）、
                    template_mcp + template_mcp_hub（MCP stdio / HTTP）、openwebui_tool
       └─ services/ scaffold（建立專案）、migration（遷移舊專案）、update_all（更新所有專案）、
                    feedback（彙整與跨專案讀寫改進建議）、template_service + project_inspector（共用動作與掃描）、
                    web_launcher + web_process + hub_manager（總控台與子專案按需啟停）
            └─ packs/    各語言與附加功能起始檔案（api_pack/api_templates、python_pack/python_config_templates、
                         stack_config/stack_files、migration_plan/migration_render、db/ollama/evals/mobile/gas/go/rust/web/dx）
                 └─ adapters/ project_registry（.local/projects.json）
                      └─ config/   settings（路徑、環境變數）、framework（.agents/lib）、runtime（uv 暫存環境）、logging_setup
```

- **建立專案**：`scaffold.scaffold_project()` 寫入專案文件（`packs/`）、依 `framework_file_map()` 同路徑複製框架檔案、產生語言範本、寫 `.agents/framework.lock`、`git init` 並 commit。
- **更新專案**：`update_all` 對每個專案執行母版的 `.agents/bin/update_framework.py --project <專案>`，依 `framework.lock` 只更新專案沒改過的檔案。
- **總控台與母版⇄子專案連動**：`hub_manager` 與 `web_launcher` 以 `DATA_DIR/hub/` 隔離管理子專案行程 PID/log；`linkage_routes`、`template_mcp_hub` 與 `hub_cli` 提供免切換資料夾的 Graphify 刷新、健康掃描與 `TEMPLATE_FEEDBACK.md` 雙向讀寫。
- **外部服務**：只有本機：git、uv（`uv lock`、網頁與 MCP 的暫存環境）、`gh`（推送）。網頁只綁 `127.0.0.1`。

## 分層

見 `.agents/project.toml` 的 `[architecture] layers` 與 [`architecture/layers.md`](../standards/architecture/layers.md)。

## OWASP Top 10 對照

> 規則見 [`security/owasp_top10.md`](../standards/security/owasp_top10.md)。母版本身是 CLI、本機總控台網頁（FastAPI，`scripts/hub.py`）與 MCP 伺服器（`scripts/template_mcp.py`），只在這台電腦使用。

| 類別 | 本專案的做法 | 相關紀錄 | 缺口 |
|---|---|---|---|
| A01 存取控制 | 總控台只綁 127.0.0.1；會改檔案的 MCP 工具要 `confirm`；專案路徑經登記清單解析 | SPEC-001、SPEC-002 | 無（不提供遠端存取） |
| A02 安全設定 | `.env` 600、`.gitignore` 排除秘密、`security_check` 每次 `check` 執行 | SPEC-003 R2 | 總控台網頁尚未套用 `--with web` 的嚴格 CSP |
| A03 供應鏈 | uv.lock 鎖版；CI 的 pip-audit、授權檢查；actions 鎖 SHA、權限唯讀 | SPEC-003 R2.7 | 無 |
| A04 加密 | 不保存任何帳密；推送前掃描秘密 | ISSUE-007、ISSUE-008 | 無 |
| A05 注入 | 子程序一律用參數清單；不組 SQL | — | 無 |
| A06 不安全的設計 | 改其他專案的動作都先預覽（dry-run、`confirm`）；規格寫「不做什麼」 | SPEC-003 | 無 |
| A07 身分驗證 | 只在本機使用，不提供登入 | — | 不適用（遠端存取需另開規格） |
| A08 完整性 | 框架更新以雜湊判斷，不覆蓋專案改過的檔案；發布用版本標籤 | ADR-001 | 無 |
| A09 日誌與警示 | 模組 logger、run id、log 遮蔽；規則命中紀錄（`docs stats`） | SPEC-003 R8.26 | 無 |
| A10 例外處理 | 禁止空的 except、技術債上限（`broad_excepts` 2） | SPEC-003 R2.6、R6.3 | 無 |

## Twelve-Factor 對照

> 規則見 [`architecture/twelve_factor.md`](../standards/architecture/twelve_factor.md)。

| 條目 | 結論與理由 |
|---|---|
| I 程式碼庫 | 照做 |
| II 依賴 | 照做（uv，禁止全域安裝） |
| III 設定 | 照做（`.env` 只由 config 層讀） |
| IV 外部服務 | 照做（GitHub 經 `gh`，Ollama 位址在設定） |
| V 建置、發布、執行 | 調整：沒有建置步驟，發布用版本標籤與 `finish --tag` |
| VI 程序 | 調整：狀態在 DATA_DIR 與各專案的檔案 |
| VII 綁定埠 | 照做（127.0.0.1:8766） |
| VIII 並行 | 不適用：單人本機工具 |
| IX 可隨時丟棄 | 照做（總控台可隨時停止與重啟） |
| X 開發與正式一致 | 照做（測試在暫存資料夾產生真的專案） |
| XI 日誌 | 調整：寫到 DATA_DIR/logs/ |
| XII 管理工作 | 照做（`agentctl`、`hub.py` 指令） |
