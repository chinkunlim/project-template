# ISSUE-033：closeout silently skipped the commit in external mode

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-020`

## 1. 現象

修正 commit：8a0f0b8（SPEC-011 實作時發現）。專案切到 external 模式後執行收尾，回報成功卻沒有 commit

- **錯誤訊息**：沒有錯誤訊息：收尾印出成功，`git log` 沒有新的 commit
- **重現步驟**：`framework mode external --yes` 後執行 `agentctl closeout --goal …`
- **影響範圍**：external 模式的專案收尾時，修改不會被提交，也沒有任何警告

## 2. 根本原因

.agents/skills/session-closeout/scripts/closeout_runner.py 寫死 root/.agents/bin/auto_commit.py，external 模式沒有這個檔案就直接回傳 0；建圖、docs check 等 6 處同樣寫死
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

改用 framework_bin(root)：專案自己的 .agents/bin，或 AGENTCTL_FRAMEWORK_DIR 指向的共用框架（相關程式碼註解加 `Refs: ISSUE-033`）

## 4. 防回歸

tests/test_spec012.py::BackfillTest.test_closeout_finds_the_shared_framework
