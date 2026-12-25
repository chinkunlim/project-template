# ISSUE-072：spec done 把只是提到規格編號的計畫也標成完成

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-25
- **Agent**：`claude-code`
- **任務**：`TASK-035`（實作 SPEC-023 時發生）

## 1. 現象

- **錯誤訊息**：`agentctl spec done SPEC-023` 印「✅ PLAN-019：勾選 9 步，狀態改為完成」。
- **重現步驟**：PLAN-019（母版啟動計畫）的「類型」行寫了「SPEC-023、ADR-024」，執行 `spec done SPEC-023`。
- **影響範圍**：與規格無關的計畫被改成「完成」、所有待辦步驟被勾掉，看起來像已處理；當時是手動改回才發現。

## 2. 根本原因

`.agents/bin/state_flow.py` 的 `linked_plans()` 只要計畫前 8 行任何地方出現規格編號就算相關，沒有限定在「任務 / 規格」那一行。

## 3. 修正或規避方式

`linked_plans()` 只認 `**任務 / 規格**：` 行裡的規格編號（Refs: ISSUE-072）。

## 4. 防回歸

`tests/test_issue072.py`：`LinkedPlansTest.test_only_the_linked_plan`
