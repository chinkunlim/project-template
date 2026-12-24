# ADR-014：新專案預設使用 external 框架模式

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`TASK-029`

## 1. 背景與問題

[ADR-011](011-framework-as-uv-tool.md) 決定框架可以放在專案外的每版共用快取（external），但新專案仍預設 vendored，要等 external 在真實專案驗證後再決定。R-14 已在 gemini-notebook-study-studio 驗證：本機的 status、check、commit 與 hooks、doctor、898 個測試都正常，GitHub CI 也從 GitHub 取到鎖定的版本。使用者 2026-12-23 決定改成預設。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 維持 vendored 預設 | 離線也一定能建立；不需要 tag 已推送 | 每個新專案帶約 2 萬行框架程式，搜尋與圖譜被灌水 |
| B. 一律 external，取不到框架就讓建立失敗 | 行為單純 | 離線或母版版本還沒推送時，完全不能建立專案 |
| C. 預設 external，取不到框架就退回 vendored 並說明 | 平常專案乾淨；離線仍能建立，之後一行指令切換 | 同一個指令在不同網路狀態下結果不同（會印警告說明） |

## 3. 決策與理由

選 C：

- `init_project.py` 預設 `--framework external`。Hub 和 MCP 都經過它，所以一起改變。
- 程式直接呼叫 `scaffold_project()` 時仍預設 vendored，既有呼叫者、測試與舊專案遷移不受影響。
- 母版框架和 tag 完全相同時，直接複製進快取，不必連網；不同時從 `source` 取得，避免把開發中的程式當成某個版本放進共用快取。
- 取不到框架時退回 vendored，印出原因和切換指令，建立專案不會失敗。

## 4. 影響與代價

- 新專案的第一個 commit 就沒有 `.agents/bin`、`.agents/lib`；CI 從 GitHub 取得鎖定版本，所以母版每次發版都要推送 tag，否則新專案的 CI 取不到框架。
- 專案測試不可以直接 import `.agents/bin/…`，要經過 `agentctl framework path`（`framework mode external` 會先檢查並警告）。
- 修訂 SPEC-009 R2.6；規格見 [SPEC-018](../specs/018-external-mode-by-default.md)。

## 5. 修訂（2026-12-24）

實際狀況：既有的六個進行中專案都是 vendored。使用者決定：**新專案維持預設 external；既有專案維持 vendored，不強制轉換**，需要時在專案內執行 `agentctl framework mode external`。`update_all` 對兩種模式都照常更新。
