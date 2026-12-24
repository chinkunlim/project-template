# ISSUE-014：framework.lock 每次都寫入新時間，update 不冪等；發版 commit 不更新交接看板

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-15
- **Agent**：`claude-code`
- **任務**：`TASK-011`

## 1. 現象

v3.8.0 推送後，tag 觸發的 CI 失敗：`IdempotencyTest.test_writers_change_nothing_the_second_time` 回報第二次 `agentctl update` 改了 `.agents/framework.lock`。同一個 commit 在 main 的 CI 與本機都通過（時好時壞）。另外每次發版後 `check` 都提示「發版 commit 沒有更新交接看板」。

## 2. 根本原因

- `framework_install.write_lock` 每次都寫入 `installed_at = 現在時間`（精確到秒），即使內容完全沒變；兩次 `update` 落在同一秒時看不出來，跨秒就變更。`update_framework` 還會在寫完後再合併衝突檔的雜湊，第二次寫入同樣會改時間。
- `finish.release()` 自己 commit，沒有像 `agentctl commit` 一樣更新看板（ISSUE-011 只修了 `agentctl commit`）。

## 3. 修正或規避方式

- `write_lock` 先比對除了 `installed_at` 以外的內容，相同就不寫；衝突檔的雜湊改用 `keep=` 參數在比對前合併。
- `finish.release()` 在 commit 前呼叫 `agent_task.refresh_board()`，把 `LATEST.md` 一起提交。

v3.8.0 的 tag 不刪不移（SPEC-004 R1.5），以 v3.8.1 往前修。

> **後續（2026-12-22，SPEC-008）**：第二部分「發版 commit 更新看板」已不需要：看板不再隨 commit 變動。第一部分（`framework.lock` 冪等）仍有效。

## 4. 防回歸

- **測試**：`tests/test_spec004.py::LockTimestampTest`（不依賴時間，必定重現）、`tests/test_framework_workflow.py::WorkflowTest::test_release_turns_unreleased_into_version_and_tag`
- **檔案**：`.agents/lib/framework_install.py`、`.agents/bin/update_framework.py`、`.agents/bin/finish.py`
- 規格：[SPEC-004](../specs/004-release-safety-and-agent-efficiency.md)
