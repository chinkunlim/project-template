# ADR-012：框架更新時，專案改過的檔案用三方合併（不改用 copier）

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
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

選 C（2026-12-22 使用者決定）：保留現有的 `update_framework.py`，只把「專案改過的框架檔」改成三方合併。共同基準是專案上次安裝時的母版版本（`framework.lock` 的 `template_commit`，從母版 git 取出），用 `git merge-file` 合併「專案目前的檔案」與「母版的新版本」：合併成功直接寫回；兩邊改到同一行才另存 `*.template` 給人合併。合併後的檔案在 lock 記下母版新版的雜湊，下次更新仍會看出專案的修改並再次合併，不會被直接覆蓋。不採用 copier：要重寫整個產生器，且和 external 模式（SPEC-009）重疊。

## 4. 影響與代價

`update_framework.py` 的衝突處理改成 `git merge-file`（`merge_conflicts`），測試見 `tests/test_update_merge.py`。需要讀得到 lock 記錄的母版 commit；讀不到（例如 `unversioned`）時維持舊做法（留 `*.template`）。

## 相關文件

- [SPEC-011](../specs/011-collaboration-and-records.md)
- [ADR-013](013-update-removes-retired-files-and-migrates-agents-md.md)
- [SPEC-013](../specs/013-upgrade-old-projects.md)
- [ISSUE-048](../known-issues/048-update-all-counts-auto-merged-conflicts.md)
