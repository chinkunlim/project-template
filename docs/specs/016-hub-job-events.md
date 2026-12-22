# SPEC-016：總控台用 SSE 顯示長工作進度

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-23
- **相關任務 / ADR**：TASK-027 / ROADMAP R-23，接續 SPEC-014
- **工作規模**：module（理由：總控台多一個 HTTP 路由與服務函式，前端改用 EventSource；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

總控台跑 `update_all`、建立專案、`git fetch` 等長工作時，網頁每 0.7 秒輪詢 `GET /api/job`，每次重新下載最多 400 行輸出。改用 SSE：一開始送一次完整狀態，之後只送新增的輸出行與狀態變化，工作結束就關閉。成功的樣子：網頁照樣即時顯示輸出，連線失敗時自動退回輪詢；MCP 與 `/api/job` 行為不變。

## 2. 使用情境

使用者在總控台按「更新全部專案」。網頁開始工作後打開 `/api/job/events`，輸出一行一行出現；工作完成時顯示結果表格並重新啟用按鈕。

## 3. 需求

> 每條需求一個固定編號 `R1`、`R2`…，不重用；取消的需求標 `[Superseded by ADR-NNN]`，不刪除。

- **R1**：`services/job_events.py` 的 `job_event_stream(current, timing)` 產生 SSE 文字：第一次送 `event: job`（`job_view` 的完整內容）；之後只在有新輸出行或狀態改變時送 `event: lines`（`{"id", "state", "lines": [新的行]}`）；超過 15 秒沒送東西時送 `: keepalive`；工作不再是 `running` 時送 `event: end`（完整 `job_view`）並結束。沒有工作時直接送 `event: end`（`data: null`）。
- **R2**：同一個串流中途換成另一個工作（id 改變）時，送一次新工作的 `event: job` 完整內容，再繼續。
- **R3**：`GET /api/job/events` 回 `text/event-stream`（`Cache-Control: no-cache`），掛在既有的 web router 之下，沿用本機限定與安全標頭。
- **R4**：`web/jobs.js` 開始工作後用 `EventSource("/api/job/events")` 更新工作面板；收到 `end` 時關閉並呼叫完成的回呼；連線錯誤（還沒收到 `end`）時關閉並改用原本的 `poll()` 輪詢。
- **R5**：只用標準函式庫與既有依賴；`/api/job`、MCP 工具與 `wait_for()` 不變。

### 不做 (Out of scope)

- 不改工作執行方式（仍是一次一個背景工作）。
- 不做多個瀏覽器分頁之間的同步以外的功能（每個分頁各自訂閱）。
- 不把 `update_all` 拆成每個專案一個進度條（輸出行已經逐行顯示）。

## 4. 介面 / API

- `GET /api/job/events` → `200 text/event-stream`：

  ```text
  event: job
  data: {"id": 3, "title": "更新全部專案", "state": "running", "log": ["$ ..."], "result": null, "returncode": 0}

  event: lines
  data: {"id": 3, "state": "running", "lines": ["✅ wk13 已更新"]}

  event: end
  data: {"id": 3, "title": "更新全部專案", "state": "done", "log": [...], "result": {...}, "returncode": 0}
  ```

- `job_event_stream(current: Callable[[], Job | None], timing: StreamTiming) -> Iterator[str]`；`StreamTiming(sleep, interval=0.5, keepalive=15.0, clock=time.monotonic)`。

## 5. 驗收標準 (BDD Given / When / Then)

> 每個場景一個固定編號 `S1`、`S2`…（含正常路徑、邊界條件、錯誤處理）。
> 對應的測試在 docstring 標 `@spec SPEC-NNN S1`；狀態改為 Implemented 後，`agentctl check` 會檢查每個場景都有測試。

- **S1（正常路徑）**：
  - **Given** 一個執行中的工作，輸出依序增加一行、不變、再增加一行，最後完成
  - **When** 讀 `job_event_stream`
  - **Then** 依序送出 `job`、`lines`（只有新的一行）、`lines`、`end`，不變的那次不送
- **S2（沒有工作）**：
  - **Given** 還沒有任何工作
  - **When** 讀 `job_event_stream`
  - **Then** 只送一個 `event: end`，`data: null`
- **S3（保持連線與換工作）**：
  - **Given** 工作 16 秒沒有新輸出，之後被另一個工作取代
  - **When** 讀 `job_event_stream`
  - **Then** 送出 `: keepalive`，換工作時送新工作的 `job` 完整內容
- **S4（路由與網頁）**：
  - **Given** 總控台的 app
  - **When** 請求 `GET /api/job/events`，並讀 `web/jobs.js`
  - **Then** 回 `text/event-stream`；`jobs.js` 用 `EventSource("/api/job/events")`，錯誤時退回 `poll()`

## 6. 未決問題

- 無。
