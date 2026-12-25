# ISSUE-068：沒有 .venv 時，test 說「測試通過」、check 說「全部通過」

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-25
- **Agent**：`claude-code`
- **任務**：第四次深度檢查（PLAN-019 P0）

## 1. 現象

剛建立、還沒執行 `setup --install` 的 Python 專案：

- **錯誤訊息**：`agentctl test` 印「✅ 測試通過：未設定 [commands] test（0.0 秒）」並回 0；`agentctl check` 略過 lint 與 typecheck 仍印「✅ 全部通過」。
- **重現步驟**：`init_project.py --target x` 後在 x 執行 `agentctl test`。
- **影響範圍**：所有新專案與換電腦後的第一次使用；AI 依 RULE-CORE-002 貼出的「測試通過」其實一個測試都沒跑。

## 2. 根本原因

`.agents/bin/check_runner.py` 的 `configured_command()` 在工具不存在時把指令拿掉、只留提示；`.agents/bin/test_cmd.py` 的 `run_tests()` 把「指令是空的」一律當成「沒有設定測試」回 `ok: True`；`check` 的總結只看有沒有失敗，略過的項目被算成通過。

## 3. 修正或規避方式

- `run_tests()`：有設定但無法執行（有略過提示）時回 `ok: False`，訊息「❌ 沒有執行測試」並指出 `setup --install`（Refs: ISSUE-068）。
- `GateResult` 新增 `skipped`；`check` 有略過項目時總結改成「⚠️ N 項通過，但略過了 lint、typecheck…」，`--json` 多一個 `skipped` 欄位。真的沒有設定測試時照舊不算失敗。

## 4. 防回歸

`tests/test_issue068.py`：`SkippedIsNotPassedTest`（`test_tests_that_cannot_run_fail`、`test_check_does_not_say_all_passed_when_it_skipped`）
