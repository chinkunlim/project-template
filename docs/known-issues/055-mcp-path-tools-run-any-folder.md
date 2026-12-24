# ISSUE-055：MCP 的路徑參數工具會執行任意資料夾的程式，且不需要 confirm

- **狀態**：🔴 未解決 (Open)
- **發現日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

`run_project_command(project="/任意路徑", command="status")` 標為唯讀、不需要 confirm，卻會執行那個資料夾的 `scripts/agentctl.py`。2026-12-24 實測：在 scratchpad 放一個會寫 `PWNED` 檔的 `scripts/agentctl.py`，呼叫後檔案出現。`refresh_project_graphify` 同樣接受絕對路徑並執行 `agentctl graph`；`refresh_remote_status` 在任意資料夾跑 `git fetch`（惡意 repo 的 `.git/config` 可讓 git 執行指令）。

- **影響範圍**：AI 助手被外部內容誘導（「幫我看一下 /Users/x/Downloads/repo 的狀態」）時，可以在沒有使用者確認的情況下執行陌生程式碼；`migrate_project` 要處理的舊專案也屬於這類不可信資料夾。

## 2. 根本原因

`template_service.project_command_steps()` 只檢查 `scripts/agentctl.py` 存在就執行，`template_mcp.py` 只對 `WRITE_COMMANDS` 要求 confirm；把「讀取」與「執行專案的程式」混為一談。`project_inspector.graphify_steps()`、`fetch_steps()` 也直接接受 `require_dir()` 通過的任何路徑。

## 3. 修正或規避方式

尚未修正（2026-12-24 深度檢查發現，待使用者決定修正方式）。

## 4. 防回歸

TODO（必填）: 對應的測試檔與測試名稱，並確認還原修正後這個測試會失敗。狀態標「已根治」前必須填好。
