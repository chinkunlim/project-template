# ADR-017：推送與寫入工具的同意改由 Claude Code 跳出確認，不靠 AI 自己設的旗標

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：2026-12-24 深度檢查

## 1. 背景與問題

推送與會改資料的動作，目前的「使用者同意」是 AI 自己就能給的：`ALLOW_PUSH=1 git push`、`release push --yes`、MCP 工具的 `confirm=True`。框架訊息還直接教 AI 這樣做（pre-push hook 印「Approved? ALLOW_PUSH=1 git push」）。規則（RULE-CORE-010、RULE-SEC-041）要求先問使用者，但技術上沒有人在迴圈裡：被提示注入誘導的 AI 一樣能推送、一樣能 `confirm=True`。2026-12-24 本 session 也多次由 AI 自己設 `ALLOW_PUSH=1`。

Claude Code 的 PreToolUse hook 回 `permissionDecision: "ask"` 時，Claude Code 會跳出確認框，由使用者按下才執行；hook 也能比對 MCP 工具（matcher `mcp__.*`）並讀到 `tool_input.confirm`。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 維持現狀（規則＋旗標） | 不打斷工作 | 同意可以被 AI 自己給 |
| B. guard hook 對 `git push`、`ALLOW_PUSH=1`、`release push`／`ship --yes`、`commit --push` 回 ask；另一個 hook 對 `mcp__project-template__*` 帶 `confirm=true` 的呼叫回 ask | 真正的人在迴圈裡；不改既有指令與旗標 | 每次推送、每個 confirm 多按一次；只在 Claude Code 有效（Antigravity 沒有 hook） |
| C. B＋拿掉 `ALLOW_PUSH`，改成只有 hook 放行 | 最嚴 | 手動推送與 CI、Antigravity 都要改流程 |

## 3. 決策與理由

選 **B**（使用者 2026-12-24 決定）。「收工」「發版」照舊代表同意，只是同意變成你在確認框按一次，而不是 AI 自己設環境變數。`ALLOW_PUSH` 留給你在終端機手動推送。

## 4. 影響與代價

- `bash_guard` 新增 ask 規則；`sync` 多合併一個 MCP 的 PreToolUse hook；SPEC-021 加需求。
- 互動 session 每次推送多一個確認框；`-p`／自動化流程沒有人能按，推送會停住（這正是目的）。
- RULE-CORE-010 的說明改成「同意由確認框給」。

## 相關文件

- [SPEC-022](../specs/022-structural-hardening.md)
