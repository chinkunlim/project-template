# ISSUE-061：check 不會抓 DECISIONS.md 裡未填的 ADR 列

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

adr new 產生「未命名紀錄 | TODO」的索引列，check 照樣全部通過；KNOWN_ISSUES 的 TODO 卻會被提醒

- **錯誤訊息**：TODO（貼上完整訊息或 log 片段）
- **重現步驟**：TODO
- **影響範圍**：TODO

## 2. 根本原因

docs_check 只檢查 KNOWN_ISSUES 索引的 TODO 欄位，沒有檢查 DECISIONS.md 的標題與摘要欄。

## 3. 修正或規避方式

`.agents/lib/records_audit.py`：
- `untitled_rows()`：ADR 與 ISSUE 索引的標題還是「未命名紀錄」時提醒（`docs_check` 的「未填寫」）。
- `adr_code_problems()`：「相關程式」欄沒有任何路徑（只有文字）也算未填；這次也抓到 ADR-016～020 的索引列被寫成說明文字，已改成實際檔案。

## 4. 防回歸

`tests/test_issue061.py` 的 `UnfilledIndexTest`。
