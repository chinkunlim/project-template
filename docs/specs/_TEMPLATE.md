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

- **必須 (Must)**：
- **可選 (Nice to have)**：
- **不做 (Out of scope)**：

## 4. 介面 / API

輸入、輸出、錯誤情況（必要時附範例 JSON）。

## 5. 驗收標準 (BDD Given / When / Then)

> 每個關鍵行為（含正常路徑、邊界條件、錯誤處理）寫成可對應到 `tests/` 測試案例的場景：

- **場景 1（正常路徑）**：
  - **Given** <前置條件 / 初始狀態>
  - **When** <觸發動作 / 呼叫方式>
  - **Then** <預期結果 / 回傳與狀態變化>
- **場景 2（錯誤或邊界）**：
  - **Given** <異常輸入 / 未授權 / 空資料>
  - **When** <觸發動作>
  - **Then** <預期錯誤碼 / 防護行為>

## 6. 未決問題

- 尚待確認的事項
