# ISSUE-079：Gaps from the sixth review: unmasked tracebacks, slow masking rules, a fail-open push scan

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-26
- **Agent**：`-`
- **任務**：`-`

## 1. 現象

Tracebacks reached log files unmasked; one 50 KB line of dots took 48 s to mask; the push scan let a push through when git could not list the outgoing commits; yarn, bun and corepack passed the pnpm-only rule; find -delete, xargs rm, dd and truncate ran without a dialog; FLEET_UPDATE_LOG missed four releases; prune accepted a negative age

- **錯誤訊息**：`app.log` 第 6 行 `RuntimeError: call failed https://api.example.com/v1?api_key=sk-aaaa…`（token 原樣）；`redact('a.' * 25000)` 48.6 秒；`push_scan.run([['111…..222…']])` 回傳 0
- **重現步驟**：`setup_logging` 後 `logger.exception()` 一個訊息含 token 的例外；對 `redact()` 餵 50 KB 的 `a.a.a…` 或 `----`；讓 pre-push 收到本機沒有的遠端 commit；守門判斷 `yarn add x`、`find . -delete`
- **影響範圍**：母版與 5 個剛接上遮蔽的專案的 log 檔、框架 log 與對話紀錄的遮蔽、推送前秘密掃描、Bash 守門、車隊更新紀錄

## 2. 根本原因

`RedactFilter.filter()` 與 `log_redaction.HOOK_BLOCK` 的 `_masked_record()` 只改 `record.msg`，traceback 由 Formatter 之後從 `exc_info` 產生，沒有經過 `redact()`。`redaction.py` 的 `_ASSIGNED`、`_FLAG`、`_URL_USERINFO`、`_EMAIL` 用沒有上限的 `*`／`+`，而且從每個 `\b` 位置都重新嘗試，長字串變成平方時間。`gitrun.out()` 把 git 失敗和「沒有輸出」都回成 ""，`push_scan.run()` 因此把列不出的 commit 當成沒有要推送的東西。`bash_guard._installer()` 只認 npm／npx／pip，`_wide_delete()` 只看 `rm` 的明確目標，看不到 `xargs`、`find -delete`、`dd of=`。FLEET_UPDATE_LOG 只能手寫。`--older-than` 用 `type=int`。
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

Filters and the adopt hook also mask exc_text and stack_info; regexes are bounded and start only at the beginning of a run; gitrun.checked() returns None on failure so the push scan blocks, and an unknown remote commit scans `<local> --not --remotes`; yarn, bun and corepack are blocked; xargs rm, find -delete/-exec rm, dd of=, truncate and shred ask; update_all writes the fleet log row; --older-than must be positive; agentctl update replaces unchanged earlier copies of redaction.py and the hook (sha256 match), and `redaction adopt --from <template> --yes` replaces edited ones after the user confirms (user decision)（相關程式碼註解加 `Refs: ISSUE-079`）

## 4. 防回歸

tests/test_issue079.py::TracebackMaskingTest、LinearMaskingTest、PushScanFailClosedTest、GuardTest、FleetLogTest、PruneAgeTest、RefreshTest

## 相關文件

- [SPEC-021](../specs/021-bash-guard-hook.md)
- [ISSUE-080](080-seventh-review-gaps.md)
