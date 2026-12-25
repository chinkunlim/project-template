# ISSUE-073：CI 覆蓋率只量 src，框架（含守門程式）沒被量到

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-25
- **Agent**：`claude-code`
- **任務**：第四次深度檢查（PLAN-019 P1）

## 1. 現象

- **錯誤訊息**：無；覆蓋率門檻只對 `src` 生效。
- **重現步驟**：CI 執行 `coverage run --source=src`；改用 `--source=.agents` 時只有以 import 方式執行的部分出現（56%），`bash_guard.py`、`agentctl.py`、`auto_commit.py` 等只以子行程執行的檔案完全不在報告裡。
- **影響範圍**：送到每個專案、包含守門與提交流程的框架程式（約 28k 行）沒有任何覆蓋率門檻，測試變少也不會被發現。

## 2. 根本原因

`.github/workflows/ci.yml` 的覆蓋率步驟只量 `src`，也沒有開啟 coverage 的子行程量測；`.agents/bin` 不是套件，未被 import 的檔案不會出現在報告裡。

## 3. 修正或規避方式

- `pyproject.toml` 的 `[tool.coverage.run]` 開啟 `patch = ["subprocess"]` 與 `parallel = true`；CI 改量 `--source=src,.agents`，閘門前先 `coverage combine`（Refs: ISSUE-073）。
- 2026-12-25 實測：整體 70.0%、`src` 80.7%、`.agents` 63.6%（`bash_guard.py` 98%、`fw_log.py` 94%）。門檻設在實測值下一點：`coverage_min = 69`、`".agents/" = 62`、`"src/" = 79`；使用者決定「只升不降」，測試記錄下限，調低要改測試並說明原因。
- CI 另加 macOS（Python 3.13）。

## 4. 防回歸

`tests/test_issue073.py`：`FrameworkCoverageTest`（`test_ci_measures_the_framework_with_child_processes`、`test_minimums_do_not_go_down`）

## 相關文件

- [ISSUE-074](074-ci-coverage-data-in-checkout.md)
