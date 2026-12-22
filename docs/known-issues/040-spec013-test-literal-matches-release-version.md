# ISSUE-040：SPEC-013 測試的範例版本號剛好等於發版後的版本

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-023`

## 1. 現象

v3.14.2 CI failed: tests/test_spec013.py used the literal 3.14.2 as a sample version; after the release it equalled FRAMEWORK_VERSION, so the hardcoded-version check failed in check and test_spec004

- **錯誤訊息**：`❌ tests/test_spec013.py:211 寫死了目前的版本 "3.14.2"：改用 project_config.FRAMEWORK_VERSION`
- **重現步驟**：`release prepare --bump patch` 把版本升到 3.14.2，再跑 `agentctl check` 或 `test_spec004`。
- **影響範圍**：v3.14.2 已推送的 commit 在 CI 的 check 與 tests 兩個 job 都失敗；程式行為不受影響，只有測試資料。

## 2. 根本原因

`tests/test_spec013.py` 的 `SplitFailuresTest.test_split` 用 `"3.14.2"` 當 `roadmap_title` 的範例版本。`release_tools.hardcoded_version_findings` 會找出測試裡等於目前 `FRAMEWORK_VERSION` 的字串；寫測試時版本是 3.14.1，所以沒被抓到，發版升到 3.14.2 後才相符。發版前的測試在升版之前跑，所以本機沒有失敗。

## 3. 修正或規避方式

範例版本改成不會是真實版本的 `9.9.9`。

## 4. 防回歸

tests/test_spec004.py::VersionConsistencyTest.test_template_tests_do_not_hardcode_the_version
