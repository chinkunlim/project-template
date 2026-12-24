# ISSUE-055：MCP 的路徑參數工具會執行任意資料夾的程式，且不需要 confirm

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

`run_project_command(project="/任意路徑", command="status")` 標為唯讀、不需要 confirm，卻會執行那個資料夾的 `scripts/agentctl.py`。2026-12-24 實測：在 scratchpad 放一個會寫 `PWNED` 檔的 `scripts/agentctl.py`，呼叫後檔案出現。`refresh_project_graphify` 同樣接受絕對路徑並執行 `agentctl graph`；`refresh_remote_status` 在任意資料夾跑 `git fetch`（惡意 repo 的 `.git/config` 可讓 git 執行指令）。

- **影響範圍**：AI 助手被外部內容誘導（「幫我看一下 /Users/x/Downloads/repo 的狀態」）時，可以在沒有使用者確認的情況下執行陌生程式碼；`migrate_project` 要處理的舊專案也屬於這類不可信資料夾。

## 2. 根本原因

`template_service.project_command_steps()` 只檢查 `scripts/agentctl.py` 存在就執行，`template_mcp.py` 只對 `WRITE_COMMANDS` 要求 confirm；把「讀取」與「執行專案的程式」混為一談。`project_inspector.graphify_steps()`、`fetch_steps()` 也直接接受 `require_dir()` 通過的任何路徑。

## 3. 修正或規避方式

- `project_inspector.trusted_projects()`：只有母版本身、預設專案資料夾（母版的上一層）下的專案與登記清單算「追蹤中」；呼叫者給的 `folder` 不算，因為外部內容可以指定它。
- `require_trusted()`／`UntrustedFolderError`：`project_command_steps`、`fetch_steps`（在執行 `git remote` 之前）、`graphify_steps` 多一個 `confirmed` 參數，未確認又碰到不在追蹤清單的資料夾就拒絕。
- MCP：`run_project_command`、`refresh_remote_status`、`refresh_project_graphify` 沒有 `confirm=True` 時回「Not run yet」並請助手先問使用者；HTTP 的 `/api/project-command`、`/api/fetch`、`/api/projects/graphify` 照 `confirm` 傳入（不在清單時回 400）。
- CLI 與母版自己的流程預設 `confirmed=True`，行為不變。

## 4. 防回歸

`tests/test_issue055.py` 的 `UntrustedFolderTest`（放一個會寫檔的 `scripts/agentctl.py`，未確認時不執行；追蹤中的專案照常執行）、`tests/test_master_linkage.py` 的 `test_overview_tasks_graphify_and_commands`（HTTP graphify 未確認回 400）。

## 相關文件

- [SPEC-022](../specs/022-structural-hardening.md)
