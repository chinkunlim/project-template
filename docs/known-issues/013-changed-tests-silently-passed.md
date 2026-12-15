# ISSUE-013：check --changed 找不到相關測試時直接算通過

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-15
- **Agent**：`claude-code`
- **任務**：`TASK-011`

## 1. 現象

`agentctl check --tests --changed` 只用檔名比對測試；改到的程式沒有任何測試提到它的檔名時，回報「沒有相關的測試模組」並當作通過，實際上一個測試都沒跑。

## 2. 根本原因

選測試的邏輯只有檔名比對，而且把「找不到」當成「不需要」；間接使用（A 被 B 使用、B 有測試）與用子指令或字串呼叫腳本的測試都找不到。

## 3. 修正或規避方式

新增 `.agents/lib/test_select.py`：graphify（有圖譜時）→ import 分析（含間接）→ 檔名與模組名比對；改到框架核心或任何程式檔找不到對應的測試時改跑全部。`check --changed` 與新的 `agentctl test --changed` 共用它。

## 4. 防回歸

- **測試**：`tests/test_spec004.py::TestSelectionTest`
- **檔案**：`.agents/lib/test_select.py`、`.agents/bin/check_runner.py`、`.agents/bin/test_cmd.py`
- 規格：[SPEC-004](../specs/004-release-safety-and-agent-efficiency.md)
