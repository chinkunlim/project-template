# SPEC-010：更多規則交給工具、規則在對的時機出現、少手動步驟、MCP 上下文變小、網路錯誤不誤判

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-22
- **相關任務 / ADR**：TASK-019 / [ADR-011](../adr/011-framework-as-uv-tool.md)；問題 [ISSUE-022](../known-issues/022-vuln-scan-network-error-reported-as-vulnerability.md)、[ISSUE-024](../known-issues/024-closeout-test-downloads-python.md)、[ISSUE-025](../known-issues/025-ci-status-unreadable-reported-as-failure.md)
- **工作規模**：module（理由：改 `check`、`commit`、新專案的 ruff 設定、新增 CLI 參數與子指令、MCP 工具描述；不改分層、安裝與發版步驟；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

2026-12-22 的分析（使用者確認的五個關鍵：規則不靠記憶、內容少而準、不浪費不重複、能寫成工具的都寫、專業）：

- 236 條規則有 184 條（78%）只靠 Agent 記憶；新專案的 ruff 只開 `E,F,W,I,B`。
- `[context.paths]` 存在但新專案沒有預設，而且只叫 Agent「去讀某份文件」。
- `check` 因產生的檔案過時而失敗、要手動跑兩個修正指令（這次對話 5 次以上）；結束一份規格要 4 個指令；ISSUE 要手寫整份。
- 母版 MCP 22 個工具約 14,800 字，沒有算進上下文預算。
- 網路錯誤被誤判成失敗（ISSUE-022、ISSUE-025）；發版十幾分鐘沒有輸出；測試的子程序可以上網（ISSUE-024）。

成功的樣子：能檢查的由工具擋下或自動修好；需要判斷的規則在動到相關檔案的當下出現；常見流程一個指令完成；常駐內容有量測與上限；網路問題一律說「未檢查」，不說「失敗」。

## 2. 使用情境

- Agent 在新專案的 `services` 寫了 `except Exception: pass`：`check` 直接指出（ruff），不需要記得 RULE-CODE-032。
- Agent 改了 `src/<pkg>/entrypoints/http/` 的檔案：`commit` 與 `check --changed` 列出那個資料夾適用的人工規則編號與一行內容；Claude Code 開啟那個資料夾時，巢狀的 `CLAUDE.md` 已經寫著這幾行。
- README 數字過時：`check` 自動更新並說一行，不算失敗。
- 規格做完：`agentctl spec done SPEC-010`。
- 找到根因：`agentctl issue new <slug> --title … --symptom … --cause … --fix … --test tests/test_x.py::name`。

## 3. 需求

### 規則交給工具（A1）

- **R1**：新專案的 ruff 加開：`BLE001`、`S110`、`S112`、`E722`（空 except、吞掉例外）、`DTZ`（沒有時區的時間）、`T20`（非 entrypoints 不能 print）、`SLF001`（跨模組用私有成員）、資安子集 `S105`、`S106`、`S107`、`S301`、`S506`、`S602`、`S608`；`entrypoints/` 允許 `T20`、`tests/` 允許 `S`、`SLF001`、`T20`、`DTZ`（測試會故意用沒有時區的時間）。產生的專案（api、db、web 組合）在這組規則下沒有任何發現。
- **R2**：對應的規範條目從 `[人工]` 改成 `[檢查：ruff:<規則>]`，並在 `rule_registry` 登記；`check` 的 ruff 失敗訊息帶出規則編號。
- **R3**：新專案 `adapters/db/backup.py` 的資料表名稱依 SQLite 識別字規則跳脫（S608 的真問題：備份裡的表名含 `"` 時可跳出引號）；識別字無法用參數綁定，該行以 `noqa: S608` 寫明原因。
- **R4**：既有專案 `agentctl update` 時，`pyproject.toml` 的 ruff 規則比新專案少就提示一行（不自動改使用者的 `pyproject.toml`）。

### 規則在對的時機出現（A2、A3）

- **R5**：新專案依附加功能預設 `[context.paths]`：`src/<pkg>/entrypoints/http/**`、`entrypoints/mcp*`、`adapters/db/**`、`web/**` 各自對應規範檔。
- **R6**：`sync` 產生的巢狀 `CLAUDE.md` 直接列出對應規範裡的 `[人工]` 規則（每條一行），不再只寫「去讀某份文件」；`GEMINI.md` 維持路徑對照。
- **R7**：`commit` 與 `check --changed` 依改到的檔案，列出對應的人工規則（標題一行、每條規則一行，最多 8 條），和 ADR 提示同一個做法。
- **R8**：`task create` 與 `spec new` 成功後各多印一行提醒判斷型規則（需求模糊先問、只寫最少的程式、先定義怎樣算完成）。

### 少手動步驟（C1–C3）

- **R9**：`check` 先自動更新產生的檔案（和 `commit` 相同的一組：目錄樹、README 數字、功能盤點、文件反向連結），有更新時印一行；`check --no-fix` 只檢查不修；`--json` 時不修。
- **R10**：`agentctl spec done SPEC-NNN`：場景沒有全部有測試就停下並列出缺的場景；全部有測試時把規格改成 Implemented、把連到這份規格的計畫全部勾選並改成完成、把規格標頭裡進行中的任務標為完成。一行一個結果。
- **R11**：`issue new` 支援 `--symptom`、`--cause`、`--fix`、`--test`（`檔案::測試名稱`），直接填入對應段落；沒給的段落維持 TODO。
- **R12**：`issue status ISSUE-NNN resolved` 要求「防回歸」段落提到的測試真的存在（檔案存在且含該測試名稱），否則拒絕並說明。

### MCP 上下文（B1）

- **R13**：`context report` 加上 MCP 工具描述的字數（母版：母版 MCP；專案：專案自己的 MCP），有上限（`[context] mcp_chars`，預設 8000），超過算不在預算內。
- **R14**：母版 MCP 工具的描述精簡到總字數（描述＋參數）不超過 8000，工具功能與名稱不變。

### 網路錯誤與進度（C4、C5、E1）

- **R15**：`.agents/lib/netcheck.py` 提供網路錯誤判斷（逾時、連線、DNS、TLS）；漏洞掃描與 CI 狀態都用它，網路錯誤一律回報「未檢查／讀不到」，不回報失敗。
- **R16**：`finish`（含 `release prepare`）每個階段開始時印一行，跑完整測試時每 60 秒印一行「測試仍在執行（已 N 分鐘）」，輸出立即送出（不緩衝）。
- **R17**：母版的測試讓子程序也離線：`tests/__init__.py` 設定 `UV_OFFLINE=1`，子程序想下載時立刻失敗，不會卡住幾分鐘。

### 不做 (Out of scope)

- 不改分層、安裝與發版步驟；不把 external 模式改成預設（等使用者指定試用專案）。
- 不新增 MCP 工具。
- 不做平行測試與 AST 自訂檢查（P3）。

## 4. 介面 / API

- `agentctl check [--no-fix] [--changed] [--json]`
- `agentctl spec done SPEC-NNN`
- `agentctl issue new <slug> --title T [--symptom S] [--cause C] [--fix F] [--test path::name]`
- `.agents/project.toml`：`[context] mcp_chars = 8000`
- `netcheck.is_network_error(text) -> bool`

## 5. 驗收標準 (BDD Given / When / Then)

- **S1（ruff 規則）**：Given 新專案 When 在 `services` 寫 `try: ... except Exception: pass` 並執行 `check` Then 失敗並指出 `BLE001`／`S110` 與規則編號；移除後通過。
- **S2（產生的專案沒有發現）**：Given api＋db＋web 新專案 When 用新專案的 ruff 設定檢查 `src`、`tests` Then 沒有任何發現（含 S608）。
- **S3（規則標記）**：Given 規範與 `rule_registry` When 讀取 Then R1 對應的規則標成 `[檢查：ruff:…]` 且登記；`[人工]` 比例下降。
- **S4（update 提示）**：Given ruff 規則較少的既有專案 When `update --dry-run` 之後的實際更新 Then 印出一行提示，`pyproject.toml` 不變。
- **S5（預設路徑規則）**：Given api＋db 新專案 When 查看 `project.toml` 與 `src/<pkg>/entrypoints/http/CLAUDE.md` Then 有 `[context.paths]`，巢狀 `CLAUDE.md` 列出對應的人工規則行。
- **S6（commit 列出相關規則）**：Given 新專案 When 改 `entrypoints/http/` 的檔案並 `commit` Then 輸出「相關規則」標題與規則行，最多 8 條。
- **S7（判斷型提醒）**：Given 新專案 When `task create` Then 多一行提醒。
- **S8（check 自動修正）**：Given README 數字過時 When `check` Then 自動更新並通過、印一行；`check --no-fix` 則失敗。
- **S9（spec done 缺測試）**：Given 一份 Implemented 前、有場景沒測試的規格 When `spec done` Then 結束碼 1、列出缺的場景、狀態不變。
- **S10（spec done 完成）**：Given 場景都有測試、有連到它的計畫與任務 When `spec done` Then 規格 Implemented、計畫完成、任務完成。
- **S11（issue new 填內容）**：Given When `issue new … --symptom A --cause B --fix C --test tests/test_x.py::test_y` Then 檔案對應段落是 A、B、C 與測試，索引有這一列。
- **S12（resolved 要測試存在）**：Given 防回歸寫了不存在的測試 When `issue status resolved` Then 拒絕；測試存在時成功。
- **S13（MCP 計入預算）**：Given 母版 When `context report` Then 有 MCP 一行與上限；總字數 ≤ 8000。
- **S14（網路錯誤判斷）**：Given 各種網路錯誤字串與一般錯誤 When `is_network_error` Then 正確分類；漏洞掃描與 CI 狀態都用它。
- **S15（進度輸出）**：Given 執行時間超過 60 秒的測試指令 When `finish` 跑測試 Then 有「測試仍在執行」的行，且每個階段有開始的行。
- **S16（子程序離線）**：Given 母版測試套件 When 匯入 `tests` Then `UV_OFFLINE` 是 `1`。

## 6. 未決問題

- 無。

## 相關文件

- [ISSUE-026](../known-issues/026-new-issue-read-as-resolved.md)
- [ISSUE-028](../known-issues/028-tests-need-uv-cache.md)
- [SPEC-011](011-collaboration-and-records.md)
