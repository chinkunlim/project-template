# ISSUE-047：專案忽略交接看板時，agentctl commit 失敗

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

agentctl commit failed in gemini-notebook-study-studio, which git-ignores .agents/handoff/: git add of the refreshed LATEST.md was refused and the whole commit was rolled back

- **錯誤訊息**：`The following paths are ignored by one of your .gitignore files: .agents/handoff` → `❌ Commit 未完成，已還原本工具修改的檔案。`
- **重現步驟**：`.gitignore` 加 `.agents/handoff/`，讓看板內容和這次 commit 要寫的不同（例如換一個 agent），執行 `agentctl commit`。
- **影響範圍**：選擇不追蹤交接看板的專案（gemini-notebook-study-studio），每次看板有變的 commit 都失敗。

## 2. 根本原因

`.agents/bin/auto_commit.py` 的 `refresh_handoff_board()` 改寫看板後把 `.agents/handoff/LATEST.md` 加進要提交的檔案；`stage_scan_commit()` 對所有檔案執行 `git add -A --`，git 對被忽略的路徑會拒絕並以 1 結束，整個 commit 就被還原。

## 3. 修正或規避方式

`stage_scan_commit()` 先用 `git check-ignore` 去掉被忽略的檔案再 `git add`（已追蹤的檔案不受影響），程式註解有 ISSUE-047。

## 4. 防回歸

tests/test_spec008.py::CommitFragmentTest.test_ignored_handoff_board_does_not_stop_the_commit
