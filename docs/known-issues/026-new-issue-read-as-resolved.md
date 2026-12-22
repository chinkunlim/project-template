# ISSUE-026：docs_check read every new ISSUE as resolved because the template hint text says 已根治

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-019`

## 1. 現象

check failed on a brand-new ISSUE: 狀態矛盾 標「已根治」但「防回歸」沒有寫測試, while its status line said 🔴 未解決 (Open)

- **錯誤訊息**：`❌ 必須修 [RULE-DOCS-010] 狀態矛盾：…001-demo-bug.md — 標「已根治」但「防回歸」沒有寫測試`
- **重現步驟**：`agentctl issue new x --title X`（不寫防回歸）後執行 `agentctl check`。
- **影響範圍**：每份剛建立的 ISSUE 都讓 check 不通過，Agent 會誤以為要把狀態改掉或亂填測試；SPEC-010 的 S8 測試發現。

## 2. 根本原因

.agents/bin/docs_check.py record_findings() tested '已根治' in the whole file; the ISSUE template's section 4 hint reads 狀態標「已根治」前必須填好, so every new ISSUE with a TODO section 4 matched
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

record_findings() reads only the status line (STATUS_RE) before deciding the record is resolved（相關程式碼註解加 `Refs: ISSUE-026`）

## 4. 防回歸

tests/test_spec010.py::RegressionTest.test_new_issue_is_not_read_as_resolved
