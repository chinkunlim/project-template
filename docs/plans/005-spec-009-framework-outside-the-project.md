# PLAN-005：SPEC-009 框架不再複製進每個專案

- **工作規模**：system（角色數依規模：feature 不需要、module 3 個、system 11 個）
- **任務 / 規格**：TASK-018 / [SPEC-009](../specs/009-framework-outside-project.md)
- **日期**：2026-12-22
- **狀態**：實作中 <!-- 草稿 | 使用者確認 | 實作中 | 完成 -->

## 心智圖

```mermaid
mindmap
  root((框架移出專案))
    PM
      Agent 少讀 1.6 萬行
      指令不變
    架構
      專案根目錄與框架位置分開
      每版一份共用快取
    後端
      bin 腳本改用環境變數
      framework path/exec
    QA
      既有測試全過
      外部框架副本的端對端測試
    資安
      秘密掃描 fail closed
      tag 驗證
    DevOps
      CI 取得鎖定版本
    維運
      離線可用
      可切回 vendored
```

## 各角色的計畫

### PM

- **要求**：Agent 在專案裡只看到專案自己的程式；使用者的指令與習慣不變。
- **驗收條件**：`external` 模式的專案沒有 `.agents/bin`、`.agents/lib`；`python3 scripts/agentctl.py <任何子指令>` 結果與 `vendored` 相同（S1）。
- **不做什麼**：不改子指令；不強迫既有專案遷移。

### 架構

- **要求**：「專案在哪裡」與「框架在哪裡」是兩件事，用環境變數傳遞；版本由 `framework.lock` 決定。
- **驗收條件**：框架副本放在任意資料夾都能操作指定的專案（S1）；兩個版本可並存。
- **不做什麼**：不把框架放進專案的虛擬環境（框架只用標準函式庫）。

### 後端

- **要求**：`.agents/bin` 的 32 個腳本改用 `AGENTCTL_PROJECT_ROOT`；框架內部互相引用一律相對於腳本。
- **驗收條件**：`framework path`／`exec`（S2）；未設定環境變數時行為不變（R1.5，完整測試）。
- **不做什麼**：不重寫腳本邏輯，只改路徑來源。

### 前端

- **要求**：總控台與網頁不受影響。
- **驗收條件**：SPEC-006 的測試照常通過。
- **不做什麼**：不新增畫面。

### UX

- **要求**：錯誤訊息直接說「缺什麼、執行哪個指令」。
- **驗收條件**：找不到框架或版本不符時，一行說明加一個可執行的指令（S4）。
- **不做什麼**：不自動改用別的版本。

### QA

- **要求**：既有測試全部通過；新的情境有端對端測試。
- **驗收條件**：S1–S5 有測試；完整測試 OK。
- **不做什麼**：不刪除既有測試。

### 資安

- **要求**：找不到框架時，秘密掃描不能被靜默略過；取得框架只用使用者設定的來源。
- **驗收條件**：沒有 `.agents/bin` 又找不到框架時 pre-commit 擋下（S4）；含 token 的 commit 在 external 模式仍被擋（S3）。
- **不做什麼**：不從 PyPI 或其他第三方來源下載。

### DevOps

- **要求**：CI 用和本機相同的框架版本。
- **驗收條件**：`external` 模式的 CI 先取得鎖定版本再跑 `check`（階段 2）。
- **不做什麼**：階段 1 不改 CI。

### 資料

- **要求**：不碰 `DATA_DIR` 與使用者設定。
- **驗收條件**：切換模式不改 `.env`、`project.toml` 以外的使用者檔案。
- **不做什麼**：不搬移資料。

### 文件

- **要求**：README、`GIT_AND_VERSIONING.md` 與 ADR-011 寫清楚兩種模式與如何切換。
- **驗收條件**：`agentctl help 框架` 找得到指令；`docs lint` 0 錯誤。
- **不做什麼**：不在 AGENTS.md 加常駐內容。

### 維運

- **要求**：離線可用、可以切回原本的做法。
- **驗收條件**：取得過的版本離線可執行；`framework mode vendored --yes` 還原（階段 2）。
- **不做什麼**：不刪除 `vendored` 模式。

## 角色衝突（由使用者決定）

| 衝突 | 角色 A 的主張 | 角色 B 的主張 | 使用者的決定 |
|---|---|---|---|
| 發佈方式 | 架構／維運：每個版本一份共用快取，多版本並存、離線可用（Gradle Wrapper、pre-commit 的做法） | ADR-011 原文：`uv tool install` 全域安裝（一台電腦只有一個版本） | 2026-12-22：每版共用快取，修訂 ADR-011 |
| 新專案預設模式 | PM：專案越乾淨越好，預設 external | 維運／DevOps：先在母版與一個真實專案驗證，預設維持 vendored | 2026-12-22：預設維持 vendored |

## 實作步驟

> 每完成一步執行 `agentctl plan done PLAN-NNN <步驟>`；全部完成用 `--all`（狀態一起改成「完成」）。

1. [ ] 階段 1：bin 腳本改用 `AGENTCTL_PROJECT_ROOT`，框架內部路徑相對於腳本（R1.1）
2. [ ] 階段 1：`agentctl framework path|exec`（R1.2）
3. [ ] 階段 1：hooks 經啟動檔執行、秘密掃描 fail closed（R1.3）
4. [ ] 階段 1：skills 腳本找 lib 的順序（R1.4）
5. [ ] 階段 1：S1–S5 測試與完整測試（R1.5）
6. [ ] 階段 2：`framework_store`：從 `[framework] source` 取出 tag 到 `~/.cache/agentctl/<版本>/`（R2.2）
7. [ ] 階段 2：啟動檔在 external 模式用快取的框架（R2.2）
8. [ ] 階段 2：`framework mode external|vendored`（R2.3）
9. [ ] 階段 2：update 在 external 模式不寫 bin/lib（R2.4）
10. [ ] 階段 2：CI 取得鎖定版本（R2.5）
