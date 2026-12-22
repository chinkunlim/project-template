# ISSUE-032：code-review-guard missed undocumented TypeScript exports with multi-line signatures

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

修正 commit：1b9419a（junior-project-hub 回饋）。多行參數的 TS 函式沒有 JSDoc 也沒被抓到；一行的箭頭函式大小算錯

- **錯誤訊息**：沒有錯誤訊息：該報的缺少說明沒有報
- **重現步驟**：TS 檔裡寫一個參數跨多行、沒有 JSDoc 的 export function，執行 `agentctl check`
- **影響範圍**：前端程式缺少說明也能 commit，RULE-CORE-001 形同沒有檢查

## 2. 根本原因

.agents/skills/code-review-guard/scripts/review_guard.py 只讀函式宣告的第一行來取參數與找前面的說明
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

讀到右括號為止的完整簽名（signature_at），逐一比對每個參數的 @param（相關程式碼註解加 `Refs: ISSUE-032`）

## 4. 防回歸

tests/test_feedback_junior_hub.py::test_multiline_signature_without_jsdoc_is_reported
