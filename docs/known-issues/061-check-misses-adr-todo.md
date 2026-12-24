# ISSUE-061：check 不會抓 DECISIONS.md 裡未填的 ADR 列

- **狀態**：🔴 未解決 (Open)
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

尚未修正（2026-12-24 第二次深度檢查發現）。

## 4. 防回歸

TODO（必填）: 對應的測試檔與測試名稱，並確認還原修正後這個測試會失敗。狀態標「已根治」前必須填好。
