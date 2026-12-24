# ISSUE-056：Bash 守門 hook 擋不住略過 git hook 與刪除遠端分支的寫法

- **狀態**：🔴 未解決 (Open)
- **發現日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

實測放行：`git push --no-verify`、`git commit --no-verify`、`git -c core.hooksPath=/dev/null push`、`git push origin :main`、`git push --delete origin main`、`git push --mirror`、`find . -exec sh -c 'id' \;`、`curl -o i.sh … && bash i.sh`、`python3 -m pip install`、`uv pip install`、`pnpm dlx`。

- **影響範圍**：`--no-verify` 與 `core.hooksPath` 讓 pre-push 同意檢查與 pre-commit 秘密掃描整個失效；刪除遠端分支不可逆。

## 2. 根本原因

`bash_guard.judge_words()` 只比對指令名稱與 `push` 的 force 選項；沒有處理略過 hook 的選項、刪除 refspec、出現在 `-exec` 參數裡的 shell，也沒有直譯器層的安裝（ADR-016 明說不做方案 D，但 `-m pip install` 與 `uv pip install` 可精準比對）。

## 3. 修正或規避方式

尚未修正（2026-12-24 深度檢查發現，待使用者決定修正方式）。

## 4. 防回歸

TODO（必填）: 對應的測試檔與測試名稱，並確認還原修正後這個測試會失敗。狀態標「已根治」前必須填好。
