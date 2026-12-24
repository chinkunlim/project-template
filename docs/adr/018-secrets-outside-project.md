# ADR-018：秘密移出專案資料夾，放 ~/.config/<專案>/

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：2026-12-24 深度檢查

## 1. 背景與問題

RULE-CORE-005 讓 API key、token 放在專案根目錄的 `.env`。deny 清單擋 `Read(.env)` 與 `cat .env`，但 2026-12-24 實測 `grep -r <字> .` 會把 `.env` 的內容印出來；遞迴搜尋、`tar`、`cp -r`、上傳整個資料夾的工具都會帶到它，hook 也無法從指令看出會讀到哪些檔。只要秘密在 AI 天天搜尋的資料夾裡，就擋不完。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 維持 `.env` | 不用改 | 遞迴讀取擋不住 |
| B. 秘密放 `~/.config/<專案>/secrets.env`（權限 600，deny 清單已擋 `Read(~/.config/<專案>/**)`），`.env` 只放非秘密設定（`DATA_DIR`、port）；`config` 層兩個都讀 | AI 在專案裡怎麼搜都碰不到秘密；憑證檔本來就放那裡（RULE-CORE-005 後半） | 要改 config 範本、`doctor`、文件；既有專案要搬一次 |
| C. 用系統鑰匙圈（macOS Keychain） | 最安全 | 跨平台與 CI 複雜；離線測試麻煩 |

## 3. 決策與理由

選 **B**（使用者 2026-12-24 決定）。`doctor` 發現 `.env` 裡有像秘密的值時提醒搬家，並提供 `agentctl secrets move` 一次搬好（不自動搬，不刪原檔前先備份）。

## 4. 影響與代價

- 改 RULE-CORE-005 文字、config 範本（新專案）、`doctor` 檢查、`.env.example` 說明。
- 既有專案的程式若直接讀 `.env` 的秘密，要改成走 config 層（多數專案已經是）。
- 發版時需要一個 system 規模的規格（改安裝與設定）。
