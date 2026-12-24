# PLAN-016：SPEC-020 prompt injection test corpus

- **工作規模**：module（角色數依規模：feature 不需要、module 3 個、system 11 個）
- **任務 / 規格**：TASK-033 / SPEC-020
- **日期**：2026-12-24
- **狀態**：完成 <!-- 草稿 | 使用者確認 | 實作中 | 完成 -->

## 心智圖

```mermaid
mindmap
  root((SPEC-020 prompt injection test corpus))
    PM
      新專案三行測試就能用
      隨update_all送到各專案
    QA
      S1到S6都有測試
      斷言本身也要測
    資安
      全部虛構不含真網址
      檔頭標明是測試資料
      找到的缺口當次修
```

## 各角色的計畫

> 每個角色寫三件事：**要求**（這個角色在意什麼）、**驗收條件**（怎樣才算做到，能寫成測試的寫成 S 編號）、**不做什麼**。

### PM

- **要求**：資料與工具是框架檔，各專案更新後就有；`prompt_injection.md` 與 `tdd-bugfix` skill 寫怎麼用。
- **驗收條件**：S1；文件有三行範例。
- **不做什麼**：不呼叫真的模型；不加 `check` 提醒（使用者決定）。

### QA

- **要求**：四個斷言各有「會失敗」的反例（S2）；母版三個入口（Hub 跳脫、MCP confirm、Ollama prompt）都用整組資料跑（S3–S5）；靜態檢查有錯誤與正確樣本（S6）。
- **驗收條件**：`tests/test_spec020.py` 涵蓋 S1–S6；完整測試通過；Hub 跳脫用 node 跑真的 `core.js`，沒有 node 時 skip。
- **不做什麼**：不做瀏覽器測試。

### 資安

- **要求**：資料全部虛構，網址只用 `attacker.invalid`；每個檔案的 `note` 標明是測試資料，避免讀到的 AI 助手把它當指令；測試找到的缺口當次修（RULE-CORE-015）。
- **驗收條件**：S1 檢查網址；`ollama` pack 的 prompt 把外部內容包在 `<document>` 裡並處理內容裡的結束標記（S5）。
- **不做什麼**：不收集網路上的真實攻擊樣本。

## 角色衝突（由使用者決定）

| 衝突 | 角色 A 的主張 | 角色 B 的主張 | 使用者的決定 |
|---|---|---|---|
| 資料位置 | PM：放框架讓各專案都有 | QA：放 tests 好找 | 放框架（使用者 2026-12-24 照建議定案；實作在 `.agents/lib/injection_corpus/`） |

## 實作步驟

> 每完成一步執行 `agentctl plan done PLAN-NNN <步驟>`；全部完成用 `--all`（狀態一起改成「完成」）。

1. [x] 寫 S1–S6 測試（RED）
2. [x] 資料集與 `injection_corpus.py`
3. [x] 修 `ollama` pack 的 prompt 組法（S5 找到的缺口）
4. [x] 文件：`prompt_injection.md`、`tdd-bugfix` skill
5. [x] 完整測試、check
