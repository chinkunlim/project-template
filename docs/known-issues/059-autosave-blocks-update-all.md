# ISSUE-059：對話自動存檔留下未提交檔，update_all 永遠略過該專案

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

gemini-notebook-study-studio 的 docs/history 在 2026-12-23 19:54 由 SessionEnd autosave 寫入後沒有人提交，update_all 判定有未提交修改而略過 v3.21.2、v3.21.3、v3.22.0、v3.23.0

- **錯誤訊息**：TODO（貼上完整訊息或 log 片段）
- **重現步驟**：TODO
- **影響範圍**：TODO

## 2. 根本原因

`.agents/bin/conversations.py` 的 `autosave`（PreCompact／SessionEnd hook）把摘要寫進 git 追蹤的 `docs/history/`，但只有 `closeout` 會提交；對話沒有走收工就結束時，檔案一直留在工作區。`src/project_template/services/update_all.py` 的 `is_dirty()` 把任何未提交檔都當成「使用者的修改」而略過。

## 3. 修正或規避方式

`src/project_template/services/update_all.py`：
- `only_autosaves()`：未提交的檔案全在 `docs/history/` 時，`classify()` 不再略過，標成「可更新（先提交對話自動存檔）」。
- `_apply()` 先用專案自己的 `agentctl commit --paths docs/history/` 單獨提交存檔（`docs(history): …`），確認工作區乾淨後才更新，框架更新仍是獨立的一個 commit；`--no-commit` 時照舊略過。
- 有其他未提交的檔案時照舊略過（那可能是使用者的工作）。

## 4. 防回歸

`tests/test_update_all_sync.py` 的 `FleetControlTest`（`test_autosave_records_do_not_block_the_update`、`test_other_uncommitted_files_still_block`）。

## 相關文件

- [ADR-022](../adr/022-history-local-only.md)
- [ISSUE-063](063-untracked-docs-folder-collapsed.md)
