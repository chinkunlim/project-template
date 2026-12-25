# ISSUE-070：同時登記專案時登記檔互相覆蓋

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-25
- **Agent**：`claude-code`
- **任務**：第四次深度檢查（PLAN-019 P1）

## 1. 現象

- **錯誤訊息**：無；登記檔裡的專案消失。
- **重現步驟**：4 個行程各登記 15 個專案到同一個登記檔（`tests/test_issue070.py`），結束後只剩 6 個。
- **影響範圍**：總控台（背景工作）與 CLI／MCP 同時建立、遷移或加入專案時，`.local/projects.json` 會漏掉專案，甚至在寫到一半時被讀到而解析失敗。

## 2. 根本原因

`src/project_template/adapters/project_registry.py` 的 `register()`／`forget()` 是「讀整份 → 改 → 用 `write_text` 寫回」，沒有鎖，也不是原子寫入；兩個行程同時做時，後寫的覆蓋先寫的。

## 3. 修正或規避方式

`register()` 與 `forget()` 在 `file_lock(registry_file(), timeout=30)` 裡讀改寫，`_save()` 改用 `atomic_write`（暫存檔＋`os.replace`）（Refs: ISSUE-070）。

## 4. 防回歸

`tests/test_issue070.py`：`ConcurrentRegisterTest.test_no_entry_is_lost`
