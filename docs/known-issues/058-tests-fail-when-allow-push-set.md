# ISSUE-058：環境變數 ALLOW_PUSH=1 時兩個推送同意測試失敗

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

在已設 `ALLOW_PUSH=1` 的 shell 執行 `release ship`：`test_pre_push_blocks_without_permission`、`test_clean_push_passes_and_consent_is_still_required` 失敗（推送沒有被擋）。

- **影響範圍**：發版前測試因外部環境失敗；也代表測試沒有隔離環境變數。

## 2. 根本原因

測試用 `{**os.environ, ...}` 啟動子程序，繼承了呼叫者的 `ALLOW_PUSH`；應在這些測試裡明確移除它。

## 3. 修正或規避方式

`tests/__init__.py`（測試隔離守門）在任何測試執行前移除 `ALLOW_PUSH`；需要同意的測試本來就在自己的指令上設定它。

## 4. 防回歸

`tests/test_issue058.py` 的 `ConsentIsolationTest`（用 `ALLOW_PUSH=1` 啟動推送同意測試，仍然通過）。
