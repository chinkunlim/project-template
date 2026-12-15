# ISSUE-015：graphify hook 測試的「遺留鎖」步驟和背景更新競速，時好時壞

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-15
- **Agent**：`claude-code`
- **任務**：`TASK-012`

## 1. 現象

`test_graphify_hooks_exist_safe_when_missing_and_clear_stale_locks` 偶爾回報找不到 `removed a stale lock`；單獨重跑又通過。

## 2. 根本原因

前一個步驟會在背景啟動 graphify 更新，背景工作建立 `.hook.lock`、結束時刪掉。測試用 `mkdir(exist_ok=True)` 把它當成「遺留鎖」再改時間；背景工作若在這之後才結束，就把鎖刪了，下一步看不到遺留鎖。

## 3. 修正或規避方式

建立遺留鎖前先等背景工作的鎖消失（最多 20 秒），再用 `mkdir()`（不允許已存在）建立。

## 4. 防回歸

- **測試**：`tests/test_tier1_tier2.py::Tier1FrameworkFixesTest::test_graphify_hooks_exist_safe_when_missing_and_clear_stale_locks`
- **檔案**：`tests/test_tier1_tier2.py`
- 規格：[SPEC-005](../specs/005-shared-io-and-run-status.md)
