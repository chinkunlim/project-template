# ADR-009：總控台的 `/docs` 只在這一條路徑放寬 CSP

- **狀態**：Accepted
- **日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-014`

## 1. 背景與問題

[SPEC-006](../specs/006-hub-strict-csp.md) 讓母版總控台的每個回應都帶和 `--with web` 範本相同的嚴格 CSP（`script-src 'self'`、`style-src 'self'`）。FastAPI 內建的 `/docs`（Swagger UI）從 `cdn.jsdelivr.net` 載入腳本與樣式、有一段內嵌的初始化腳本、favicon 來自 `fastapi.tiangolo.com`，在嚴格 CSP 下無法顯示。README、`agentctl hub` 與 `web_ui` 的啟動訊息、總控台頁面上的連結都在介紹 `/docs`。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 關閉 `/docs`，只留 `/openapi.json` | 全部路徑一律嚴格 | 要改 4 處說明；使用者少了互動文件 |
| B. 只對 `/docs` 放寬到 FastAPI 實際使用的來源 | `/docs` 照常可用；其他路徑維持嚴格 | `/docs` 頁面允許內嵌腳本與一個 CDN |
| C. 把 Swagger UI 的檔案放進母版自己提供 | 不必放寬 | 要多維護一份第三方檔案與它的更新 |

## 3. 決策與理由

採方案 B（使用者 2026-12-22 決定照建議）。

- `/docs` 頁面由 FastAPI 產生，不顯示使用者資料、沒有可被注入的內容；放寬只影響這一頁。
- 放寬的範圍只到 FastAPI 實際使用的來源：`script-src` 與 `style-src` 加 `https://cdn.jsdelivr.net`，`script-src` 加 `'unsafe-inline'`（初始化腳本），`img-src` 加 `https://fastapi.tiangolo.com`（favicon）。
- 總控台頁面、JSON API、靜態檔與其他路徑一律使用嚴格 CSP。

## 4. 影響與代價

- `/docs` 依賴 `cdn.jsdelivr.net`：離線時互動文件無法顯示，`/openapi.json` 不受影響。
- FastAPI 改了 Swagger UI 的來源時，`/docs` 會被 CSP 擋下；測試檢查 `/docs` 的 CSP 涵蓋 FastAPI 目前使用的網址。
- 同步修改：`src/project_template/entrypoints/web_ui.py`（資安標頭）。
