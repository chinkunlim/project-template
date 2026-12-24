# ISSUE-056：Bash 守門 hook 擋不住略過 git hook 與刪除遠端分支的寫法

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

實測放行：`git push --no-verify`、`git commit --no-verify`、`git -c core.hooksPath=/dev/null push`、`git push origin :main`、`git push --delete origin main`、`git push --mirror`、`find . -exec sh -c 'id' \;`、`curl -o i.sh … && bash i.sh`、`python3 -m pip install`、`uv pip install`、`pnpm dlx`。

- **影響範圍**：`--no-verify` 與 `core.hooksPath` 讓 pre-push 同意檢查與 pre-commit 秘密掃描整個失效；刪除遠端分支不可逆。

## 2. 根本原因

`bash_guard.judge_words()` 只比對指令名稱與 `push` 的 force 選項；沒有處理略過 hook 的選項、刪除 refspec、出現在 `-exec` 參數裡的 shell，也沒有直譯器層的安裝（ADR-016 明說不做方案 D，但 `-m pip install` 與 `uv pip install` 可精準比對）。

## 3. 修正或規避方式

`.agents/lib/bash_guard.py`：
- `_git_verdict()`：擋 `-c core.hooksPath=…`、`commit`／`push` 的 `--no-verify`（含 `-n` 短選項）、推送的 `:branch`、`--delete`／`-d`、`--mirror`、`--prune` 與原本的強制推送。
- `judge_words()`：`find -exec`／`-execdir`／`-ok` 後面的指令再判斷一次；`_installer()` 加上 `python -m pip install`、`uv pip install`、`pnpm dlx`；`_wide_delete()` 讓 `rm -r ~`、`/`、`$HOME`、`*` 回 ask。
- `downloaded_files()`＋`runs_download()`：同一行 curl `-o`／wget `-O` 寫出的檔案，之後被直接執行或交給 shell／直譯器時擋下。
- 新訊息 `guard.blocked_hooks`、`guard.blocked_download`、`guard.ask_destructive`；SPEC-021 加 R11、S9。
- 仍擋不住：先寫腳本再用另一個指令執行、`python3 -c` 等直譯器內的動作（ADR-016 已說明，不是安全邊界）。

## 4. 防回歸

`tests/test_spec021.py` 的 `Issue056Test`（每種寫法擋下，相近的正常寫法放行）。
