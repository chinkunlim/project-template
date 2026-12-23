# ISSUE-050：框架 deny 清單的管線規則比對不到，`curl … | sh` 沒被擋

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`R-28`（驗證 [SPEC-019](../specs/019-prompt-injection-defenses.md) 的 deny 清單）

## 1. 現象

v3.21.0 的框架 deny 清單有 `Bash(curl * | sh)`、`Bash(curl * | bash)`、`Bash(wget * | sh)`、`Bash(wget * | bash)` 四條，用來擋「下載後直接執行」。

- **錯誤訊息**：沒有錯誤，該擋的沒擋。
- **重現步驟**：在套用 v3.21.0 deny 清單的 Claude Code session 執行 `echo | sh` → 照常執行（exit=0）。
- **影響範圍**：v3.21.0 更新過的專案（母版與 6 個專案）。`curl … | sh` 本 session 有被擋，但那是 auto mode 的檢查，不是這幾條規則；沒開 auto mode 時沒有保護。另外 `Read(./.env)` 只比對專案根目錄的 `.env`，子資料夾（例如 `web/.env`）不受保護。

## 2. 根本原因

Claude Code 比對 Bash 規則前，會先把複合指令依 `|`、`&&`、`;` 等拆成子指令，再逐一比對（[文件](https://code.claude.com/docs/en/permissions)：deny 規則在任何子指令符合時生效）。`curl x | sh` 拆成 `curl x` 和 `sh` 兩個子指令，沒有一個等於整條 `curl * | sh`，所以規則裡含 `|` 的寫法永遠比對不到。`.agents/lib/agent_permissions.py` 的 `FRAMEWORK_DENY` 是照「整串指令」的想法寫的。

`./path` 在 Read 規則裡是「相對目前資料夾的那一個檔案」；不加 `./` 的 `.env` 才會比對任何深度。

## 3. 修正或規避方式

- `FRAMEWORK_DENY` 改成精確比對的 `Bash(sh)`、`Bash(bash)`：拆開後只剩 `sh`／`bash`（從 stdin 讀指令的 shell），所以 `任何指令 | sh` 都會被擋；`sh script.sh`、`sh -c '…'` 不受影響。`Read(./.env)`、`Read(./.env.local)` 改成 `Read(.env)`、`Read(.env.local)`。
- 新增 `RETIRED_DENY`：`sync` 移除框架以前加的這 6 個舊項目（只比對完全相同的字串），使用者自己的項目不動，並印出移除了哪些。
- 實測（本 session，套用新清單後）：`echo | sh` 被擋；`sh -c 'echo ok'` 照常；`web/.env` 被擋。
- 仍然擋不住（文件明寫，deny 規則不是安全邊界）：`sh -c "$(curl …)"`、`/usr/bin/curl`、`git -C . push --force`。由 RULE-CORE-017 要求助手停下來問；更完整的做法見 ROADMAP R-29（hook）。

## 4. 防回歸

`tests/test_spec019.py`：`test_new_settings_get_the_whole_list`（清單不含 `|`、有 `Bash(sh)`、`Read(.env)`）、`test_retired_items_are_replaced`（舊項目被換掉、使用者項目保留）。

## 相關文件

- [ADR-015](../adr/015-agent-deny-list-without-hook.md)
