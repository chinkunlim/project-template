# ISSUE-043：收尾把本次已推送的 ISSUE／ADR 當成沒有更新

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

closeout warned that docs/known-issues and docs/adr were not updated in this session although ISSUE/ADR commits were made and already pushed earlier in the session; its hints still told agents to run tracker_cli.py

- **錯誤訊息**：`⚠️ [文件防呆] 本次收尾填寫了錯誤根因 (--issues)，但 docs/known-issues/ 本次未新增/更新紀錄！`
- **重現步驟**：對話中寫 ISSUE、commit 並推送，收尾時填 `--issues`。
- **影響範圍**：所有會在收尾前推送的對話（例如發版推送）；警告是假的，提示的指令也已不是建議用法。

## 2. 根本原因

`.agents/skills/session-closeout/scripts/closeout_runner.py` 的 `session_changed_files` 只收未 commit 的修改和 `@{u}..HEAD`（未推送的 commit）。本次對話中已推送的 commit 不在其中，`report_markdown` 就找不到 ISSUE／ADR 檔。提示文字是 SPEC-007 加入 `agentctl issue new` 之前寫的。

## 3. 修正或規避方式

`conversations.started_at` 讀對話檔第一個時間戳當成本次開始時間；`session_changed_files` 另外收 `git log --since=<開始時間>` 的檔案。提示改成 `agentctl issue new`／`adr new`。（ROADMAP R-21）

## 4. 防回歸

tests/test_spec012.py::CloseoutSessionTest.test_pushed_records_of_this_session_count
