# ISSUE-009：README 測試數量把 git 忽略的檔案也算進去

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-15
- **Agent**：`claude-code`
- **任務**：`TASK-009`

## 1. 現象

本機 `readme_facts` 數出 230 個測試，CI 只有 229 個，`check` 在 CI 失敗：`README 寫 tests = 230，實際是 229`。

## 2. 根本原因

`count_tests` 用 `rglob` 掃整個資料夾，算到 `.skills-cache/`（被 `.gitignore` 忽略、只存在這台電腦）裡的 `test_cli.py`。

## 3. 修正或規避方式

改成只數 `git ls-files --cached --others --exclude-standard` 列出的檔案（追蹤中與尚未加入但沒被忽略的）；不是 git 專案時才退回 `rglob`。

## 4. 防回歸

- **測試**：`tests/test_release_fixes.py::ReadmeFactsTest`
- **檔案**：`.agents/bin/readme_facts.py`

- 後續：[SPEC-004](../specs/004-release-safety-and-agent-efficiency.md) 把這類問題（發版前在乾淨環境做完 CI 的檢查）列為需求。
