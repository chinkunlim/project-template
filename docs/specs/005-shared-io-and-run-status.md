# SPEC-005：共用寫檔工具與執行狀態工具

- **狀態**：Implemented
- **日期**：2026-12-15
- **相關任務 / ADR**：TASK-010 / 由 [SPEC-004](004-release-safety-and-agent-efficiency.md) 階段 5 移出；ROADMAP R-04（回饋 C11）、R-05（回饋 C17）
- **工作規模**：module（理由：新增共用函式庫與一個指令，不改分層與發版流程；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

規範已經要求原子寫入加鎖（RULE-CODE-035、RULE-SEC-027）與長工作要有心跳、看門狗、可查的 log（RULE-CODE-070～073），但母版只給規則、沒給工具，每個專案都要自己寫，容易寫錯：

- 暫存檔名沒有 PID，兩個程序互相蓋掉；
- 沒有鎖或鎖沒有逾時，程序當掉後鎖永遠不放；
- 長工作卡住時沒有人知道，只能看 log 猜。

成功的樣子：新專案一開始就有經過測試的寫檔與執行狀態工具，規則改成「用這個工具」，`code-review-guard` 能檢查有沒有直接覆寫正本。

## 2. 使用情境

- 專案的服務要更新一份 JSON 設定：呼叫 `atomic_write`，兩個程序同時寫也不會壞。
- 批次工作跑 30 分鐘：每一步寫心跳與進度；使用者執行 `agentctl runs` 看到進度，卡住時看到「可能卡住」與最後幾行 log。
- 程式當掉留下鎖：下一次執行發現鎖已逾時且持有的程序不存在，自動接手並記錄。

## 3. 需求

### 階段 1：共用寫檔工具（ROADMAP R-04）

- **R1**：提供 `atomic_write(path, data)`：寫到同資料夾的暫存檔（檔名含 PID 與隨機字串）、`fsync`、`os.replace` 換名；失敗時刪除暫存檔、正本不變。
- **R1.1**：提供 `file_lock(path, timeout)`：跨程序鎖（macOS／Linux 用 `fcntl`），取不到鎖時在逾時後丟出明確錯誤；鎖檔記錄 PID 與時間，持有程序已不存在時可安全接手。
- **R1.2**：提供 `RunLock(name)`：同一個工作同時只能跑一份，第二份啟動時告訴使用者誰在跑、跑多久。
- **R1.3**：提供兩程序同時寫入的測試範本，新專案的測試直接可用。
- **R1.4**：母版自己的程式（例：`services/feedback.py` 的 `_atomic_write`）改用共用工具，不再各寫一份。
- **R1.5**：`code-review-guard` 新增檢查：`services` 層直接用 `open(..., "w")` 或 `write_text` 寫檔時提醒改用 `atomic_write`；等級為警告、不擋 commit（PLAN-002 衝突 2）。

### 階段 2：執行狀態工具（ROADMAP R-05）

- **R2**：提供 `run_status` 模組：每次執行有 `run_id`，記錄 `phase`、`progress`（n／total）、`message`、心跳時間，存在 `DATA_DIR/runs/`（SQLite 或 JSON，見未決問題）。
- **R2.1**：看門狗判定：超過 `max(3 × 更新間隔, 2 × expected_seconds)` 沒有心跳標為「可能卡住」（RULE-CODE-072）。
- **R2.2**：新增 `agentctl runs [<run_id>] [--tail N] [--json]`：列出最近的執行與狀態；指定 `run_id` 時顯示進度與 log 最後 N 行（log 依 `run_id` 篩選）。資料表帶 `schema_version`，版本不認得時提示改用專案自己的指令、不報錯（PLAN-002 衝突 3）。
- **R2.3**：有網頁的專案提供 SSE 端點推送進度（只綁 127.0.0.1）；沒有網頁時不產生。（本次不做，PLAN-002 PM「不做什麼」；登記為 ROADMAP 後續項目。）

### 不做 (Out of scope)

- 不支援 Windows 的檔案鎖（母版只支援 macOS 與 Linux）。
- 不做分散式鎖或跨機器的工作佇列。
- 不引入 Celery、Redis 等外部服務。
- 不改既有專案已經自己寫好的工具；`agentctl update` 只提示可以改用。

## 4. 介面 / API

```python
from <pkg>.adapters.storage.fileio import atomic_write, file_lock, RunLock
from <pkg>.adapters.storage.run_status import RunPlan, start_run

atomic_write(path, text)
with file_lock(path, timeout=10):
    ...
with RunLock("nightly-import"):
    run = start_run(data_dir / "runs" / "runs.db", RunPlan("nightly-import", total=120, expected_seconds=1800))
    run.step("download", n=1, message="下載第 1 份")
```

| 指令 | 需求 | 作用 |
|---|---|---|
| `python3 scripts/agentctl.py runs` | R2.2 | 列出最近的執行與狀態 |
| `python3 scripts/agentctl.py runs <run_id> --tail 50` | R2.2 | 一次執行的進度與最後 50 行 log |

## 5. 驗收標準 (BDD Given / When / Then)

- **S1（兩程序同時寫）**：
  - **Given** 兩個程序同時對同一個檔案各寫 200 次不同內容
  - **When** 都使用 `atomic_write` 與 `file_lock`
  - **Then** 檔案每次讀到的都是其中一次完整的內容，沒有混雜或截斷，也沒有殘留暫存檔
- **S2（寫到一半失敗）**：
  - **Given** 寫入過程中丟出例外
  - **When** 使用 `atomic_write`
  - **Then** 正本內容不變，暫存檔被刪除
- **S3（鎖逾時）**：
  - **Given** 另一個程序持有鎖
  - **When** 以 `timeout=1` 取鎖
  - **Then** 約 1 秒後丟出錯誤，訊息包含持有者的 PID 與持有時間
- **S4（接手遺留的鎖）**：
  - **Given** 鎖檔記錄的 PID 已不存在
  - **When** 取鎖
  - **Then** 成功取得，並記錄一筆 warning
- **S5（同一個工作只能跑一份）**：
  - **Given** `RunLock("x")` 已被持有
  - **When** 再啟動一份
  - **Then** 立即失敗，告知誰在跑、跑了多久
- **S6（卡住偵測）**：
  - **Given** 一次執行超過門檻時間沒有心跳
  - **When** 執行 `agentctl runs`
  - **Then** 該執行標示「可能卡住」，並顯示最後幾行 log
- **S7（查看單次執行）**：
  - **Given** 一次執行有 3 個步驟的進度與 log
  - **When** 執行 `agentctl runs <run_id> --tail 5 --json`
  - **Then** 輸出可解析的 JSON，含 phase、progress、心跳時間與最後 5 行 log
- **S8（直接覆寫提醒）**：
  - **Given** `services` 層有 `path.write_text(...)` 寫檔
  - **When** 執行 `code-review-guard`
  - **Then** 提醒改用 `atomic_write`，並附規則編號

## 6. 已決定的問題（2026-12-15，使用者同意建議）

1. **工具放在專案的 `src/<pkg>/adapters/storage/`**（`fileio.py`、`run_status.py`；原定 `utils/`，2026-12-15 依 [PLAN-002](../plans/002-spec-005-shared-io-and-run-status.md) 衝突 1 改：新專案的分層沒有 `utils`，寫檔與 SQLite 屬於對外部資源的存取），由 scaffold 產生、專案擁有，符合分層；檔案開頭標示來源版本（例：`# generated-by: project-template 3.8.0`），`agentctl update` 比對後提示有新版，不自動覆蓋。母版自己的程式放在 `src/project_template/adapters/storage/`。
2. **執行狀態存 SQLite**：`DATA_DIR/runs/runs.db`（WAL 模式），log 仍在 `DATA_DIR/logs/`，以 `run_id` 串起。

## 7. 未決問題

- 母版本身的總控台網頁要不要也接 SSE 進度（R2.3）？實作階段 2 時再決定。

> 相關：[ISSUE-012](../known-issues/012-spec-trace-fixture-and-moved-scenarios.md)（建立本規格時發現測試樣本撞號）。
> 實作時發現並根治：[ISSUE-015](../known-issues/015-graphify-hook-test-race.md)、[ISSUE-016](../known-issues/016-feedback-write-made-files-private.md)、[ISSUE-017](../known-issues/017-roadmap-rows-in-wrong-table.md)。
> 發版後：[ISSUE-018](../known-issues/018-commit-and-push-secret-scans-differ.md) 由 v3.9.0 推送與 CI 發現，以 v3.9.1 修正。

## 相關文件

- [SPEC-007](007-rules-by-tools-and-noun-verb-cli.md)
- [SPEC-014](014-run-progress-sse.md)
