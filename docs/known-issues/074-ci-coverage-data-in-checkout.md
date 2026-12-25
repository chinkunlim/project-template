# ISSUE-074：CI coverage data files land in the checkout and fail the clean-tree tests

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-25
- **Agent**：`-`
- **任務**：`-`

## 1. 現象

v3.26.0 CI: 3 tests failed on every platform (test_template_has_the_generated_layout, test_template_passes_its_own_check, test_template_refuses_to_switch): git status showed dozens of untracked .coverage.<host>.pid<N> files

- **錯誤訊息**：`AssertionError: Items in the first set but not the second: '.coverage.runnervmee2he.pid4587.XegzqVix.H1IIeXpbUENh' …`（CI run 51740782252）
- **重現步驟**：不設 COVERAGE_FILE，在 repo 根目錄執行 `coverage run --source=src,.agents -m unittest tests.test_framework.TemplateLayoutTest`
- **影響範圍**：只有母版 CI（v3.26.0 的 tests 工作四個平台都失敗）；程式本身與子專案不受影響

## 2. 根本原因

ISSUE-073 turned on parallel coverage for child processes; each child writes .coverage.* next to COVERAGE_FILE, which defaulted to the repository root, and .gitignore only ignored .coverage. Locally the data file was set outside the repo, so the full run passed here
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

CI sets COVERAGE_FILE to runner.temp for the test and gate steps; .gitignore also ignores .coverage.*（相關程式碼註解加 `Refs: ISSUE-074`）

## 4. 防回歸

tests/test_issue073.py::FrameworkCoverageTest::test_coverage_data_stays_out_of_the_working_tree
