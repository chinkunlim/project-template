# ISSUE-081：第八次檢查：新版 git config 寫法與直接改 git 設定檔繞過守門

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-27
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

Git 2.46 的 `git config set|unset <key>` 寫法與 `--file` 寫法會繞過 ISSUE-080 的遠端檢查。`git config unset core.hooksPath` 沒有被擋（ISSUE-066 只擋 `--unset`）。用 `echo … >> .git/config`、`sed -i … .git/config` 或 `tee -a ~/.gitconfig` 直接改 git 設定檔也不跳確認框，可以關掉 hook 或改掉推送目的地。

- **錯誤訊息**：守門對 `git config set remote.origin.url https://e/x.git`、`git config --file .git/config remote.origin.url x`、`git config unset core.hooksPath`、`echo '[core] hooksPath = /tmp/h' >> .git/config` 回傳 `pass`
- **重現步驟**：用 `bash_guard.judge()` 判斷上列指令
- **影響範圍**：Bash 守門、Edit 守門（母版與各專案）

## 2. 根本原因

`guard_paths.changes_remote()` 把第一個不是 `-` 開頭的字當成設定鍵。新寫法的第一個字是 `set`／`unset`，`--file` 寫法的第一個字是檔案路徑，所以都比對不到 `remote.*.url`。`hooks_path_change()` 只把 `--unset`／`--unset-all` 當成取消設定，不認得 `unset`。`guard_paths.PROTECTED` 沒有 `.git/config` 與 `~/.gitconfig`，所以 `touches_protected()` 不會對寫入這兩個檔案的指令跳確認框。

## 3. 修正或規避方式

新增 `_config_words()`，去掉選項與選項的值（`--file`、`-f`、`--type` …），並認得 `set`、`unset`、`get`、`list`、`remove-section`、`rename-section` 這些動作。`changes_remote()` 用它判斷，`--edit`／`edit` 也要確認（`GIT_EDITOR` 能改整個檔案）。`hooks_path_change()` 加上 `unset`。`PROTECTED` 加入 `.git/config` 與 `.gitconfig`：用 shell 寫入或 Edit 工具修改時都會跳確認框，`cat`、`grep` 這類讀取照常通過。確認訊息的守門檔案清單加上「git 設定檔」。相關程式碼註解加 `Refs: ISSUE-081`。

## 4. 防回歸

tests/test_issue081.py::RemoteConfigFormsTest、HooksPathUnsetTest、GitConfigFileTest

## 相關文件

- [SPEC-021](../specs/021-bash-guard-hook.md)
- [ISSUE-066](066-guard-gaps-hooks-secrets-github.md)、[ISSUE-080](080-seventh-review-gaps.md)
