# ISSUE-008：gitleaks 的 email 規則把程式字串裡的換行跳脫字元後的 @ 當成 email

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-15
- **Agent**：`claude-code`
- **任務**：`-`（建立時沒有任務卡；新增此檔的 commit：5dad88d）

## 1. 現象

安裝 gitleaks 後，推送掃描把 `tests/test_spec003_phase3.py` 中 `'pass\n\n@mcp.tool()'` 這種字串回報為 pii-email（把跳脫字元的 `n` 和後面的 `@mcp.tool` 連成一個 email）。內建備用規則不會誤判，兩套掃描結果不一致。

- **錯誤訊息**：`❌ [PRE-PUSH BLOCKED] … 7129a173  tests/test_spec003_phase3.py:399  pii-email  RE***`
- **重現步驟**：在公開 repo commit 一行含 `'pass\n\n@mcp.tool()'` 的程式，安裝 gitleaks 後執行 `python3 .agents/bin/push_scan.py --range origin/main..HEAD`。
- **影響範圍**：裝了 gitleaks 的電腦；公開 repo 會被擋下推送，私人 repo 會多一筆誤報警告。

## 2. 根本原因

內建規則 `secret_rules.EMAIL_RE` 用 lookbehind `(?<![\w.+\\-])` 排除反斜線後的字元（ISSUE-005 的修正），但 gitleaks 用 Go 的 RE2，不支援 lookbehind，`gitleaks-base.toml` 的 pii-email 規則因此少了這個條件。

## 3. 修正或規避方式

pii-email 改成 `(?:^|[^A-Za-z0-9._%+\\-])(<email>)` 並設 `secretGroup = 1`，用「前一個字元」代替 lookbehind；allowlist 的 `regexTarget` 改為 `secret`，只比對 email 本身。（相關程式碼註解加 `Refs: ISSUE-008`）

## 4. 防回歸

`tests/test_spec003_phase2.py` 的 `PushScanTest.test_gitleaks_email_rule_matches_fallback`：含 `\n@mcp.tool` 的程式不被回報、真實 email 仍被回報（有 gitleaks 時執行）；已確認還原舊規則後此測試失敗。
