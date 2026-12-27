# ISSUE-066：守門放行持久關閉 hook、改守門檔、讀秘密檔、上傳檔案與 gh 合併刪除

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-25
- **Agent**：`claude-code`
- **任務**：第四次深度檢查（PLAN-019 P0）

## 1. 現象

第四次深度檢查用 13 個指令實測 `agentctl guard bash`，這 7 類全部放行（exit 0、沒有 ask）：

- **錯誤訊息**：無（應擋或應問卻放行）
- **重現步驟**：`echo '{"tool_name":"Bash","tool_input":{"command":"git config core.hooksPath /dev/null"}}' | python3 scripts/agentctl.py guard bash`
- **影響範圍**：每個專案。被注入的 AI 可以永久關掉 pre-push 推送同意與秘密掃描、修改守門程式本身、讀出 `~/.config/<專案>/secrets.env` 或用 `curl -d @.env` 送出、`gh pr merge`／`gh repo delete --yes`；Edit／Write 工具改 `.claude/settings.json` 與 hook 也沒有任何 hook。

## 2. 根本原因

`.agents/lib/bash_guard.py` 只看每個單一指令的程式名稱與少數旗標：`core.hooksPath` 只在 `git -c` 的設定裡檢查，沒有看 `git config`；沒有「受保護的路徑」概念（hook 資料夾、守門程式、Claude Code 設定、秘密檔），重導向目標（`> 檔案`）被切成獨立片段後也沒檢查；curl 只看「下載後執行」，不看上傳；`gh` 完全不在判斷內。PreToolUse hook 只註冊了 `Bash` 與 `mcp__.*`。

## 3. 修正或規避方式

- 新增 `.agents/lib/guard_paths.py`（Refs: ISSUE-066）：受保護路徑、秘密檔、上傳、GitHub 寫入的判斷。
- `bash_guard`：`git config` 設定或取消 `core.hooksPath`（不是 `.agents/hooks`）→ 擋；修改受保護路徑（非唯讀程式或重導向目標）、讀寫秘密檔、curl／wget 上傳本機檔、`gh` 的合併／刪除／修改與非 GET 的 `gh api` → ask。
- `agentctl guard edit` 與新的 PreToolUse hook（matcher `Edit|Write|MultiEdit|NotebookEdit`）：改受保護檔案時 ask（使用者 2026-12-25 決定「跳確認框」）；`sync` 會加上、`doctor` 缺少時回報。

## 4. 防回歸

`tests/test_issue066.py`：`BashGapsTest`（`test_turning_hooks_off_for_good_is_blocked`、`test_changing_hooks_or_the_guard_asks`、`test_reading_or_sending_secrets_asks`、`test_irreversible_github_actions_ask`）、`EditGuardTest`（`test_protected_files_ask`、`test_sync_adds_and_doctor_checks_the_edit_hook`）

## 相關文件

- [SPEC-021](../specs/021-bash-guard-hook.md)
- [ISSUE-081](081-eighth-review-gaps.md)
