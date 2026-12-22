# ISSUE-016：改進建議寫入後檔案權限變成 600，且同時寫入會互相覆蓋

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-15
- **Agent**：`claude-code`
- **任務**：`TASK-012`

## 1. 現象

更新 junior-project-hub 的 `docs/TEMPLATE_FEEDBACK.md` 後，檔案權限從 644 變成 600（只有擁有者能讀）；網頁與 MCP 同時更新同一個檔案時，後寫的會蓋掉先寫的修改。

## 2. 根本原因

`services/feedback.py` 自己寫的 `_atomic_write` 用 `tempfile.NamedTemporaryFile` 建暫存檔（固定 600）後直接換名，也沒有 `fsync`；讀取、修改、寫回之間沒有鎖。

## 3. 修正或規避方式

改用共用的 `adapters/storage/fileio.atomic_write`（保留原檔權限、`fsync`），讀取到寫回包在 `file_lock` 裡；鎖檔放在系統暫存資料夾，不會在別的專案留下檔案。

## 4. 防回歸

- **測試**：`tests/test_master_linkage.py` 的 `test_feedback_write_status_http_mcp_cli_and_ui_contracts`（寫入後權限仍為 644）。
- **檔案**：`src/project_template/services/feedback.py`、`src/project_template/adapters/storage/fileio.py`
- 規格：[SPEC-005](../specs/005-shared-io-and-run-status.md)
