# ISSUE-034：agentctl test --parallel ran the tests with the system python3

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-020`

## 1. 現象

修正 commit：8a0f0b8（SPEC-011 實作時發現）。`agentctl test --parallel` 有 8 個測試類別因 No module named fastapi／mcp 失敗

- **錯誤訊息**：`ModuleNotFoundError: No module named 'fastapi'`（10 處）、`No module named mcp`
- **重現步驟**：`python3 scripts/agentctl.py test --parallel`（python3 是系統的）
- **影響範圍**：平行測試大量假失敗，Agent 會去修根本沒壞的程式

## 2. 根本原因

.agents/bin/test_cmd.py 用 sys.executable 執行平行測試；啟動 agentctl 的 python3 是系統的，不是專案的 .venv
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

project_python()：專案的測試指令用 uv 時改用 `uv run python`（相關程式碼註解加 `Refs: ISSUE-034`）

## 4. 防回歸

tests/test_spec011.py::EfficiencyTest.test_parallel_uses_the_projects_interpreter
