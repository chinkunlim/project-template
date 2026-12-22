# ISSUE-012：規格追蹤把測試樣本字串當成真的標註，且不認得移到別份規格的場景

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-15
- **Agent**：`claude-code`
- **任務**：`TASK-011`

## 1. 現象

建立 SPEC-005 後，`spec trace` 顯示 SPEC-005 已有 1 個場景有測試，但實際上一個都沒有；SPEC-004 的 S16、S17 已移到 SPEC-005，卻仍被列為缺測試。

## 2. 根本原因

`tests/test_spec003_phase4.py` 用 `@spec SPEC-005 S1` 當測試樣本字串，`spec_trace` 以文字搜尋標註，真的 SPEC-005 出現後就撞號；而場景豁免只認得 `[Superseded by ADR-NNN]`。

## 3. 修正或規避方式

測試樣本改用不會用到的 `SPEC-900`；`spec_trace` 也接受 `[移至 SPEC-NNN …]` 標記；SPEC-004 的 S16、S17 各自標明移到 SPEC-005 的哪個場景。

## 4. 防回歸

- **測試**：`tests/test_spec003_phase4.py` 的 `test_s13_untested_scenario_fails_module_project`（測試樣本用不會撞號的 `SPEC-900`）；`tests/test_records_audit.py` 的 `MissingRegressionTests.test_moved_scenario_needs_no_test`（`[移至 SPEC-NNN …]` 的場景不算缺測試，2026-12-22 補上）。
- **檔案**：`.agents/bin/spec_trace.py`、`docs/specs/004-release-safety-and-agent-efficiency.md`
- 規格：[SPEC-004](../specs/004-release-safety-and-agent-efficiency.md)
