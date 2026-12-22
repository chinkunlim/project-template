# PLAN-008：SPEC-013 upgrade old projects

- **工作規模**：system（角色數依規模：feature 不需要、module 3 個、system 11 個）
- **任務 / 規格**：TASK-023 / SPEC-013
- **日期**：2026-12-22
- **狀態**：完成 <!-- 草稿 | 使用者確認 | 實作中 | 完成 -->

## 心智圖

```mermaid
mindmap
  root((SPEC-013 upgrade old projects))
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

- **要求**：一次 `update_all --apply` 讓沒有衝突的舊專案都更新並 commit；專案自己的問題不擋更新
- **驗收條件**：S6、S8；R-13 能直接執行
- **不做什麼**：不替專案修它自己的程式

### 架構

- **要求**：`AGENTS.md` 範本只有一份，放框架函式庫（更新器不可依賴 `src/`）；退役處理沿用 skill 退役的同一套規則
- **驗收條件**：S5；`src/` 只 re-export，不再有第二份範本
- **不做什麼**：不改分層、不改 lock 格式

### 後端

- **要求**：`retire_files`、`migrate_agents_md` 在 `update_framework.py`；`split_failures` 在 `services/update_all.py`；只用標準函式庫
- **驗收條件**：S1–S4、S6、S7 的單元測試
- **不做什麼**：不引入新依賴

### 前端

- **要求**：網頁與 MCP 的「更新所有專案」呼叫同一支 `update_all.py`，自動拿到新行為
- **驗收條件**：網頁的更新結果表顯示新的狀態文字（R6）
- **不做什麼**：不改網頁版面

### UX

- **要求**：狀態一句話說清楚：已 commit、有幾項專案問題、列在哪個 ROADMAP 編號
- **驗收條件**：R6 三種狀態文字
- **不做什麼**：不多問確認（`--apply` 已確認過一次）

### QA

- **要求**：用真實 v3.6 專案的 git 複本驗證，不只靠假資料
- **驗收條件**：S8：chhskel_teacher 複本更新後只剩 `graph`、`imports` 失敗；完整離線測試通過
- **不做什麼**：不在真的專案上試（R-13 才做）

### 資安

- **要求**：封存不丟資料；刪除只限和安裝時雜湊相同的框架檔
- **驗收條件**：S2：改過的檔案內容完整搬到 `.agents/retired/`
- **不做什麼**：不刪 lock 沒記錄的檔案

### DevOps

- **要求**：框架檔位置與更新流程改變：升 `FRAMEWORK_VERSION` 與 `pyproject.toml` 版本，發版
- **驗收條件**：`release preflight` 通過、CI 綠燈
- **不做什麼**：不推送專案

### 資料

- **要求**：專案的 `.agents/retired/` 與 git 歷史保留所有被移走的內容
- **驗收條件**：S2、S3 的封存檔存在且內容相同
- **不做什麼**：不碰 `DATA_DIR`

### 文件

- **要求**：ADR-013 記錄原則改變；更新器與 `update_all` 的說明改掉「不刪檔」；README 的更新說明同步
- **驗收條件**：`docs lint`、`docs links` 通過
- **不做什麼**：不重寫無關文件

### 維運

- **要求**：更新後的待修清單進專案 ROADMAP，`status --brief` 開工就看得到
- **驗收條件**：S6 的 ROADMAP 項目存在
- **不做什麼**：不自動建立任務卡

## 角色衝突（由使用者決定）

| 衝突 | 角色 A 的主張 | 角色 B 的主張 | 使用者的決定 |
|---|---|---|---|
| 更新後 `check` 沒過要不要 commit | QA／維運：沒過就不 commit，讓人先看 | PM：專案自己的問題不該擋框架更新 | 依 ROADMAP R-12（使用者 2026-12-22）：只有專案程式的檢查失敗時 commit，並列進 ROADMAP；框架檢查失敗仍不 commit |
| 舊 `AGENTS.md` 的專案內容 | 文件：自動搬到 `PROJECT_RULES.md` | 架構：哪些是專案規則要人判斷 | 封存並列出章節，不自動搬（SPEC-013 不做） |

## 實作步驟

> 每完成一步執行 `agentctl plan done PLAN-NNN <步驟>`；全部完成用 `--all`（狀態一起改成「完成」）。

1. [x] 寫失敗測試（S1–S7）
2. [x] `.agents/lib/agents_md.py` 與 `packs/project_docs.py` 改用它（S5）
3. [x] `retire_files`、`migrate_agents_md`（S1–S4）
4. [x] `update_all` 分類 check 失敗並寫 ROADMAP（S6、S7）
5. [x] chhskel_teacher 複本實測（S8）、完整測試、升版發版
