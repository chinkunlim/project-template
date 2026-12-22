# ISSUE-037：Links written as absolute file:/// paths passed docs check locally and failed in CI

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`-`（發版 CI 發現）

## 1. 現象

CI of v3.13.0 failed: 斷鏈 docs/known-issues/006-graphify-closeout-and-hook-detach.md — 連結的檔案不存在：file:///Users/…/closeout_runner.py (three links); the same check passed on the computer that wrote them

- **錯誤訊息**：`❌ 必須修 [RULE-DOCS-010] 斷鏈：docs/known-issues/006-graphify-closeout-and-hook-detach.md — 連結的檔案不存在：file:///Users/limchinkun/Desktop/projects/01%20project_template/...`
- **重現步驟**：在文件寫 `[x](file:///<本機路徑>)`，本機 `agentctl check` 通過，推送後 CI 失敗
- **影響範圍**：v3.13.0 推送後 CI 失敗；連結對其他電腦與交接的人都打不開

## 2. 根本原因

.agents/bin/docs_check.py link_findings() turned file:// links into local paths and only checked that they exist; on the author's computer they do. ISSUE-006 was edited this time, so it was no longer a pre-baseline document whose findings are only suggestions
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

link_findings() reports every file:// or absolute link as must-fix and asks for a relative path; ISSUE-006's three links are relative now（相關程式碼註解加 `Refs: ISSUE-037`）

## 4. 防回歸

tests/test_records_audit.py::AbsoluteLinkTest.test_absolute_link_is_reported_even_when_the_file_exists_here
