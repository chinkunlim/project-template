# ISSUE-045：ISSUE 的回歸測試寫 JS 測試檔時不被承認

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

junior-project-hub could not take the v3.17.0 update: docs links said its resolved ISSUEs name no test, although they name existing JS test files such as test/pdfAnnotations.test.mjs

- **錯誤訊息**：`❌ 必須修 [RULE-DOCS-010] 狀態矛盾：docs/known-issues/003-…md — 標「已根治」但「防回歸」沒有寫測試名稱（test_… 或 …Test 類別）`
- **重現步驟**：在 JS 專案的已根治 ISSUE「防回歸」寫 `test/x.test.mjs`，執行 `agentctl docs check`。
- **影響範圍**：用 JS/TS 寫測試的專案（junior-project-hub 有 3 份 ISSUE 被擋），框架更新因此無法 commit。

## 2. 根本原因

`.agents/lib/records_audit.py` 的 `regression_problem()` 只找 Python 的 `test_…` 方法與 `…Test` 類別。JS/TS 的測試名稱是字串（`test('…')`），沒有這種名稱，所以一律被判定沒有寫測試。

## 3. 修正或規避方式

「防回歸」寫了 JS/TS 測試檔（`*.test.mjs`、`*.spec.ts`…）時，檔案存在就算有測試，不存在就列出找不到的檔案；Python 的判斷不變。

## 4. 防回歸

tests/test_records_audit.py::RecordsAuditTest.test_js_test_files_count
