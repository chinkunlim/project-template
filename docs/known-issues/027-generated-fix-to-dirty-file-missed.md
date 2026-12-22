# ISSUE-027：A generated fix to an already modified or untracked file was not reported

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-019`

## 1. 現象

check printed no auto-update line although docs_check --fix had added a back-link to a new, untracked SPEC

- **錯誤訊息**：沒有錯誤訊息：`check` 通過，但沒有印「🔄 已自動更新產生的檔案」。
- **重現步驟**：新增一份未追蹤的 SPEC，讓 ISSUE 提到它，執行 `agentctl check`。
- **影響範圍**：Agent 不知道檔案被改過；`commit` 也會漏掉要一起提交的修正。

## 2. 根本原因

.agents/bin/auto_commit.py refresh_generated_docs() compared git status lines before and after; an untracked or modified file keeps the same line (?? or M) after another edit
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

compare SHA-256 of every changed or untracked file (_dirty_contents) instead of status lines（相關程式碼註解加 `Refs: ISSUE-027`）

## 4. 防回歸

tests/test_spec010.py::RegressionTest.test_fix_to_an_already_dirty_file_is_reported
