# ISSUE-036：conversations autosave waited forever when stdin was open but silent

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-021`

## 1. 現象

SPEC-012 實作時發現：測試裡執行 `conversations autosave`（沒有 hook 資料）卡住超過 5 分鐘

- **錯誤訊息**：沒有錯誤訊息：程序一直不結束（測試逾時 300 秒）
- **重現步驟**：`python3 scripts/agentctl.py conversations autosave < 一個開著但不寫入的 pipe`
- **影響範圍**：在腳本、測試或其他 Agent 裡呼叫時整個卡住

## 2. 根本原因

.agents/bin/handover.py hook_input() 在標準輸入不是終端機時直接 sys.stdin.read()；腳本、測試或其他 Agent 留著開啟又不寫入的輸入時，read() 永遠不會返回。Claude Code 的 hook 一定會寫入並關閉，所以之前沒發現
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

先用 select 等最多 1 秒，沒有資料就當成沒有 hook 輸入（相關程式碼註解加 `Refs: ISSUE-036`）

## 4. 防回歸

tests/test_spec012.py::CommitGateTest.test_autosave_does_not_wait_on_open_stdin
