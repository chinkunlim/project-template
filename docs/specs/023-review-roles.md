# SPEC-023：審查角色：開工用全部角色，之後依情況建議

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-25
- **相關任務 / ADR**：TASK-035 / ADR-024、ADR-006
- **工作規模**：system（理由：每個專案的 check 與計畫流程都受影響；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

把深度檢查用的 25 個專業角度變成專案的一部分：開工時全部角色都要寫計畫，之後的開發依改動建議該看哪些角色。

## 2. 使用情境

- 建立新專案：自動得到一份 25 個角色的啟動計畫草稿，AI 開工時逐角色填寫。
- 既有專案更新框架後：check 提醒還沒有啟動計畫，補寫一份。
- 之後要改 MCP 工具：`agentctl roles suggest --text "新增 MCP 工具"` 列出資訊安全、威脅建模、AI 上下文成本等角色和理由，使用者決定從哪些角色分析。

## 3. 需求

- **R1**（角色目錄）：`.agents/lib/review_roles.py` 定義 25 個角色（`id`、名稱、要看什麼、路徑樣式、關鍵字、相關規範）。`BASELINE` 定義 ADR-006 的底線：`module` 是產品範圍（PM）、測試品質、資訊安全；`system` 再加架構與後端、前端／UX、發版與 DevOps、資料與升級遷移、文件、可觀測性與維運。
- **R2**（建議）：`suggest(paths, text, scope)` 回傳底線角色＋符合路徑或關鍵字的角色，每個附理由（符合的路徑或字），依分數排序；有改到程式檔時一定建議測試品質。
- **R3**（指令）：`agentctl roles` 列出全部角色；`agentctl roles suggest [--paths …] [--changed] [--task TASK-NNN] [--text "…"] [--scope …] [--json]` 印出建議。`--task` 讀任務卡的標題、paths 與工作規模。
- **R4**（啟動計畫）：`agentctl plan "<標題>" --kickoff` 產生含全部 25 個角色的計畫，每個角色有「要看什麼」提示與「現況診斷／要求／驗收條件／不做什麼」四欄，並標記 `<!-- plan-type: kickoff -->`。
- **R5**（一般計畫）：`plan --scope module|system` 的角色是底線＋建議（依 `--task`、標題），`--roles id,id` 再加；`--scope feature` 不產生檔案，但印出建議的角色。
- **R6**（新專案）：`init_project` 建立專案時產生啟動計畫草稿 `docs/plans/001-kickoff.md`。
- **R7**（強制）：`check` 新增 `kickoff` 項：`docs/plans/` 沒有含 `plan-type: kickoff` 的計畫就不通過，訊息說明要執行的指令。`update_all` 把 `kickoff` 視為專案自己的項目，更新照樣提交。

### 不做 (Out of scope)

- 不自動填寫角色內容（由 AI 依「要看什麼」分析後填，交給使用者確認）。
- 不檢查啟動計畫每個角色有沒有填（只檢查存在；`status` 不另外催）。
- 不改 ADR-006 的工作規模分級。

## 4. 介面 / API

```bash
python3 scripts/agentctl.py roles
python3 scripts/agentctl.py roles suggest --changed --text "新增 MCP 工具"
python3 scripts/agentctl.py plan "母版啟動計畫" --kickoff
python3 scripts/agentctl.py plan "登入流程" --scope module --task TASK-004 --roles privacy
```

```python
review_roles.suggest(["src/x/entrypoints/mcp_server.py"], "新增 MCP 工具", "module")
# -> [Suggestion(role=Role(id="security", …), baseline=True, reasons=[…]), …]
```

## 5. 驗收標準 (BDD Given / When / Then)

- **S1（目錄）**：
  - **Given** 角色目錄
  - **When** 讀取
  - **Then** 有 25 個 id 不重複的角色，每個都有名稱、要看什麼與至少一個觸發條件；底線角色都在目錄裡
- **S2（建議）**：
  - **Given** 改到 `entrypoints/mcp_server.py`、描述「新增 MCP 工具」、規模 module
  - **When** 呼叫 `suggest`
  - **Then** 包含底線的產品範圍、測試品質、資訊安全，以及威脅建模與 AI 上下文成本，且每個非底線角色都有理由
- **S3（指令）**：
  - **Given** 一個任務卡
  - **When** `roles suggest --task TASK-NNN --json`
  - **Then** 輸出 JSON 列出角色 id、是否底線與理由
- **S4（啟動計畫）**：
  - **Given** 一個專案
  - **When** `plan "X" --kickoff`
  - **Then** 產生的計畫有 25 個角色段落與 `plan-type: kickoff` 標記
- **S5（一般計畫）**：
  - **Given** 規模 module、`--roles privacy`
  - **When** `plan`
  - **Then** 角色是底線三個加上隱私與依標題建議的角色；`--scope feature` 不產生檔案但印出建議
- **S6（新專案）**：
  - **Given** `init_project`
  - **When** 建立專案
  - **Then** 有 `docs/plans/001-kickoff.md` 且 check 的 `kickoff` 項通過
- **S7（強制）**：
  - **Given** 沒有啟動計畫的專案
  - **When** `agentctl check`
  - **Then** `kickoff` 項不通過並提示 `plan --kickoff`；update_all 把 `kickoff` 列為專案自己的項目

## 6. 決定

- ADR-006 的固定角色：使用者 2026-12-25 選「保留當底線，再加建議」。
- 強制範圍：使用者 2026-12-25 選「新專案＋既有專案都強制」。

## 相關文件

- [ISSUE-072](../known-issues/072-spec-done-marks-mentioning-plans.md)
- [ISSUE-077](../known-issues/077-release-lessons-v326.md)
