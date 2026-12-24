# ISSUE-064：secrets 檢查把憑證檔路徑與前端公開變數當成秘密

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

v3.25.0 更新後 chhskel 的 GOOGLE_CREDENTIALS_PATH、GOOGLE_TOKEN_PATH 與 junior 的 VITE_SUPABASE_ANON_KEY 被 doctor／secrets check 列為秘密

- **錯誤訊息**：`⚠️ .env 有秘密：GOOGLE_CREDENTIALS_PATH、GOOGLE_TOKEN_PATH`
- **重現步驟**：在 `.env` 寫 `GOOGLE_TOKEN_PATH=/Users/me/.config/app/token.json`，執行 `agentctl secrets check`
- **影響範圍**：v3.25.0 的 `doctor` 與 `secrets check`；照做 `secrets move` 會把 Vite 前端需要的變數搬走，讓前端建置壞掉

## 2. 根本原因

.agents/lib/secret_env.py 的 secret_keys 只看名稱是否含 KEY／TOKEN／CREDENTIAL，沒有排除路徑值與 VITE_ 這類打包進前端、本來就公開的變數
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

排除看起來是檔案路徑的值與 VITE_、NEXT_PUBLIC_、EXPO_PUBLIC_、PUBLIC_、REACT_APP_ 開頭的變數（相關程式碼註解加 `Refs: ISSUE-064`）

## 4. 防回歸

`tests/test_adr018.py` 的 `SecretEnvTest`（`test_paths_and_public_variables_are_not_secrets`）。
