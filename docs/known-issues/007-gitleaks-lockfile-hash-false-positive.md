# ISSUE-007：gitleaks 把 framework.lock 的雜湊誤判成金鑰，新專案第一次推送被擋下

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-15
- **Agent**：`claude-code`
- **任務**：`TASK-005`（依新增此檔的 commit 7129a17 補記）

## 1. 現象

安裝 gitleaks 後，任何新專案第一次 git push 都被 pre-push 擋下：.agents/framework.lock 中 secret_rules.py、fastapi_mcp.md 等行被回報為 generic-api-key。沒裝 gitleaks 時（備用規則）不會發生，所以階段 2 的測試沒有發現。

- **錯誤訊息**：`❌ [PRE-PUSH BLOCKED] 要推送的 commit 含秘密或個資（gitleaks）：9cf44a00  .agents/framework.lock:59  generic-api-key  RE***`
- **重現步驟**：安裝 gitleaks（`brew bundle --file Brewfile`）→ 用 `init_project.py` 建立新專案 → 加一個 remote → `ALLOW_PUSH=1 git push -u origin main`。
- **影響範圍**：所有用母版 v3.6.0 之後（SPEC-003 階段 2）建立、且電腦裝了 gitleaks 的專案；母版自己的 3 個推送測試也因此失敗。

## 2. 根本原因

gitleaks 內建的 generic-api-key 規則以「關鍵字（secret、api、key、token…）＋高熵字串」判斷。framework.lock 每行是「檔案路徑: SHA-256」，路徑含 secret 或 api 時，後面的 64 位十六進位雜湊就符合規則。框架的 gitleaks-base.toml 只有 useDefault，沒有排除只存雜湊的鎖定檔。

## 3. 修正或規避方式

在 .agents/lib/gitleaks-base.toml 加全域 [[allowlists]]，以 paths 排除只存雜湊的檔案：.agents/framework.lock、docs/standards/rules.lock.json、uv.lock、pnpm-lock.yaml。專案的 .gitleaks.toml 繼承這份設定，agentctl update 後既有專案也會生效。（相關程式碼註解加 `Refs: ISSUE-007`）

## 4. 防回歸

tests/test_spec003_phase2.py 的 PushScanTest.test_fresh_project_passes_gitleaks：剛建立的專案用 gitleaks 掃描必須通過（電腦有 gitleaks 時執行）；已確認移除修正後此測試失敗。
