# ISSUE-057：commit --task 只提交任務卡 paths，其他改動默默被留下

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

2026-12-24 的 `30d4177`、`35bf27f` 少了 `bash_guard.py`、`rule_registry.py`、文件等十幾個檔，單獨 checkout 會壞；直到 `release ship` 的「所有變更都已 commit」才發現。

- **影響範圍**：Agent 以為 commit 已完整，留下壞掉的中間版本；沒推送前才能補救。

## 2. 根本原因

`.agents/bin/auto_commit.py` 的 `collect_changes()` 用任務卡 `paths` 過濾變更，範圍外的檔案直接略過，不印任何提示；任務卡的 `paths` 是建立時寫的，實作中新增的檔案常不在裡面。

## 3. 修正或規避方式

`.agents/bin/auto_commit.py` 新增 `print_left_out()`：有 `--task`／`--paths` 時，列出範圍外仍有改動的檔案（不含 CHANGELOG 片段、產生檔與 `docs/history/` 自動存檔），提醒一起提交，訊息 `commit.left_out`。只提醒、不擋：有時候分開提交是刻意的。

## 4. 防回歸

`tests/test_spec012.py` 的 `LeftOutFilesTest`（範圍外的改動被列出；全部在範圍內時不提醒）。
