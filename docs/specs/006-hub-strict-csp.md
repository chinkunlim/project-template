# SPEC-006：母版總控台套用嚴格 CSP

- **狀態**：Implemented
- **日期**：2026-12-22
- **相關任務 / ADR**：TASK-014 / [ADR-009](../adr/009-hub-docs-page-relaxed-csp.md)；ROADMAP R-03（由 [SPEC-003](003-integrate-gemini-feedback.md) R5.4、R6.1 移出）
- **工作規模**：module（理由：改總控台前端的檔案結構與 HTTP 回應標頭，跨 `entrypoints` 與網頁檔；不改分層、發版或安裝流程；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

新專案的 `--with web` 範本已經預設嚴格 CSP（`script-src 'self'`、`style-src 'self'`，SPEC-003 R5.4），母版自己的總控台（`agentctl hub`、`src/project_template/entrypoints/web/index.html`）卻沒有，規則和母版本身不一致。總控台能建立專案、推送、更新與執行 `agentctl` 指令，如果頁面被注入一段腳本，影響範圍是使用者所有的專案。

現況（2026-12-22 盤點）：

- 回應沒有任何 CSP 或其他資安標頭。
- 整頁是一個 912 行的 `index.html`，內含一個內嵌 `<script>` 和一個 `<style>`。
- 18 處 `style="…"`，其中 2 處寫在 JS 產生的 HTML 裡（含啟動中彈出視窗的文字）。
- 6 處 `confirm()`。
- 沒有 `onclick="…"` 這種寫在屬性裡的事件（都用 `.onclick = …` 指定，嚴格 CSP 允許）。
- 所有 `fetch` 都是同源；外部網址只用 `window.open` 開新分頁（不受 `connect-src` 限制）。

成功的樣子：總控台的每個回應都帶和 `--with web` 範本相同的資安標頭，頁面在嚴格 CSP 下功能不變，CSP 違規 0、主控台錯誤 0，且有測試防止之後又加回內嵌腳本或樣式。

## 2. 使用情境

- 使用者用 `agentctl hub` 開總控台，照常建立專案、看總覽、推送、更新、啟動子專案網頁，感覺不到差異。
- 要確認一個會改檔案的動作（例：推送、更新全部專案）時，頁面內出現確認對話框，可用鍵盤操作（預設焦點在「取消」，Enter 按下目前焦點的按鈕、Esc 取消），不再是瀏覽器原生的 `confirm()`。
- 之後有人在 `index.html` 加了一個 `style="…"` 或內嵌 `<script>`，測試立刻失敗並指出檔案和行號。

## 3. 需求

- **R1**：總控台每個回應（頁面、JSON API、靜態檔、錯誤回應）都加上資安標頭：`Content-Security-Policy`、`X-Content-Type-Options: nosniff`、`Referrer-Policy: no-referrer`、`X-Frame-Options: DENY`、`Permissions-Policy`（預設全部關閉）。CSP 的內容和 `--with web` 範本的 `CSP` 相同，並有測試確認兩者一致。
- **R1.1**：`/mcp`、`/openapi.json` 與 `/docs` 不能因為標頭而壞掉。FastAPI 內建的 `/docs`（Swagger UI）會從外部 CDN 載入腳本與樣式，還有一段內嵌的初始化腳本，嚴格 CSP 下無法顯示；處理方式見 §6 D4，決定後寫進 ADR。
- **R2**：頁面拆成 `web/index.html`（結構）、`web/app.js`（ES module 入口）與 `web/app.css`，由總控台以同源路徑提供。實作時 `app.js` 超過檔案長度建議，依職責再拆成 `core.js`、`jobs.js`、`forms.js`、`projects.js`、`feedback.js`，由 `app.js` 匯入；伺服器只提供 `web/` 裡名稱為小寫英數與 `-` 的 `.js`、`.css`（`entrypoints/page_routes.py`），其他名稱回 404。靜態檔回應 `Cache-Control: no-cache`（每次重新驗證，改版後不會拿到舊檔）。
- **R3**：頁面、`app.js` 產生的 HTML、彈出視窗都不使用 `style="…"`；改用 `app.css` 的 class。啟動中彈出視窗（`about:blank`，會繼承 CSP）改成不帶樣式的純文字或 class。
- **R4**：6 處 `confirm()` 改成頁面內的確認對話框（`<dialog>`，`await ask(message)` 回傳 true／false）；對話框可用鍵盤操作，Esc 等於取消，預設焦點在「取消」。不使用 `alert()`、`prompt()`。
- **R5**：新增靜態檢查測試：`index.html`、`app.js`、`app.css` 不含內嵌 `<script>` 內容、`<style>` 標籤、`style=` 屬性、`on<事件>=` 屬性、`confirm(`／`alert(`／`prompt(`、`eval(`／`new Function(`；失敗時列出檔案與行號。
- **R6**：瀏覽器驗收：在 Claude 內建瀏覽器開總控台，切換所有分頁並開關每個對話框，CSP 違規 0、主控台錯誤 0；結果記錄在任務卡。

### 不做 (Out of scope)

- 不把 `.onclick = …` 全部改寫成 `data-on-*` 分派器：嚴格 CSP 允許用屬性指定事件，改寫只增加風險（見 §6 D1）。
- 不重新設計總控台的版面或功能，畫面外觀維持原樣。
- 不做 CSP 違規回報端點（`report-to`）、nonce／hash、Trusted Types。
- 不改子專案的網頁（它們由 `--with web` 範本負責）。
- 不把 Playwright 加進母版 CI（見 §6 D3）。

## 4. 介面 / API

- `GET /` → `index.html`（`Cache-Control: no-store`，維持現狀）。
- `GET /<name>.js`、`GET /<name>.css` → `web/` 裡的頁面模組與樣式（`Cache-Control: no-cache`，`Content-Type` 分別為 `text/javascript`、`text/css`；名稱不合規或檔案不存在回 404）。
- 所有回應增加 R1 的標頭；既有 API 的路徑、輸入與輸出不變。
- `app.js` 內新增 `ask(message: string): Promise<boolean>`，取代 `confirm()`。

## 5. 驗收標準 (BDD Given / When / Then)

- **S1（資安標頭）**：
  - **Given** 總控台的 app（`create_app()`）
  - **When** 請求 `/`、`/api/info`、`/app.js` 與一個不存在的路徑
  - **Then** 每個回應都帶 R1 的五個標頭，CSP 含 `script-src 'self'` 與 `style-src 'self'`
- **S2（和範本一致）**：
  - **Given** 總控台的 CSP 與 `--with web` 範本的 `CSP` 常數
  - **When** 比較兩者
  - **Then** 內容相同；之後只改其中一個時測試失敗
- **S3（頁面拆檔）**：
  - **Given** 總控台
  - **When** 請求 `/`、`/app.js`、`/app.css`
  - **Then** `index.html` 以 `<script type="module" src="/app.js">` 與 `<link rel="stylesheet" href="/app.css">` 載入，兩個靜態檔回應 200、`Cache-Control: no-cache`
- **S4（沒有內嵌腳本與樣式）**：
  - **Given** `index.html`、`app.js`、`app.css`
  - **When** 執行 R5 的靜態檢查
  - **Then** 沒有任何違規；在測試資料裡加一行 `style="x"` 時檢查失敗並指出行號
- **S5（頁面內確認）**：
  - **Given** `app.js`
  - **When** 搜尋 `confirm(`、`alert(`、`prompt(`
  - **Then** 找不到；`index.html` 有確認用的 `<dialog>`，`app.js` 匯出或定義 `ask`
- **S6（MCP 與 API 不受影響）**：
  - **Given** 加上資安標頭後的總控台
  - **When** 呼叫既有的 API 測試與 `/mcp` 初始化
  - **Then** 既有測試全部通過，`/openapi.json` 仍可取得
- **S7（瀏覽器驗收）**：
  - **Given** 在 Claude 內建瀏覽器開啟的總控台
  - **When** 切換每個分頁、開關每個對話框、觸發一次確認對話框並取消
  - **Then** CSP 違規 0、主控台錯誤 0。自動化的部分（每個對話框都有接上的關閉按鈕、Esc 回傳 false）由測試檢查；瀏覽器結果記錄在 TASK-014（2026-12-22，拆成模組後重做一次：違規 0、錯誤 0，`/docs` 正常顯示）

## 6. 決策（2026-12-22，使用者：照建議）

- D1 不改寫成 `data-on-*`；D2 `confirm()` 改頁面內對話框；D3 不把 Playwright 加進 CI；D4 只對 `/docs` 放寬，見 [ADR-009](../adr/009-hub-docs-page-relaxed-csp.md)。計畫：[PLAN-003](../plans/003-spec-006-strict-csp-for-the-template-hub.md)。

以下是當時的選項與建議，保留作紀錄：

- **D1**：要不要順便把 `.onclick = …` 改寫成 `data-on-*` 分派器？建議**不要**：嚴格 CSP 允許，改寫範圍大、容易漏掉事件。ROADMAP R-03 原文提到「data-on-* 改寫」，若採用此建議，R-03 的說明一併更新。
- **D2**：`confirm()` 改成頁面內 `<dialog>`？建議**要**：SPEC-003 R5.4 已禁用 `confirm/alert/prompt`，母版應一致；`<dialog>` 可用鍵盤操作，也能顯示較長的說明（例：要推送的 commit 清單）。
- **D3**：瀏覽器驗收要不要用 Playwright 進母版 CI？建議**不要**：母版 CI 目前不下載瀏覽器，加了會變慢；改用 R5 的靜態檢查（防止回退）＋ S7 一次性人工驗收。
- **D4**：`/docs`（Swagger UI）在嚴格 CSP 下無法顯示，但 README、`agentctl hub` 與 `web_ui` 的啟動訊息、總控台頁面上的「📖 OpenAPI 文件」連結都在介紹它。建議**只對 `/docs` 這一條路徑放寬 CSP**（允許 FastAPI 使用的 CDN 與它的內嵌初始化腳本），其他路徑維持嚴格；`/docs` 頁面不顯示使用者資料，放寬的影響有限。寫成 ADR。替代做法：
  - 關閉 `/docs`、只留 `/openapi.json`：最嚴格，但要改 4 處說明，使用者少了互動文件；
  - 把 Swagger UI 的檔案放進母版自己提供：不必放寬，但要多維護一份第三方檔案和它的更新。

## 相關文件

- [SPEC-019](019-prompt-injection-defenses.md)
