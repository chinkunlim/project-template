# SPEC-022：結構補強：產出全面檢查、動作政策層、I/O 移到 adapters、車隊健康看板

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-24
- **相關任務 / ADR**：TASK-034 / ADR-016、ADR-017、ADR-020、ISSUE-054、ISSUE-055
- **工作規模**：system（理由：改分層、改所有寫入工具的確認方式、改總控台；每個新專案都受影響；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

第三次深度檢查的 P2 四項結構問題：

1. **範本產出看不見**：`packs/` 12,160 行程式碼寫在字串裡，ruff、mypy、注入檢查看不到；ISSUE-054 就藏在這裡。使用者 2026-12-24 決定：不搬檔案，改成**所有 stack × 附加模組組合都產生一次，檢查產出**。
2. **政策散落**：「要不要使用者確認」「資料夾能不能信任」在 MCP 與 HTTP 各寫一份（20 處），修 ISSUE-055 要改 2 層 3 個路由。
3. **services 自己做 I/O**：8 個 service 模組直接呼叫 `subprocess`，違反 RULE-ARCH-001；`project_config.py` 963 行、42 個模組依賴。
4. **車隊沒有健康視圖**：專案落後幾版、CI 紅燈、卡住（有未提交檔）、生命週期，都要人工查。

## 2. 使用情境

- 母版維護者改附加模組的範本時，測試一次涵蓋所有組合的產出。
- AI 工具（MCP）或網頁（HTTP）呼叫寫入動作時，同一套政策決定要不要確認、資料夾能不能用。
- 使用者打開總控台，一眼看到哪些專案需要處理。

## 3. 需求

- **R1**（產出檢查）：測試對每個非實驗性 stack 與每個 Python 附加模組的組合產生專案，對產出的程式跑 ruff（專案自己的設定）與三項注入檢查；實驗性模組（ADR-021）只檢查能產生。
- **R2**（動作政策）：`services/policy.py` 是唯一的政策來源：`ACTIONS` 登記每個寫入動作（名稱、是否需要確認）；`check(action, confirmed, folders)` 回傳允許或拒絕的原因（需要確認、資料夾不在追蹤清單）。MCP 工具與 HTTP 路由都呼叫它，不再各自判斷。
- **R3**（I/O 分層）：services 不直接 `import subprocess`；執行外部指令一律透過 `adapters/process.py`（`run()`／`popen()`）。測試掃描 `services/` 確認沒有直接的 `subprocess` 呼叫。
- **R4**（拆 project_config）：`project_config.py` 拆成 `toml_mini.py`（設定檔解析）、`versioning.py`（版本與 CHANGELOG）、`agent_identity.py`（Agent 身分），`project_config.py` 保留原本的名稱（re-export），42 個呼叫端不用改；`FRAMEWORK_VERSION` 留在原檔（啟動器以文字讀取）。
- **R5**（車隊健康）：`/api/overview` 每個專案多提供 `version_lag`（落後母版幾個 minor／patch 版）、`ci`（最近一次 CI 結果，`gh` 不可用時為 `unknown`）、`stuck`（有未提交檔：`autosave`／`changes`／空）、`lifecycle`；總控台的專案表顯示這四欄，紅燈與卡住的列排前面。CI 查詢有逾時（10 秒）並快取 10 分鐘，不讓頁面變慢。

### 不做 (Out of scope)

- 不把字串範本搬成檔案（使用者決定）。
- 不改既有 MCP 工具與 HTTP 路由的名稱與參數。
- 車隊看板不自動修任何東西，只顯示。

## 4. 介面 / API

```python
policy.check("push_project", confirmed=False, folders=[Path("/x")])
# -> Decision(allowed=False, reason="needs_confirm" | "untrusted_folder", detail="…")
```

`GET /api/overview` 每列新增：`{"version_lag": 2, "ci": "failure", "stuck": "autosave", "lifecycle": "active"}`。

## 5. 驗收標準 (BDD Given / When / Then)

- **S1（產出檢查）**：
  - **Given** 每個非實驗性 stack 與 Python 附加模組組合
  - **When** 產生專案
  - **Then** 產出通過該專案的 ruff 與三項注入檢查
- **S2（政策：確認）**：
  - **Given** 一個需要確認的動作
  - **When** 未確認就呼叫 `policy.check`
  - **Then** 回傳 `needs_confirm`；確認後允許
- **S3（政策：資料夾）**：
  - **Given** 不在追蹤清單的資料夾
  - **When** 未確認就呼叫
  - **Then** 回傳 `untrusted_folder`；MCP 與 HTTP 都用同一個判斷（`push_project`、`run_project_command` 等）
- **S4（I/O 分層）**：
  - **Given** `src/project_template/services/`
  - **When** 掃描
  - **Then** 沒有 `import subprocess` 或 `subprocess.` 呼叫
- **S5（project_config 拆分）**：
  - **Given** 拆分後
  - **When** 從 `project_config` 匯入原本的名稱
  - **Then** 都還在；`project_config.py` 小於 500 行
- **S6（車隊健康）**：
  - **Given** 落後兩版、有未提交自動存檔的專案
  - **When** 讀 `/api/overview`
  - **Then** `version_lag` 是 2、`stuck` 是 `autosave`；`gh` 不可用時 `ci` 是 `unknown`

## 6. 決定

- 範本處理方式：使用者 2026-12-24 選「全部組合產生後再檢查」。
- 實作方式：使用者 2026-12-24 選「寫規格後直接實作」（system 規模，角色衝突再問）。
