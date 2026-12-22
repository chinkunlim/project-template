# ISSUE-044：紀錄檢查把框架腳本 test_cmd.py 當成專案測試

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

update_all to v3.17.0 could not commit in wk13, chhskel_teacher and ndhu-course-rush: the record gate said the framework update was a fix that changed an existing test (.agents/bin/test_cmd.py)

- **錯誤訊息**：`❌ 沒有 commit：修正沒有 ISSUE（chore 同時改了程式與既有的測試（.agents/bin/test_cmd.py））。`
- **重現步驟**：母版改過 `.agents/bin/test_cmd.py` 後，對專案跑 `update_all --apply`。
- **影響範圍**：所有框架更新剛好改到 `test_cmd.py` 的專案：檔案已更新但沒有 commit。v3.17.0 時 wk13、chhskel_teacher、ndhu-course-rush 遇到。

## 2. 根本原因

`.agents/lib/record_gate.py` 的 `is_test()` 把檔名以 `test_` 開頭的檔案都當成測試，包含框架腳本 `.agents/bin/test_cmd.py`。框架更新同時改了程式與這個「測試」，`fix_reason()` 就把 chore commit 判成修正。

## 3. 修正或規避方式

`is_test()` 對 `.agents/` 底下的檔案一律回 False（框架檔不是專案的測試），程式註解有 `Refs: ISSUE-044`。

## 4. 防回歸

tests/test_spec012.py::CommitGateTest.test_framework_scripts_are_not_project_tests
