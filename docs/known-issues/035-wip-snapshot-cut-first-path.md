# ISSUE-035：the WIP snapshot cut the leading dot off the first changed file

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-020`

## 1. 現象

修正 commit：8a0f0b8（SPEC-011 實作時發現）。docs/history 摘要的第一個檔名是 agents/bin/agent_task.py（少了開頭的 .）

- **錯誤訊息**：沒有錯誤訊息：摘要裡第一個檔名是 `agents/bin/agent_task.py`
- **重現步驟**：未提交的第一個檔案以空白開頭的狀態欄（` M`）時執行 `conversations autosave`
- **影響範圍**：交接摘要列出不存在的路徑，接手的人找不到檔案

## 2. 根本原因

.agents/bin/handover.py snapshot() 把 git status --porcelain 的輸出整段 strip，第一行開頭的空白（狀態欄位的一部分）被去掉，line[3:] 少切一個字
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

讀取 git status 時不 strip 整段輸出（相關程式碼註解加 `Refs: ISSUE-035`）

## 4. 防回歸

tests/test_spec011.py::RecordsTest.test_autosave_writes_masked_records
