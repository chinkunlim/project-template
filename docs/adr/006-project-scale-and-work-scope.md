# ADR-006：專案規模 scale 與工作規模 scope（feature／module／system）

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-14
- **Agent**：`claude-code`
- **任務**：`-`（建立時沒有任務卡；新增此檔的 commit：f0622f4）
- **相關規格**：[SPEC-003](../specs/003-integrate-gemini-feedback.md)（3.0、R0.1～R0.7、S1～S3、S17、S19～S27）

## 1. 背景與問題

SPEC-003 要把 gemini-notebook-study-studio 的 106 條回饋整合進母版。這些回饋大多是「完整系統」才需要的流程與檢查（多角色計畫、完成定義 11 類、OWASP 對照、一鍵安裝與更新、文件聯動）。全部套到每個專案，週末小工具也得走全套流程，母版會重到沒人想用（回饋 A12）；也會讓每次修一個小 bug 都消耗大量 token。

另一方面，母版現行的核心規則 16 只有兩級：修 bug／重構走 TDD，新功能／API 變更／跨模組改動走 SDD → BDD → TDD。它沒有區分「整個專案的底線」和「這次工作的流程」。

要決定的是：用什麼方式讓流程輕重和專案、工作的大小相符，同時不讓保護資料與使用者的檢查被跳過。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A：不分級，所有專案套全套 | 簡單，只有一種規則 | 小專案負擔過重；每次小改動都走重流程，耗 token；使用者會繞過規則 |
| B：只有專案級別（`small`／`medium`／`full`） | 小專案變輕 | `full` 專案裡修一個小 bug 仍走全套流程；級別名稱 `tier` 和 `.agents/skills/catalog.json` 的 skill 安裝類別 `tier`（core／stack／optional）衝突；降級會把資安等保護一起關掉 |
| C：只有工作規模（每次工作自己決定流程） | 日常改動省 token | 沒有專案層級的底線，要給別人用的系統可能永遠沒有安裝更新、資安對照等 |
| **D：兩種規模，用同一組詞**：專案規模 `scale` 決定底線，工作規模 `scope` 決定這次的流程；保護既有承諾的檢查依事實啟用，不依級別 | 底線與日常流程分開；小改動走輕流程；名稱不衝突；降級不留暗傷 | 多一個要標記的欄位；需要防止 Agent 低報工作規模 |

## 3. 決策與理由

採用**方案 D**（使用者 2026-12-14 決定）。

1. **專案規模** `[project] scale = "feature" | "module" | "system"`：整個 repo 是一個功能、一個模組（多個功能整合），還是可以完整投入使用的系統（含安裝、更新、資安、維運）。**預設 `system`**。既有專案沒有這個欄位時，`agentctl update` 寫入 `system`，同時記錄基準，更新前就存在的文件缺漏只列為「建議補」。
2. **工作規模** `scope = feature | module | system`，標在每張任務卡和每份規格：
   - `feature`：只動一個模組內部（修 bug、內部重構）→ TDD。
   - `module`：新功能、改 API／資料結構／MCP 工具、動到兩個以上模組 → SDD → BDD → TDD，3 個角色計畫。
   - `system`：新增或拆分模組、改分層、部署、安裝更新、存取模式、發版 → 再加 11 個角色計畫與完成定義檢查。
   - 這取代並擴充核心規則 16 的兩級分法。
3. **工作規模不能降低專案底線**：在 `system` 專案裡做 `feature` 工作只是流程變輕，資安、測試、文件聯動照常檢查。`check` 比對實際改動，標 `feature` 卻改到 API、資料結構、對外入口或兩個以上模組時，要求改標或寫明理由。工作規模高於專案規模時只提示升級，不擋下。
4. **保護既有承諾的檢查依事實啟用，不依級別**：資安底線、公開 repo 規則（依 `visibility`）、已發布版本的安裝更新與資料遷移（依 `v*` 標籤）、測試數量只增不減、交接看板、已 Accepted 的 ADR。降級（含直接 `system` → `feature`）不刪檔、必須寫原因、記錄在 `.agents/scale-history.json`，並在不再由工具維護的文件加上過時提醒。
5. **名稱**：不用 `tier`，避免和 skill 目錄的 `tier` 混淆；兩種規模用同一組詞，使用者與 Agent 只要記一套說法。

## 4. 影響與代價

- **正面**：小專案與日常小改動走輕流程，省 token 也省時間；完整系統的底線不會因為降級或低報被跳過；升級、降級都有固定步驟，不會一次冒出大量錯誤。
- **代價**：
  - 任務卡與規格多一個 `scope` 欄位；Agent 可能低報規模來省流程，所以必須實作 `check` 的改動比對（SPEC-003 R0.7 第 3 點、S26）。
  - `check`、`scan`、`finish`、`code-review-guard` 都要讀取 `scale` 與 `scope`，框架腳本變複雜。
- **要同步修改的地方**（依 SPEC-003 實作）：
  - `.agents/project.toml`、`new_project`（`--scale`）、MCP `create_project`（`scale` 參數）、`agentctl scale show|set`、`agentctl task create --scope`。
  - `AGENTS.md` 核心規則 16 改寫成三級（依 SPEC-003 R8.6 的精簡格式）。
  - `docs/specs/_TEMPLATE.md` 開頭加「工作規模」欄。
  - `docs/standards/testing/sdd_bdd_tdd.md` 改成依工作規模說明流程。
- **之後要注意**：工作規模的判斷條件若常有爭議，回頭修改本 ADR 的條件表，或以新 ADR 取代。

## 相關文件

- [ADR-024](024-review-roles-kickoff-and-suggestions.md)
- [SPEC-023](../specs/023-review-roles.md)
