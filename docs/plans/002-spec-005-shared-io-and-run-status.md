# PLAN-002：SPEC-005 shared IO and run status

- **工作規模**：module（角色數依規模：feature 不需要、module 3 個、system 11 個）
- **任務 / 規格**：TASK-012 / SPEC-005
- **日期**：2026-12-15
- **狀態**：實作中 <!-- 草稿 | 使用者確認 | 實作中 | 完成 -->

## 心智圖

```mermaid
mindmap
  root((SPEC-005))
    PM
      新專案一開始就有
      舊專案只提示不覆蓋
    QA
      兩程序同寫不壞
      卡住偵測可測
    資安
      暫存檔權限
      log 不記秘密
      只綁 127.0.0.1
```

## 各角色的計畫

> 每個角色寫三件事：**要求**、**驗收條件**（能寫成測試的寫成 S 編號）、**不做什麼**。

### PM

- **要求**：新專案產生時就有 `fileio.py`、`run_status.py` 與範例測試；舊專案 `agentctl update` 只提示有新工具，不改專案的程式；`agentctl runs` 一個指令就看得到進度與卡住的工作。
- **驗收條件**：S1–S8；用 `--with api` 產生的專案 `check` 全過。
- **不做什麼**：不替舊專案自動改寫既有的寫檔程式；不做網頁儀表板（SSE 留到 R2.3 再決定）。

### QA

- **要求**：兩程序同寫、寫到一半失敗、鎖逾時、遺留鎖、卡住偵測都有離線測試，而且不依賴時間的巧合（ISSUE-014 的教訓：用可注入的時鐘，不用 sleep 碰運氣）。
- **驗收條件**：S1–S7 的測試在 CI 連跑 3 次都通過；產生的專案自帶 S1 的兩程序測試範本。
- **不做什麼**：不做壓力測試或跨機器測試。

### 資安

- **要求**：暫存檔與正本權限相同（不會讓 600 的檔案變成 644）；鎖檔只記 PID 與時間；`runs.db` 與 log 在 `DATA_DIR`（專案資料夾外）；`message` 欄位不記秘密（RULE-CODE-075）；SSE 若做，只綁 127.0.0.1。
- **驗收條件**：測試確認換名後權限不變；`run_status` 寫入前遮蔽看起來像 token 的字串。
- **不做什麼**：不加密 `runs.db`（只存進度，不存業務資料）。

## 角色衝突（由使用者決定）

| 衝突 | 角色 A 的主張 | 角色 B 的主張 | 建議 | 使用者的決定 |
|---|---|---|---|---|
| 1. 工具放哪一層（和分層規則衝突） | 規格已定：`src/<pkg>/utils/`（PM：名稱直覺） | 新專案的分層是 `entrypoints → services → adapters → config`，沒有 `utils` 層；`check` 會把它當成不在分層裡（架構） | 放在 `src/<pkg>/adapters/storage/`（`fileio.py`、`run_status.py`）：寫檔與 SQLite 本來就是對外部資源的存取，符合現有分層，不用改每個專案的 `[architecture] layers`；SPEC-005 的決定 1 改成這個位置 | 照建議（2026-12-15） |
| 2. 直接覆寫的提醒（R1.5）會不會太吵 | 資安／QA：`services`、`adapters` 直接 `write_text` 一律擋下 | PM：新建檔案、寫 log、寫暫存檔也會被誤報，開發被打斷 | 只在 `services` 層提醒、等級為「警告」不擋 commit；`adapters/storage/` 本身與寫新檔（路徑在同一個函式裡剛建立）不提醒 | 照建議（2026-12-15） |
| 3. `agentctl runs` 讀專案產生的資料庫 | PM：框架指令直接讀 `DATA_DIR/runs/runs.db`，一個指令就看得到 | 架構：資料表由專案自己的程式建立，專案改了欄位，框架指令就讀錯 | 資料表加 `schema_version`；`agentctl runs` 只讀約定的欄位，版本不認得時提示改用專案自己的 `runs` 指令，不報錯 | 照建議（2026-12-15） |

## 實作步驟

> 每一步走 TDD（先寫會失敗的測試），完成一個階段就 commit，並在這裡打勾。

1. [ ] 母版自己的 `src/project_template/adapters/storage/fileio.py`（atomic_write、file_lock、RunLock），`services/feedback.py` 改用它（S1–S5、R1.4）
2. [ ] scaffold 產生同樣的檔案與兩程序測試範本到新專案；`update` 比對來源版本並提示（R1.3）
3. [ ] `code-review-guard` 的直接覆寫提醒（S8、R1.5）
4. [ ] `run_status`（SQLite、心跳、看門狗、可注入時鐘）與 `agentctl runs`（S6、S7、R2–R2.2）
5. [ ] 全部測試、`check`、SPEC-005 改 Implemented、發 v3.9.0
