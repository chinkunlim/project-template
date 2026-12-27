# ISSUE-080：Gaps from the seventh review: credential reads, remote changes and two regressions from ISSUE-079

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-26
- **Agent**：`-`
- **任務**：`-`

## 1. 現象

gh auth token, git credential fill and reads of gh hosts.yml, .netrc and other credential stores ran without a dialog; git remote set-url changed where pushes go without a dialog; pnpm add -g passed the no-global-install rule; rsync --delete ran without a dialog; key names with a prefix over 64 characters were no longer masked; a second update_all batch of the same version was missing from the fleet log; CI checkout kept the GitHub token in .git/config

- **錯誤訊息**：守門對 `gh auth token`、`git credential fill`、`cat ~/.config/gh/hosts.yml`、`git remote set-url origin …`、`pnpm add -g x`、`rsync -a --delete src/ ./` 回傳 `pass`；`redact('a'*70 + '_token=…')` 原樣保留值
- **重現步驟**：用 `bash_guard.judge()` 判斷上列指令；對 `redact()` 餵 70 字元前綴的鍵名；同一版用 `update_all --only` 分兩批更新
- **影響範圍**：Bash 守門、母版與各專案的 log 遮蔽、FLEET_UPDATE_LOG、母版與各專案的 CI workflow

## 2. 根本原因

`guard_paths.SECRET_RE` 只列 `.env`、`secrets.env`、`.ssh`、`.aws` 與 `~/.config` 第一層，沒有其他工具的登入檔，也沒有會印出 token 的指令；`bash_guard._git_verdict()` 只看推送與丟掉修改，`remote set-url` 不在其中；`_installer()` 只擋 `pnpm dlx`；`deletes_unknown()` 沒有 rsync。ISSUE-079 把 `_ASSIGNED` 的鍵名前綴限制在 64 字元，起點又只能在一串字元開頭，所以前綴更長就不遮蔽；`fleet_log.add_row()` 看到同一版已有一列就直接跳過。`actions/checkout` 預設 `persist-credentials: true`，`security_check.ci_issues()` 沒有檢查。
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

Credential files and token-printing commands ask; remote and insteadOf changes ask; pnpm -g is blocked; rsync --delete and --remove-source-files ask; the key prefix bound is 256 (still linear because matches start at a run); a later batch merges into the version's fleet row; checkout sets persist-credentials: false in the template, in generated projects, and in project workflows on update (action_pins), and the hardening check asks for it; update_all commits the fleet log row locally so the template stays clean (user decision; never pushed); a project's own .npmrc and `git config <key>` reads still pass; the workflow updater handles `with:` written above `uses:`（相關程式碼註解加 `Refs: ISSUE-080`）

## 4. 防回歸

tests/test_issue080.py::GuardTest、LongKeyTest、FleetMergeTest、CheckoutCredentialsTest

## 相關文件

- [SPEC-021](../specs/021-bash-guard-hook.md)
- [ISSUE-081](081-eighth-review-gaps.md)
