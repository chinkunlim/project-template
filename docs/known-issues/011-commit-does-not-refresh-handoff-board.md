# ISSUE-011：agentctl commit 不更新交接看板，任務結束後的每個 commit 都被警告

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-15
- **Agent**：`claude-code`
- **任務**：`TASK-010`

## 1. 現象

任務卡標為完成後，再用 `agentctl commit` 提交，`check` 就出現「有 N 個 commit 沒有更新交接看板」。本次對話出現 3 次，只能靠再開一張任務卡繞過。

## 2. 根本原因

`board_freshness_issues` 的說明假設「`agentctl commit` 會在同一個 commit 寫入看板」，但實際上只有 `task create／claim／done` 等任務指令會寫 `.agents/handoff/LATEST.md`；`auto_commit.py` 從來沒有更新它。檢查與實作的假設不一致。

## 3. 修正或規避方式

`agentctl commit` 在 stage 之前呼叫 `agent_task.refresh_board()`：只重新產生看板上方的即時狀態（最新 commit、進行中的任務），時間軸不新增項目；commit 失敗時與 CHANGELOG 一起還原。順帶補上 `agent_task.py` 缺少的模組 logger。

> **後續（2026-12-22，SPEC-008）**：這裡的做法（每個 commit 更新看板的即時區）已被取代：看板只保留任務表、不再隨 commit 變動（平行工作不衝突），「沒更新看板」的檢查改成「沒有 `Agent:` 署名的 commit」（`scan_compliance.unattributed_commit_issues`）。本 ISSUE 描述的問題因此不會再出現。

## 4. 防回歸

- **測試**：`tests/test_framework_workflow.py::WorkflowTest::test_commit_keeps_the_handoff_board_current`
- **檔案**：`.agents/bin/auto_commit.py`、`.agents/bin/agent_task.py`

- 後續：[ISSUE-014](014-framework-lock-timestamp-not-idempotent.md) 補上 `finish --tag` 的發版 commit 也更新看板。
