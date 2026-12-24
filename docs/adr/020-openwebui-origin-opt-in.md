# ADR-020：Hub 預設不開放 Open WebUI 的跨來源寫入

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：2026-12-24 深度檢查

## 1. 背景與問題

Hub（`web_ui.py`）預設把 `http://127.0.0.1:8080`（Open WebUI）列為可跨來源呼叫寫入 API 與 `/mcp` 的來源，並開 CORS。8080 也是許多開發伺服器的預設 port：任何在 8080 跑的網頁（例如某個子專案的開發站、被注入內容的頁面）都能用瀏覽器呼叫 Hub 的寫入 API 與 MCP 工具。`/mcp` 另外允許 `http://127.0.0.1:*` 任何 port 的 Origin（CORS 預檢仍會擋大部分瀏覽器請求，但規則本身過寬）。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 維持預設 | Open WebUI 不用設定 | 8080 上的任何頁面都有寫入權 |
| B. 預設不開放；要用 Open WebUI 時 `--allow-origin http://127.0.0.1:8080`（Hub 啟動時提示）；`/mcp` 的 allowed_origins 只留 Hub 自己的 port 加上指定的來源 | 預設最小權限 | 用 Open WebUI 的人要多一個參數 |
| C. B＋寫入 API 要一次性 token（Hub 啟動時產生） | 連本機其他程式都擋 | Open WebUI 工具要帶 token，設定較繁 |

## 3. 決策與理由

選 **B**（使用者 2026-12-24 決定）。

## 4. 影響與代價

- 改 `create_app()` 預設、`--allow-origin` 說明、Open WebUI 設定文件與測試。
- 正在用 Open WebUI 的人更新後要加參數（Hub 啟動訊息會寫）。

## 相關文件

- [SPEC-022](../specs/022-structural-hardening.md)

## 5. 擴大範圍（2026-12-24，使用者決定）

用 api 附加模組建立的新專案也一樣：`.env` 的 `HTTP_ALLOWED_ORIGINS` 預設為空，`.env.example` 註解寫明要給 Open WebUI 用時加上 `http://127.0.0.1:8080`。既有專案的 `.env` 不動。
