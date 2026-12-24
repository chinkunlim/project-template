# ISSUE-059：對話自動存檔留下未提交檔，update_all 永遠略過該專案

- **狀態**：🔴 未解決 (Open)
- **發現日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

gemini-notebook-study-studio 的 docs/history 在 2026-12-23 19:54 由 SessionEnd autosave 寫入後沒有人提交，update_all 判定有未提交修改而略過 v3.21.2、v3.21.3、v3.22.0、v3.23.0

- **錯誤訊息**：TODO（貼上完整訊息或 log 片段）
- **重現步驟**：TODO
- **影響範圍**：TODO

## 2. 根本原因

`.agents/bin/conversations.py` 的 `autosave`（PreCompact／SessionEnd hook）把摘要寫進 git 追蹤的 `docs/history/`，但只有 `closeout` 會提交；對話沒有走收工就結束時，檔案一直留在工作區。`src/project_template/services/update_all.py` 的 `is_dirty()` 把任何未提交檔都當成「使用者的修改」而略過。

## 3. 修正或規避方式

尚未修正（2026-12-24 第二次深度檢查發現）。

## 4. 防回歸

TODO（必填）: 對應的測試檔與測試名稱，並確認還原修正後這個測試會失敗。狀態標「已根治」前必須填好。
