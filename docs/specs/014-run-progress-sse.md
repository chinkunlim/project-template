# SPEC-014：有網頁的專案用 SSE 推送執行進度

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-23
- **相關任務 / ADR**：TASK-025 / ROADMAP R-07，接續 SPEC-005 R2.3
- **工作規模**：module（理由：新專案多一組 HTTP 路由與一個前端模組，改到 api 與 web 兩個附加元件的產生程式；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

長工作（SPEC-005 的 `DATA_DIR/runs/runs.db`）目前只能用 `agentctl runs` 或 MCP 工具查進度。有網頁的專案要讓頁面即時顯示進度，不用每秒輪詢。成功的樣子：同時有 `api` 與 `web` 的新專案，網頁呼叫 `watchRun(id, …)` 就收到進度更新，工作結束時自動停止；沒有網頁的專案不多任何檔案。

## 2. 使用情境

使用者在專案的本機網頁按下「開始」，後端用 `run_status.start_run()` 登記一次執行並回傳 run id；頁面用 `watchRun(runId, onProgress, onEnd)` 顯示進度條，工作完成或失敗時顯示結果。

## 3. 需求

> 每條需求一個固定編號 `R1`、`R2`…，不重用；取消的需求標 `[Superseded by ADR-NNN]`，不刪除。

- **R1**：同時選 `api` 與 `web` 的新專案產生 `src/<pkg>/entrypoints/http/run_events.py`，提供 `GET /api/runs/{run_id}`（JSON，同 `run_status.get_run`）與 `GET /api/runs/{run_id}/events`（`text/event-stream`），並在 `create_app()` 加入這個 router。
- **R2**：事件串流每 `interval` 秒讀一次 run：內容有變才送 `event: progress`（`data` 是 run 的 JSON）；超過 15 秒沒有送東西時送一行 `: keepalive`；run 不再是 `running` 時送 `event: end` 並結束。run 不存在時回 404（JSON 錯誤），不開串流。
- **R3**：產生 `web/runs.js`，匯出 `watchRun(runId, onProgress, onEnd)`，用同源的 `EventSource`（符合既有 CSP 的 `connect-src 'self'`）；收到 `end` 或連線錯誤時關閉並呼叫 `onEnd`；回傳一個可以提早停止的函式。
- **R4**：只有 `api` 沒有 `web`，或只有 `web` 沒有 `api` 的專案不產生 R1、R3 的檔案（SPEC-005 R2.3）。
- **R5**：產生的程式通過新專案自己的 `agentctl check`（註解、分層、logger、code-review-guard），伺服器照舊只綁 127.0.0.1。

### 不做 (Out of scope)

- 母版總控台網頁接 SSE（ROADMAP 另開一項，等專案端穩定再接）。
- 開始一次執行的 API（各專案的工作不同，由專案自己寫；本規格只負責讀進度）。
- WebSocket、跨網域、驗證以外的存取控制（沿用既有的本機限定與存取模式）。

## 4. 介面 / API

- `GET /api/runs/{run_id}` → `200` run JSON（含 `stuck`）；不存在 → `404 {"detail": "run not found"}`。
- `GET /api/runs/{run_id}/events` → `200 text/event-stream`：

  ```text
  event: progress
  data: {"run_id": "r1", "status": "running", "done": 3, "total": 10, ...}

  : keepalive

  event: end
  data: {"run_id": "r1", "status": "done", ...}
  ```

- `run_event_stream(fetch, run_id, timing)`：先確認 run 存在（不存在丟 `RunNotFound`），再回傳產生上面每一段文字的 iterator；`fetch(run_id)` 回傳 run dict 或 None，`timing` 是 `StreamTiming(sleep, interval=1.0, keepalive=15.0, clock=time.monotonic)`；不靠 HTTP 就能測試。
- `web/runs.js`：`watchRun(runId, onProgress, onEnd) -> stop()`。

## 5. 驗收標準 (BDD Given / When / Then)

> 每個場景一個固定編號 `S1`、`S2`…（含正常路徑、邊界條件、錯誤處理）。
> 對應的測試在 docstring 標 `@spec SPEC-NNN S1`；狀態改為 Implemented 後，`agentctl check` 會檢查每個場景都有測試。

- **S1（正常路徑）**：
  - **Given** 一個 run 依序是 running(1/3)、running(1/3)、running(2/3)、done
  - **When** 讀 `run_event_stream`
  - **Then** 送出兩個 `progress`（重複的那次不送）和一個 `end`，然後結束
- **S2（保持連線）**：
  - **Given** run 一直是同樣的 running 內容，時間經過 16 秒
  - **When** 讀 `run_event_stream`
  - **Then** 送出一行 `: keepalive`
- **S3（不存在）**：
  - **Given** 沒有這個 run id
  - **When** 呼叫 `run_event_stream`
  - **Then** 回報找不到（路由回 404），不送任何事件
- **S4（新專案）**：
  - **Given** 用 `--with api,web` 建立的新專案
  - **When** 看產生的檔案並執行它的 `agentctl check`
  - **Then** 有 `run_events.py`、`web/runs.js`，`create_app()` 加入了 router，check 通過
- **S5（沒有網頁）**：
  - **Given** 只有 `--with api` 的新專案
  - **When** 看產生的檔案
  - **Then** 沒有 `run_events.py` 與 `web/runs.js`

## 6. 未決問題

- 無（總控台是否接 SSE 已排除在本規格外）。

## 相關文件

- [SPEC-016](016-hub-job-events.md)
