# ISSUE-030：status kept warning about an unclosed session after its files were committed

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

修正 commit：a696d0c。手動保存 WIP 快照後把檔案都 commit 了，`status --brief` 仍顯示「上一次對話沒有收尾」

- **錯誤訊息**：`⚠️ 上一次對話沒有收尾：claude-code（manual，…）` 而未提交檔案是 0 個
- **重現步驟**：`conversations autosave` 後把列出的檔案都 commit，再 `status --brief`
- **影響範圍**：接手的 Agent 被誤導，以為還有沒收尾的工作

## 2. 根本原因

.agents/bin/agentctl.py unfinished_lines() 只看快照存不存在、有沒有列出檔案，沒有比對那些檔案現在是否仍未提交
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

只有快照裡的檔案仍在 git status 的未提交清單時才提醒，並顯示還剩幾個（相關程式碼註解加 `Refs: ISSUE-030`）

## 4. 防回歸

tests/test_spec012.py::CommitGateTest.test_unclosed_warning_goes_once_files_are_committed
