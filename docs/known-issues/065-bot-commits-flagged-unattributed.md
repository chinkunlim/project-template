# ISSUE-065：check 把 Dependabot 的 commit 當成沒用 agentctl commit 提交

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-25
- **Agent**：`claude-code`
- **任務**：`TASK-035`

## 1. 現象

在 GitHub 上合併 Dependabot 的 PR（setuptools，`7be6af2`）後，`agentctl check` 每次都印：

- **錯誤訊息**：`⚠️ 有 1 個 commit 沒有用 agentctl commit 提交（缺 Agent: 署名：7be6af2）；之後請改用 agentctl commit。`
- **重現步驟**：合併任何 Dependabot PR，回到本機 `git pull` 後執行 `agentctl check`。
- **影響範圍**：所有開了 Dependabot（v3.25.0 起每個專案都有）的專案；提醒要求做一件做不到的事（機器人不能用 agentctl），讓真正的提醒失去作用。

## 2. 根本原因

`.agents/bin/scan_compliance.py` 的 `unattributed_commit_issues()` 只看 commit 訊息有沒有 `Agent:` 行，沒有看作者；Dependabot 的 commit 由 GitHub 建立，不可能有這一行。

## 3. 修正或規避方式

`unattributed_commit_issues()` 讀取作者名稱，作者以 `[bot]` 結尾的 commit 不列入（Refs: ISSUE-065）。人寫的 commit 照舊檢查。

## 4. 防回歸

`tests/test_issue065.py`：`BotCommitTest.test_bot_commit_is_left_out`
