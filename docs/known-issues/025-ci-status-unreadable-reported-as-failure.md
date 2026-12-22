# ISSUE-025：An unreadable CI status (network timeout) was reported as a CI failure

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`-`（建立時沒有任務卡；新增此檔的 commit：07898fb）

## 1. 現象

推送 v3.11.0 後，`release push --yes` 印出「❌ CI 沒有通過」，並建議發 v3.11.1 修正；實際上 CI 兩個 run 都還在執行，之後都成功。

- **錯誤訊息**：`gh run list failed: … net/http: TLS handshake timeout`、`❌ 讀不到 CI 狀態（gh 沒有登入或 repo 沒有 GitHub remote）`、`❌ CI 沒有通過。v3.11.0 已公開…`
- **重現步驟**：連 api.github.com 不穩時執行 `agentctl release push --yes` 或 `agentctl ci --wait`。
- **影響範圍**：Agent 會以為發版失敗，去發一個不需要的修正版；`commit --push --wait-ci` 也一樣。

## 2. 根本原因

`.agents/bin/ci_status.py`：`wait_for()` 第一次 `gh run list` 失敗（`fetch_runs()` 回傳 None）就把狀態當成 `error` 立刻結束，不重試；`main()` 對讀不到、沒有 run 和失敗都回傳 1。`.agents/bin/release_tag.py` 的 `push_cmd` 把任何非 0 都說成「CI 沒有通過」。和 ISSUE-022 同一類：網路錯誤被當成結果。

## 3. 修正或規避方式

- `wait_for()` 讀取失敗時繼續重試到逾時，只有 `success`／`failure` 才提前結束，逾時時回傳最後一次讀到的結果。
- `main()` 的結束碼：0 通過、1 失敗、3 還在執行、4 讀不到（`UNKNOWN`，訊息寫明「不代表 CI 失敗」）；沒有任何 run 也算讀不到，不算失敗。
- `release push` 遇到 3／4 時說明 tag 已推送、稍後用 `agentctl ci --wait` 確認，不再建議發修正版。

## 4. 防回歸

`tests/test_agent_efficiency.py` 的 `CiStatusTest.test_failed_reads_are_retried_until_a_result` 與 `test_unreadable_status_exits_4_not_1`。

## 相關文件

- [SPEC-010](../specs/010-rules-at-the-right-moment.md)
