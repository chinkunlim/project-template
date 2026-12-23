# PLAN-013：SPEC-018 external mode by default

- **工作規模**：system（角色數依規模：feature 不需要、module 3 個、system 11 個）
- **任務 / 規格**：TASK-029 / SPEC-018
- **日期**：2026-12-23
- **狀態**：完成 <!-- 草稿 | 使用者確認 | 實作中 | 完成 -->

## 心智圖

```mermaid
mindmap
  root((SPEC-018 external mode by default))
    PM
    架構
    後端
    前端
    UX
    QA
    資安
    DevOps
    資料
    文件
    維運
```

## 各角色的計畫

> 每個角色寫三件事：**要求**（這個角色在意什麼）、**驗收條件**（怎樣才算做到，能寫成測試的寫成 S 編號）、**不做什麼**。

### PM

- **要求**：新專案預設乾淨（不帶 2 萬行框架）；離線或版本未推送時仍能建立專案。
- **驗收條件**：S1、S2、S3。
- **不做什麼**：不自動切換既有專案。

### 架構

- **要求**：切換沿用 SPEC-009 的 `framework mode external`，不寫第二套邏輯；`scaffold_project()` 程式預設不變。
- **驗收條件**：S2；既有 scaffold 測試不需要改。
- **不做什麼**：不刪除 vendored，不改子指令。

### 後端

- **要求**：`init_cli` 新增 `--framework`；`ScaffoldOptions.framework_mode`；切換在 `init_git` 之前。
- **驗收條件**：S1、S2。
- **不做什麼**：不改 Hub／MCP 的參數（它們經過 init_project.py）。

### 前端

- **要求**：Hub 建立專案的畫面不需要改。
- **驗收條件**：Hub 建立的專案自動是 external。
- **不做什麼**：不新增選項 UI。

### UX

- **要求**：退回 vendored 時一行說清楚原因和切換指令。
- **驗收條件**：S3 的警告內容。
- **不做什麼**：不中斷建立流程問問題。

### QA

- **要求**：測試不連網：用 `AGENTCTL_CACHE` 指到預先放好框架的暫存資料夾；退回路徑用讀不到的 source。
- **驗收條件**：S1–S4 都有測試；完整測試通過。
- **不做什麼**：不在測試裡 clone GitHub。

### 資安

- **要求**：秘密掃描與 hooks 在 external 下照常（SPEC-009 已驗證）；只有和 tag 完全相同的框架才放進共用快取。
- **驗收條件**：S4。
- **不做什麼**：不信任未追蹤或已修改的框架檔。

### DevOps

- **要求**：新專案 CI 從 GitHub 取鎖定版本，所以發版必須推送 tag。
- **驗收條件**：ADR-014 寫明；R-14 已驗證 CI。
- **不做什麼**：不改 CI 範本。

### 資料

- **要求**：不碰 DATA_DIR 與使用者資料。
- **驗收條件**：—
- **不做什麼**：—

### 文件

- **要求**：README、ADR-014、SPEC-009 R2.6 標記被取代、建立說明寫 `--framework`。
- **驗收條件**：docs lint、docs links 通過。
- **不做什麼**：不翻譯文件。

### 維運

- **要求**：既有專案不受影響；之後要切換用 `framework mode external --yes`。
- **驗收條件**：update_all 測試照常通過。
- **不做什麼**：不批次切換其他專案。

## 角色衝突（由使用者決定）

| 衝突 | 角色 A 的主張 | 角色 B 的主張 | 使用者的決定 |
|---|---|---|---|
| 無 | — | — | 角色要求不衝突（使用者 2026-12-23 決定 R-09 改成預設，授權推進，未另行確認計畫） |

## 實作步驟

> 每完成一步執行 `agentctl plan done PLAN-NNN <步驟>`；全部完成用 `--all`（狀態一起改成「完成」）。

1. [x] 寫 S1–S4 的失敗測試（RED）
2. [x] `--framework` 參數、`framework_mode` 與切換（GREEN）
3. [x] 文件（README、建立說明）
4. [x] 完整測試與 check 通過，`spec done SPEC-018`
