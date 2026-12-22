# ADR-012：評估改用 copier 做範本更新（草稿）

- **狀態**：Proposed <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-020`

## 1. 背景與問題

框架更新目前由自己寫的 `update_framework.py` 負責：依 `framework.lock` 的雜湊判斷「沒改過的覆蓋、改過的另存 `*.template`」，不做三方合併；專案改過的檔案要人工合併。業界的範本工具 copier 支援「範本版本之間的差異套用到專案」（三方合併）與問答式產生。2026-12-22 深度掃描（SPEC-011）建議評估。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 維持 `update_framework.py` | 已有完整測試與 SPEC；只用標準函式庫；和 external 模式（SPEC-009）、scale、ADR／ISSUE 流程整合 | 衝突檔要人工合併；更新邏輯要自己維護 |
| B. 產生與更新都改用 copier | 業界常見；三方合併；範本問答 | 新增依賴；要把 `scaffold.py` 的程式化產生改寫成 copier 範本（大量檔案）；hooks、scale、external 模式要重新接；遷移既有專案 |
| C. 只在「衝突檔合併」借用 git 的三方合併（`git merge-file`，以 lock 記錄的版本為共同祖先） | 不加依賴；解決 A 最大的缺點 | 需要在 lock 旁保存上一版範本檔案（或從母版 tag 取） |

## 3. 決策與理由

草稿：建議 C——保留現有流程，只把衝突檔改成三方合併（共同祖先取自母版上一版 tag），得到 copier 最有價值的部分而不重寫產生器。等使用者決定。

## 4. 影響與代價

C：`update_framework.py` 的衝突處理改成 `git merge-file`，合併失敗才留 `*.template`；需要讀得到母版的舊版 tag（本機母版或 `[framework] source`）。B：工作量最大，且和 SPEC-009 的 external 模式重疊。

## 相關文件

- [SPEC-011](../specs/011-collaboration-and-records.md)
