# SPEC-NNN：<功能名稱>

- **狀態**：Draft <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：YYYY-MM-DD
- **相關任務 / ADR**：TASK-NNN / ADR-NNN
- **工作規模**：feature | module | system（理由：…；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

這個功能要解決什麼問題？成功的樣子是什麼？

## 2. 使用情境

誰、在什麼情況下、做什麼。

## 3. 需求

> 每條需求一個固定編號 `R1`、`R2`…，不重用；取消的需求標 `[Superseded by ADR-NNN]`，不刪除。

- **R1**：
- **R2**：

### 不做 (Out of scope)

> 必填：明確寫出這次**不做**什麼，避免範圍越做越大。

- （不做的事）

## 4. 介面 / API

輸入、輸出、錯誤情況（必要時附範例 JSON）。

## 5. 驗收標準 (BDD Given / When / Then)

> 每個場景一個固定編號 `S1`、`S2`…（含正常路徑、邊界條件、錯誤處理）。
> 對應的測試在 docstring 標 `@spec SPEC-NNN S1`；狀態改為 Implemented 後，`agentctl check` 會檢查每個場景都有測試。

- **S1（正常路徑）**：
  - **Given** <前置條件 / 初始狀態>
  - **When** <觸發動作 / 呼叫方式>
  - **Then** <預期結果 / 回傳與狀態變化>
- **S2（錯誤或邊界）**：
  - **Given** <異常輸入 / 未授權 / 空資料>
  - **When** <觸發動作>
  - **Then** <預期錯誤碼 / 防護行為>

## 6. 未決問題

- 尚待確認的事項
