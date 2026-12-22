# ISSUE-039：更新後寫進專案 ROADMAP 的原因是 code-review-guard 的橫幅，不是問題本身

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-023`

## 1. 現象

用 v3.14.1 的 `update_all --apply` 更新 literature-parser、ndhu-course-rush、wk13 後，它們 ROADMAP R-01 的原因寫的是 `code-review-guard：====…====`，看不出要修什麼。

- **錯誤訊息**：ROADMAP 列：`更新到 v3.14.1 後 agentctl check 未通過（專案自己的程式）：code-review-guard：================================================================`
- **重現步驟**：專案的 `code-review-guard` 未通過時執行 `update_all --apply`
- **影響範圍**：SPEC-013 R5 寫進專案 ROADMAP 的待修項目（本次 4 個專案）

## 2. 根本原因

`src/project_template/services/update_all.py` 的 `split_failures` 把每個檢查輸出標題之後的**第一行**當原因；`code-review-guard` 的輸出先印一條 `=` 分隔線與標題橫幅，真正的問題（🚨／⚠️ 開頭）在後面。測試只用了「第一行就是原因」的假資料（graph、imports），沒有用 code-review-guard 的真實輸出格式。

## 3. 修正或規避方式

新增 `gate_reason`：優先取 🚨／❌ 開頭的行，其次 ⚠️，最後才是第一個有文字的行；去掉 `修正：` 提示、結尾是冒號就接下一行、多項時加「（共 N 項）」（`Refs: ISSUE-039`）。4 個已更新專案的 ROADMAP R-01 改成新的原因文字。

## 4. 防回歸

tests/test_spec013.py::SplitFailuresTest.test_reason_skips_banners_and_prefers_the_worst
