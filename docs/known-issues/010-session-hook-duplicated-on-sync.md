# ISSUE-010：agentctl sync 每次都再加一份 SessionStart hook

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-15
- **Agent**：`claude-code`
- **任務**：`TASK-009`

## 1. 現象

母版的 `.claude/settings.json` 累積 13 份相同的 SessionStart hook，每開一次 Claude Code 對話就執行 13 次 `agentctl status --brief`，把 13 份相同摘要放進上下文，白白消耗 token，而且每個專案每次 sync 都再加一份。

## 2. 根本原因

`write_session_hook` 用 `BRIEF_COMMAND in json.dumps(starts)` 判斷是否已存在；指令裡有 `"`，`json.dumps` 會把它跳脫成 `\\"`，文字比對永遠找不到，所以每次都附加一份。

## 3. 修正或規避方式

直接比對每個 hook 的 `command` 欄位；保留使用者自己的 hook，我們的只留一份（舊專案下次 `agentctl sync` 或 `update` 時自動清掉重複）。

## 4. 防回歸

- **測試**：`tests/test_release_fixes.py::SessionHookTest`
- **檔案**：`.agents/bin/sync_agent_adapters.py`

- 後續：[SPEC-004](../specs/004-release-safety-and-agent-efficiency.md) 把這類問題（發版前在乾淨環境做完 CI 的檢查）列為需求。
