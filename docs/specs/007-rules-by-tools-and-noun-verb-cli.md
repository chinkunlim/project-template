# SPEC-007：規則由工具執行、名詞＋動詞的 CLI、少重跑與短輸出

- **狀態**：Implemented
- **日期**：2026-12-22
- **相關任務 / ADR**：TASK-016 / [ADR-010](../adr/010-changelog-fragments.md)（當時 Proposed，2026-12-22 改為 Accepted）、[ADR-011](../adr/011-framework-as-uv-tool.md)（當時 Proposed，2026-12-22 改為 Accepted，發佈方式已修訂為每版共用快取）；計畫 [PLAN-004](../plans/004-spec-007-rules-by-tools-and-noun-verb-cl.md)
- **工作規模**：module（理由：新增 CLI 子指令、改 `check`／`commit` 的行為與新專案的 MCP 工具；不改分層、安裝與發版流程；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

Agent 的上下文有限：對話越長，開頭的規則越容易被稀釋；對話被壓縮後，只有寫在檔案裡的狀態會留下。2026-12-22 的盤點發現：

- 16 條核心規則有 6 條只靠 Agent 記憶（`[人工]`）；發 v3.9.0 前跳過完整測試，就是規則有寫、工具沒擋。
- 母版已有 `tracker_cli.py`（建立 ADR／ISSUE），但沒掛在 `agentctl` 底下，Agent 沒有用它，改成手寫檔案與索引。
- 很多狀態只能讀不能寫（任務卡驗收紀錄、ROADMAP、規格與 ISSUE 的狀態、計畫步驟），Agent 只能自己寫小腳本改。
- 產生的檔案（README 數字、功能盤點、文件反向連結）過時會讓 `check`／`finish` 失敗，Agent 要記得怎麼修、再重跑。
- 同一份程式碼的完整測試（約 5 分鐘）在發版時重跑；`commit` 每次印約 10 行橫幅。

成功的樣子：Agent 不需要記得規則與指令細節——能檢查的由工具擋下或自動修好，該注意的事在動手當下由工具提醒，狀態一律用指令寫進檔案，常用流程一個指令完成且輸出很短。

## 2. 使用情境

- Agent 改了 `src/project_template/services/update_all.py`，`commit` 輸出一行「相關決策：（那份 Accepted ADR 的編號與標題）」，不必記得去翻 `docs/adr/`。
- Agent 找到 bug 的根因：`agentctl issue new <slug> --title ...`，檔案與索引一次建好；修好後 `agentctl issue status ISSUE-NNN resolved`。
- 發版前：`agentctl release preflight` 幾秒內列出所有快速檢查的問題；全部通過後 `agentctl release ship --yes`（使用者同意後）完成發版、推送、等 CI、建立 Release。
- 驗收結果：`agentctl task note TASK-016 "S7 瀏覽器驗收：違規 0"`，對話被壓縮也不會遺失。

## 3. 需求

### 階段 1：規則由工具執行

- **R1.1**（RULE-CORE-003）：`commit` 與 `check --changed` 依 `docs/adr/DECISIONS.md` 的「相關程式」欄，列出和這次修改的檔案相關的 Accepted ADR（每個一行：編號、標題）。只提醒，不擋。
- **R1.2**（RULE-CORE-015）：`[quality] warnings_fail = true` 時，`code-review-guard` 的 IMPORTANT 警告也讓 `check` 不通過；母版與新專案預設 `true`，既有專案沒有這個設定時維持原行為，`agentctl update` 提示如何開啟。pre-commit 仍只擋 CRITICAL（開發途中不被警告打斷）。
- **R1.3**（RULE-CORE-004）：`fix` 類 commit 的訊息沒有 `ISSUE-NNN` 時，`commit` 輸出一行提醒「找到根因請 `agentctl issue new`」。只提醒，不擋。（後續：2026-12-22 由 SPEC-012 改成擋下，可寫 `--no-issue "原因"` 放行。）
- **R1.4**：`agentctl release preflight`（等同 `finish --preflight`）只跑快速檢查（`check`、任務、文件、完成定義、版本、CHANGELOG），不跑測試、不升版；列出全部問題後結束。
- **R1.5**：`commit` 提交前自動更新產生的檔案並一起提交：README 數字、功能盤點（有 `FEATURES.md` 時）、文件反向連結（RULE-DOCS-010）。只更新已存在的檔案，輸出一行說明更新了哪些。

### 階段 2：名詞＋動詞的 CLI

> 共同規格：寫入本機文件狀態的指令直接寫入（檔案在 git 裡，可還原）；對外動作（推送、發布）預設只預覽，加 `--yes` 才執行。都支援 `--json`（有輸出資料時）。成功只印一行。舊的指令與參數全部保留。

- **R2.1**：`agentctl task note TASK-NNN "<文字>"`：把一行紀錄（含日期）加到任務卡的 `done_items`。
- **R2.2**：`agentctl adr new|status|list` 與 `agentctl issue new|status|list`：`new` 轉呼叫 `tracker_cli.py`；`status <ID> <狀態>` 同時改檔案的狀態行與索引表的狀態欄。
- **R2.3**：`agentctl spec new|status|trace`：`new "<標題>"` 依 `_TEMPLATE.md` 建立下一個編號的規格並加入 `SPECS.md`；`status SPEC-NNN <Draft|Approved|Implemented|Deprecated>` 同時改規格與索引；`trace` 轉呼叫 `spec_trace.py`。
- **R2.4**：`agentctl roadmap add|set`：`add` 用現有的 `roadmap.append`；`set R-NN <狀態> [--note ...]` 改狀態欄（與備註）。
- **R2.5**：`agentctl plan done PLAN-NNN <步驟編號...>` 勾選步驟；`plan done PLAN-NNN --all` 全部勾選並把狀態改成「完成」。原本的 `plan "<標題>" --scope ...` 不變。
- **R2.6**：`agentctl docs fix`：補上缺少的反向連結（在被提到的文件末尾的「相關文件」段落加一行）。
- **R2.7**：`agentctl release preflight|prepare|push|publish|ship`：`prepare` = `finish --tag`；`publish vX.Y.Z` = 原本的 `release vX.Y.Z`；`ship` 依序執行 prepare → push → publish，預設只預覽，`--yes` 才推送與發布，任何一步失敗就停。原本的 `release vX.Y.Z`、`release push` 不變。
- **R2.8**：`agentctl help <說法>` 收錄新指令；`agentctl --help` 列出新的名詞。

### 階段 3：少重跑、短輸出、更多可呼叫的工具

- **R3.1**：測試結果快取：完整測試在乾淨的工作目錄通過時，記錄 `HEAD` 的 tree 雜湊與測試指令到 `.agents/cache/tests-passed.json`（不進 git）；`finish --tag` 遇到相同的 tree 與指令時沿用結果，輸出「沿用 <時間> 的測試結果」。`--no-cache` 強制重跑。
- **R3.2**：Agent 模式：環境變數 `CLAUDECODE=1` 或 `AGENT_MODE=1` 時，`commit` 只印結果行（commit 編號與標題、提醒、錯誤），不印橫幅。
- **R3.3**：`agentctl probe --with <附加功能,...>`（只在母版）：在系統暫存資料夾產生一個暫時的專案並列出它的檔案，供檢查；`--keep` 保留，否則列完就刪除。
- **R3.4**：新專案的 MCP 伺服器增加唯讀工具 `list_runs`、`get_run`（讀 `DATA_DIR/runs/runs.db`，SPEC-005）。
- **R3.5**：總控台的 CSP 驗收 script：`tests/e2e/hub_csp_probe.js`，在 Claude 內建瀏覽器執行後回傳 CSP 違規、主控台錯誤與每個分頁的結果；`agentctl help 總控台 CSP` 告訴 Agent 怎麼用。
- **R3.6**：母版 MCP 的 `run_project_command` 增加唯讀的 `preflight` 與 `spec-trace`。

### 階段 4：架構決策（只寫 ADR 草稿）

- **R4.1**：ADR-010（Proposed）：CHANGELOG 改用每個變更一個片段檔，避免多個 Agent 同時修改衝突。（後續：2026-12-22 Accepted，由 SPEC-008 實作。）
- **R4.2**：ADR-011（Proposed）：框架改成 `uv tool` 安裝的指令，不再複製進每個專案。（後續：使用者 2026-12-22 決定改用每版共用快取而非 `uv tool install`，見 ADR-011 修訂與 SPEC-009。）

### 不做 (Out of scope)

- 部署相關（使用者 2026-12-22 決定略過）：部署模式、個人帳號、多 worker。
- 不改 RULE-CORE-009，不改分層。
- 不實作 ADR-010、ADR-011（等使用者決定）。
- 不刪除或改名任何既有指令。

## 4. 介面 / API

```text
agentctl task note TASK-NNN "<text>"
agentctl adr new <slug> --title ... | adr status ADR-NNN <Accepted|Superseded|Deprecated|Proposed> | adr list
agentctl issue new <slug> --title ... | issue status ISSUE-NNN <open|mitigated|resolved> | issue list
agentctl spec new "<title>" | spec status SPEC-NNN <Draft|Approved|Implemented|Deprecated> | spec trace
agentctl roadmap add <類別> "<內容>" | roadmap set R-NN <狀態> [--note "..."]
agentctl plan done PLAN-NNN <n...> | plan done PLAN-NNN --all
agentctl docs fix
agentctl release preflight | prepare [--bump ...] | push [--yes] | publish vX.Y.Z [--yes] | ship [--bump ...] [--yes]
agentctl finish --preflight | --no-cache
agentctl probe --with api,db,web [--keep]
```

## 5. 驗收標準 (BDD Given / When / Then)

- **S1（相關 ADR 提醒）**：**Given** `DECISIONS.md` 有一列 Accepted ADR 的相關程式是 `services/update_all.py`；**When** 修改的檔案含 `src/project_template/services/update_all.py`；**Then** 提醒列出這個 ADR，修改無關檔案時不列出；Superseded 的 ADR 不列出。
- **S2（警告也不通過）**：**Given** `warnings_fail = true` 且有一個 IMPORTANT 警告；**When** 執行 `review_guard --strict`；**Then** 結束碼非 0；沒有 `--strict` 時為 0。
- **S3（fix 沒連 ISSUE 的提醒）**：**Given** 訊息 `fix(x): y`；**When** 產生提醒；**Then** 有提醒；訊息含 `ISSUE-NNN` 編號或類型不是 fix 時沒有提醒。
- **S4（preflight）**：**Given** 一個 README 尚未改寫的新專案；**When** `release preflight`；**Then** 列出 README 問題、不執行測試、不建立 tag，結束碼 1。
- **S5（commit 自動更新產生的檔案）**：**Given** 文件 A 提到規格 B，而 B 沒有提到 A；**When** 執行反向連結修正；**Then** B 末尾的「相關文件」段落多了指向 A 的連結，再執行一次不會重複加。
- **S6（task note）**：**When** `task note TASK-NNN "S7 ok"`；**Then** 任務卡 `done_items` 最後一項含日期與文字。
- **S7（ADR／ISSUE 狀態）**：**Given** 一份 ISSUE 與索引列；**When** `issue status ISSUE-NNN resolved`；**Then** 檔案狀態行與索引狀態欄都變成「🟢 已根治 (Resolved)」；不存在的編號回非 0。
- **S8（spec new／status）**：**When** `spec new "X"`；**Then** 建立下一個編號的檔案並加入索引；`spec status SPEC-NNN Implemented` 同時改檔案與索引。
- **S9（roadmap set）**：**When** `roadmap set R-01 完成 --note "done"`；**Then** 該列狀態與備註更新，其他列不變。
- **S10（plan done）**：**When** `plan done PLAN-NNN 2`；**Then** 第 2 步打勾；`--all` 全部打勾且狀態為「完成」。
- **S11（release ship 預覽）**：**When** `release ship` 不加 `--yes`；**Then** 只列出會執行的三個步驟，不推送、不發布。
- **S12（help 收錄新指令）**：**When** `agentctl --help` 與 `agentctl help ISSUE`；**Then** 列出 `issue`、`spec`、`adr`、`roadmap` 與對應指令。
- **S13（測試結果快取）**：**Given** 快取記錄了目前 tree 與測試指令；**When** 判斷是否可沿用；**Then** 可沿用；tree 或指令不同、或 `--no-cache` 時不可沿用。
- **S14（Agent 模式輸出）**：**Given** `AGENT_MODE=1`；**When** 產生 commit 的輸出；**Then** 不含橫幅分隔線。
- **S15（probe）**：**When** `agentctl probe --with api`；**Then** 列出產生的專案含 `src/<pkg>/entrypoints/http/app.py`，結束後暫存資料夾已刪除。
- **S16（新專案的 runs MCP 工具）**：**Given** 新產生的 `--with api` 專案；**When** 讀取它的 `mcp_server.py` 與 `test_mcp.py`；**Then** 有 `list_runs`、`get_run` 工具與測試。
- **S17（CSP 驗收 script）**：**Then** `tests/e2e/hub_csp_probe.js` 存在，回傳 `violations`、`errors`、`tabs`，`help 總控台 CSP` 指向它。
- **S18（ADR 草稿）**：**Then** ADR-010、ADR-011 存在且狀態為 Proposed，列在 `DECISIONS.md`。

## 6. 決策（2026-12-22，使用者：一次實作到完成）

- 寫入本機文件狀態的指令直接寫入，不要求 `--yes`：檔案在 git 裡可還原，多一次確認只增加來回；對外動作維持預設預覽＋`--yes`。
- R1.2 只對母版與新專案預設開啟，避免既有專案更新後突然不通過。
- 「check」不做成新專案的 MCP 工具：母版 MCP 已有 `run_project_command`（R3.6 只補唯讀項目）。

## 相關文件

- [ISSUE-020](../known-issues/020-surgical-counts-deleted-functions.md)
- [ISSUE-043](../known-issues/043-closeout-misses-pushed-records.md)
