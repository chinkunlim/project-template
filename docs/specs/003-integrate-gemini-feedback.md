# SPEC-003：整合 gemini-notebook-study-studio 的母版回饋（分級、資安底線、文件聯動）

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-14
- **相關任務 / ADR**：[ADR-006](../adr/006-project-scale-and-work-scope.md)（專案規模 `scale` 與工作規模 `scope`）、[ADR-007](../adr/007-support-claude-code-and-antigravity-only.md)（只支援 Claude Code 與 Antigravity）；回饋來源見下方「來源」
- **來源**：`~/Desktop/projects/gemini-notebook-study-studio/docs/TEMPLATE_FEEDBACK.md`（2026-12-14 版，總表 106 條，已對照母版 `198555e`）。回饋的完整說明以該檔同編號小節為準，本規格只寫「收不收、放哪一級、哪個階段、怎麼驗收」。

## 1. 目標

把 gemini-notebook-study-studio 專案實際踩過的 106 條經驗整合進母版，讓新專案**一開始就做對**，不必像該專案那樣事後補（事後改了 249 個 inline 事件、275 個 `style=`、做了 8 輪多角色審核才補齊）。

成功的樣子：

1. **不變重**：小專案照樣輕便。所有新規則依「專案規模分級」（`scale`）啟用，`feature` 級新專案的必做項目不比現在多。
2. **規則有工具檢查**：每一條收進來的規則，都對應到 `agentctl check`、`agentctl scan`、`agentctl finish`、pre-commit、pre-push 或 CI 其中一個檢查；做不到自動檢查的只當參考文件，不寫成核心規則。
3. **資安底線對所有專案生效**：推送前掃描秘密與個資、帳密只放 `.env`、測試不碰真資料。
4. **紀錄系統互相連結**：SPEC、ADR、ISSUE、ROADMAP、任務卡之間有編號雙向引用，並由工具檢查斷鏈。
5. **規則精簡、按需載入、省 token**：每次對話常駐的內容縮小，同一條規則只寫在一個地方，Agent 只在需要時讀相關規範（階段 1）。
6. **106 條逐條有結論**：每條都標記為「採用」「選用模組」「不採用」或「另案」，回寫來源專案的 TEMPLATE_FEEDBACK 狀態。

## 2. 使用情境

- **使用者建立新專案**：`new_project --scale feature` 做週末小工具，只拿到最小必要結構；`--scale system` 做要給別人用的系統，拿到全套（多角色計畫、OWASP 對照、一鍵安裝與更新、完成定義清單）。
- **Agent 開工、寫程式、收工**：依專案的 `scale` 自動決定要檢查哪些項目；收工前 `agentctl docs check` 擋下斷鏈與狀態矛盾。
- **使用者推送**：pre-push 先掃描要推出去的 commit 內容（秘密、email、個資），有問題就擋下並列出位置。
- **既有專案升級**：`agentctl update` 同步新框架後，可用 `agentctl scale set <級別>` 升級；母版 `scan` 依各專案的 `scale` 評分，不要求小專案做全套。

## 3. 需求

### 3.0 兩種規模：專案規模與工作規模（所有階段的共同基礎）

同一組詞 `feature`（功能）／`module`（模組）／`system`（系統）用在兩個地方（使用者決定，2026-12-14）：

- **專案規模**（`project.toml` 的 `[project] scale`）：整個 repo 是一個功能、一個模組（多個功能整合），還是一個可以完整投入使用的系統。決定專案的**底線**。
- **工作規模**（每張任務卡、每份規格的 `scope`）：這次改動是一個功能、一個模組，還是系統層級。決定這次工作**要走多重的流程**（見 R0.7）。

> 不沿用 `tier` 這個名稱：母版 `.agents/skills/catalog.json` 已用 `tier` 表示 skill 安裝類別（core／stack／optional）。

| 專案規模 | 意思 | 適用 | 必做範圍 |
|---|---|---|---|
| `feature` | 整個 repo 就是一個功能 | 週末小腳本、個人一次性工具 | DATA_DIR 分離、ISSUE 紀錄、基本測試、資安底線（階段 2） |
| `module` | 多個功能整合成一個模組 | 會用幾個月的個人工具 | `feature` ＋ 規格、分層檢查、CI、文件聯動基本三件（SPEC／ADR／ISSUE） |
| `system` | 所有模組整合成可以完整投入使用的系統；除了功能，還包含安裝、更新、資安、維運 | 要給別人用、或公開發布 | `module` ＋ 多角色計畫與審核、完成定義 11 類、OWASP／Twelve-Factor 對照、一鍵安裝與更新、完整文件聯動 |

- **R0.1（使用者決定：預設 system）**：`.agents/project.toml` 新增 `[project] scale = "feature" | "module" | "system"`，**預設 `system`**。既有專案沒有這個欄位時，`agentctl update` 寫入 `scale = "system"`，並同時依 R0.5 記錄基準：更新前就存在的文件只列為「建議補」，所以既有專案不會在更新後瞬間冒出大量錯誤。
- **R0.2**：`new_project` 新增 `--scale`（預設 `system`）；`agentctl scale show|set <級別>` 查看與調整，升級時列出新增的必做項目。
- **R0.3**：`check`、`scan`、`finish`、`code-review-guard` 讀取 `scale`，只對該級別的必做項目給錯誤；更高級別的項目只顯示為建議。
- **R0.4**：兩種規模的決策已寫成 [ADR-006](../adr/006-project-scale-and-work-scope.md)。
- **R0.5（升級不卡關，使用者 2026-12-14 詢問後加入）**：`agentctl scale set system` 先以 dry-run 列出差距，確認後：
  1. 補上缺少的範本檔（`SECURITY.md`、`GLOSSARY.md`、`update.sh`、ROADMAP、OWASP／Twelve-Factor 對照段落），**既有檔案一律不覆蓋**；
  2. 每個差距在 ROADMAP 開一個 `R-NN`（類別「核心」），讓補齊工作有紀錄；
  3. 記錄升級當下的基準（`.agents/scale-baseline.json`：當時已存在的文件清單；每次升級都重新記錄，降級後再升級也以新的時間點為準）。升級**之前**就存在的文件，文件聯動檢查（R4.4）只列為「建議補」；升級**之後**新增或修改的文件才列為「必須修」。避免升級瞬間冒出大量錯誤。
  4. `finish` 的完成定義在 ROADMAP 那些 `R-NN` 結束前照常列為未完成（不放寬發版標準）。
- **R0.6（降級不留暗傷：system → module → feature，含直接 system → feature；使用者 2026-12-14 要求全部解決）**

  **核心原則**：級別只決定「新工作要走多重的流程」；凡是**保護既有承諾**的檢查（資料、使用者、公開內容、已發布版本、既有測試），一律依「事實」啟用，不依級別，降級也不會關掉。

  | 依事實啟用的保護 | 判斷依據 | 降級後 |
  |---|---|---|
  | 資安底線（階段 2） | 一律 | 照常執行 |
  | 公開 repo 規則（R2.8） | `[project] visibility = "public"` 與 GitHub 實際可見度 | 照常執行 |
  | 已發布版本的安裝、更新、資料遷移、備份還原檢查（G1、C10） | repo 有 `v*` 版本標籤（代表可能已有人安裝） | 照常執行，避免已安裝的人無法更新或遺失資料 |
  | 測試數量只增不減 | 一律 | 刪除測試檔要在 commit 訊息寫原因與 `Refs`，否則擋下 |
  | 交接看板與任務卡 | 一律 | 照常維護（Agent 交接靠它，也是新對話不必重讀全部文件的關鍵） |
  | 已 Accepted 的 ADR | 一律 | 仍受核心規則 3 約束，降級不會讓舊決定失效 |

  **降級流程**（`agentctl scale set <module|feature> --reason "<原因>"`）：
  1. **不刪除任何檔案**：`SECURITY.md`、`GLOSSARY.md`、`update.sh`、CI workflow、規格、ROADMAP 都保留；CI workflow 照常執行，不自動停用。
  2. **先以 dry-run 列出影響**：哪些檢查從「錯誤」變成「建議」、哪些檔案從此沒有工具維護、哪些保護因為上表的事實而**繼續生效**。
  3. **必須寫原因**：`--reason` 必填；原因寫進 CHANGELOG Unreleased、交接看板，並追加到 `.agents/scale-history.json`（日期、從哪級到哪級、原因、操作的 Agent）。
  4. **過時提醒**：不再由工具維護的文件在開頭加一行「最後一次由 <級別> 級檢查：YYYY-MM-DD」。降到 `module` 時標在 `GLOSSARY.md`、OWASP／Twelve-Factor 對照；降到 `feature` 時再加上 `ARCHITECTURE.md`、`SPECS.md`、ROADMAP。
  5. **跨級降級等於逐級降級**：`system → feature` 依序套用 `system → module` 與 `module → feature` 兩段的處理，dry-run 一次列出兩段的影響，結果和分兩次降級完全相同。
  6. **進行中的工作**：有 `in_progress` 的任務卡時，dry-run 列出這些卡片；降級後它們的驗收條件維持建立當時的級別，不因降級而變鬆。
  7. **重新升級**：依 R0.5 以新的時間點記錄基準，並列出降級期間累積的「建議」項目，讓使用者決定哪些要補。

- **R0.7（工作規模，使用者 2026-12-14 決定加入）**：每張任務卡與每份規格標記 `scope = feature | module | system`，決定這次工作的流程：

  | 工作規模 | 判斷條件（符合任一即是） | 流程 |
  |---|---|---|
  | `feature` | 只動一個模組內部；不改 API、資料結構、對外入口；修 bug、內部重構 | TDD（`tdd-bugfix`）；是 bug 就寫 ISSUE；不需要規格與多角色計畫 |
  | `module` | 新增功能；改 API、資料結構或 MCP 工具；動到兩個以上模組 | SDD → BDD → TDD：先寫規格（含 Given/When/Then），3 個角色計畫（PM、QA、資安）；有架構取捨就寫 ADR |
  | `system` | 新增或拆分模組；改分層、部署、安裝更新、存取模式；要發版 | `module` 的全部 ＋ 11 個角色計畫與審核、完成定義檢查（R3.2） |

  1. **建立時決定**：`agentctl task create "<標題>" --scope <規模>`；Agent 依上表提出建議，使用者可改。沒給時由 Agent 依上表判斷並寫明理由。
  2. **工作規模不能超過專案規模**：在 `feature` 專案裡開 `module` 或 `system` 的工作，提示「這個專案可能該升級」（列出 `agentctl scale set` 的 dry-run），不擋下。
  3. **防止低報**：`check` 比對實際的改動與任務卡的 `scope`：標 `feature` 卻改到 API、資料結構、對外入口或兩個以上模組時，要求改標規模或寫明理由。
  4. **專案的底線不因工作規模降低**：在 `system` 專案裡做 `feature` 工作，只是流程變輕；資安、測試、文件聯動等專案底線照常檢查。
  5. 這條取代並擴充核心規則 16 的兩級分法（修 bug／重構走 TDD；新功能走 SDD→BDD→TDD），`AGENTS.md` 核心規則依 R8.6 的格式同步改寫。

### 3.1 階段 0：框架修正（來源專案已實作，直接併回）

- **R1.1（B6）**：任務卡新增 `deferred`（使用者暫停）與 `waiting_user`（等使用者驗收）狀態，`finish` 認得這兩種狀態。
- **R1.2（B7）**：`finish --tag` 發版時同步更新 `uv.lock` 內本專案的版本。
- **R1.3（B8）**：預設測試指令改為 `uv run python -m unittest discover -s tests -t . -b`（母版與各 pack 範本、`compliance-scanner`、`tdd-bugfix` 一致）。
- **R1.4（B9）**：任務卡狀態只能經 `agentctl` 修改；`check` 比對任務卡與交接看板，不一致時報錯。
- **R1.5（B15）**：`code-review-guard` 的「刪除註解」檢查依副檔名判斷註解語法（CSS `#id`、Markdown `#` 標題不算註解）；檔案拆分搬移的註解（含未追蹤的新檔）不算刪除。
- **R1.6（B16、B26）**：`collect_feedback.py` 只讀「總表」那一張表、認得「已整合」狀態、略過已封存的專案。
- **R1.7（2026-12-14 全面掃描發現）母版版本對不起來**：`pyproject.toml` 與 `FRAMEWORK_VERSION` 是 3.6.0，但 CHANGELOG 最後一個版本段落是 3.4.0、最後一個 git 標籤是 `v3.3.0`（之後 38 個 commit）；3.5.0、3.6.0 是在 Unreleased 裡直接改版號，沒有走 `finish --tag`。各子專案的 `framework.lock` 記錄 3.6.0，卻找不到對應的標籤與變更說明。開始階段 0 之前，先把現況整理成正式的 3.6.0 版本（CHANGELOG 段落＋標籤），之後只能經 `finish --tag` 改版號；`scan` 檢查三處版本與最新標籤一致（關聯 ISSUE-003）。
- **R1.8（全面掃描發現）`agentctl status` 在母版顯示 `framework v?`**：母版本身沒有 `.agents/framework.lock`，`cmd_status` 讀不到版本。母版要改讀 `FRAMEWORK_VERSION`。
- **R1.9（全面掃描發現）交接看板過期**：看板的「最新 Git Commit」停在 `ae06985`，實際 HEAD 是 `198555e`（最後一次 commit 沒有更新看板）。`check` 比對看板與 HEAD，落後時提示（和 R1.4 一起做）。
- **R1.10（全面掃描發現）`scan` 的盲點**：本次 `agentctl scan` 給 100／100，卻沒有發現 R1.7～R1.9。`compliance-scanner` 加上版本一致性、看板新鮮度兩項檢查。
- **R1.11（全面掃描發現）回饋清單部分重複**：`docs/FEEDBACK_BACKLOG.md` 有 13 條待決定。其中 7 條（A1～A5、B1、C1）來自 notebooklm-batch-studio，已整合進 gemini 的 TEMPLATE_FEEDBACK，逐條對到本規格的編號後標示「已由 SPEC-003 取代」；B2（note-studio「使用者需求總表」，即母版自己 TEMPLATE_FEEDBACK 唯一一條待決定）對到 R4.3 的 ROADMAP，改為已整合；其餘 5 條（C2～C6，note-studio 的版本發布、生成狀態、提示詞驗證、瀏覽器選擇器、資料搬移）**不在本規格範圍**，保留在 BACKLOG 待日後決定。

### 3.2 階段 1：精簡規則與載入方式（使用者 2026-12-14 決定加入）

- **為什麼排在這裡**：階段 2～6 都會新增規則。先定好「規則寫在哪、怎麼寫、何時載入」，後面的規則一次寫對，不必先塞進現有的大檔再搬。
- **現況（2026-12-14 量測）**：`AGENTS.md` 約 1.2 萬字，每次對話都載入；交接看板 113 行，開工必讀；`docs/standards/` 共 118 KB，而且**新舊兩套並存**：舊的大檔 `CODING_PRINCIPLES.md`（15 KB）、`ARCHITECTURE_RULES.md`（11.7 KB）、`TESTING_AND_QUALITY.md`，和新的 `coding/`、`architecture/`、`testing/` 模組談同樣的規則，`AGENTS.md` 兩邊都有連結（核心規則 1 指向 `CODING_PRINCIPLES.md` §0，§4 指向 `coding/*.md`），改一邊忘另一邊就會矛盾。
- **編號說明**：R 編號是固定編號，不隨階段順序改變；本階段的需求用 R8.x。

**規則的格式與位置**

- **R8.1 盤點分類**：`AGENTS.md`、`docs/standards/` 與各 skill 裡的每一條規則，標記成四類之一：「常駐」（每次對話都要知道的底線）、「依路徑」（動到某些資料夾才需要）、「依任務」（做某類工作才需要）、「已由工具檢查」。盤點結果寫進 `docs/standards/STANDARDS.md`，它成為唯一索引：每份規範一列，只寫「名稱＋一句話觸發條件＋路徑＋負責的檢查」。
- **R8.2 每條規則有固定編號，只寫在一個地方**：規則編號如 `RULE-CODE-001`；完整內容只在一個規範檔，其他文件（含 skill）只引用編號，不重寫內容。舊大檔（`CODING_PRINCIPLES.md`、`ARCHITECTURE_RULES.md`、`TESTING_AND_QUALITY.md` 等）的內容拆進對應模組後刪除，所有連結改指向模組。
- **R8.3 規則的寫法**：用「必須／禁止／當 <條件> 就 <動作>」的條列斷言，一條一行；理由與案例只留一句，詳細出處用 ADR、ISSUE 編號連結，不在規範檔裡講故事。
- **R8.4 能用工具檢查的就交給工具**：每條規則標上負責的檢查（例：`[檢查：review_guard:layers]`）或 `[人工]`。有工具負責的規則，規範檔只留一行加檢查名稱；工具違規時的錯誤訊息要寫出規則編號與修正方式，讓 Agent 從錯誤訊息就知道怎麼改，不必事先讀規則。階段 2～6 新增的規則一律照這個格式。
- **R8.5 衝突時的優先順序**：寫進 `AGENTS.md` 開頭：使用者當下的明確指令（和已 Accepted 的 ADR 衝突時，先停下來問，核心規則 3）＞ ADR ＞ `PROJECT_RULES.md` ＞ `AGENTS.md` 核心規則 ＞ `docs/standards/` ＞ skill 內文。skill 不得自行訂出和上層相反的規則；需要例外時寫在 `PROJECT_RULES.md` 並附依據。

**載入方式**

- **R8.6 `AGENTS.md` 只放三樣**：核心規則（只列編號與一行斷言）、衝突優先順序、索引表（指向 `STANDARDS.md` 與 skills）。§4「依任務載入」表在 R8.16 完成後移除。指令對照表移到 `agentctl help`（依使用者的口語查得到對應指令）；目錄樹只留在 `PROJECT_TREE.md`；文件位置表併入 `STANDARDS.md`。目標：`AGENTS.md` ≤ 4,000 字。
- **R8.7 常駐檔案不放會變動的內容**：`AGENTS.md` 與自動產生的 `CLAUDE.md`、`GEMINI.md` 等入口檔不放時間、commit 編號、計數等每次會變的內容，讓提示快取可以重複使用；會變的狀態只放在交接看板與 `agentctl status` 的輸出。
- **R8.8 依資料夾載入**：`project.toml` 新增 `[context.paths]`，把路徑樣式對應到規範模組（例：`"src/**/entrypoints/http/**" = ["web/fastapi_mcp.md"]`）。`agentctl sync` 只為 Claude Code 與 Antigravity 產生對應檔案（R8.27）：Claude Code 用子資料夾的 `CLAUDE.md`；Antigravity 若有依路徑套用規則的機制就用它，沒有則在它的入口檔寫明「動到這些路徑時讀這份」。實作時依兩者當時的官方說明確認格式，寫進 `MULTI_AGENT_COLLABORATION.md`。
- **R8.9 skill 分三層**：`SKILL.md` 的 frontmatter `description` 寫清楚「做什麼、何時觸發」；本文只寫流程步驟，控制在 500 行以內；細節放 `references/`，並在本文寫明「什麼情況才讀哪一份」；可重複執行的檢查放 `scripts/`，讓 Agent 執行腳本看結果，而不是讀規則自己判斷。

- **R8.16 「依任務」的規範改寫成 skill（使用者 2026-12-14 決定加入）**：R8.1 分類為「依任務」的規範，改由 skill 的觸發條件自動載入，不再靠 Agent 查 `AGENTS.md` §4 的表：
  1. **優先併入現有 skill**：每列先對到現有 skill，把規範放進該 skill 的 `references/`，並在 `SKILL.md` 寫明何時讀它。預定對應（實作時依 R8.1 盤點結果確認）：
     - 寫程式、重構、加註解 → `code-review-guard`
     - 寫測試、新功能開發 → `tdd-bugfix`
     - UI 介面設計、視覺風格 → `frontend-design`
     - Git commit、交接、收工 → `session-closeout`
     - 新增模組、分層架構 → `compliance-scanner` 或新增 skill（盤點時決定）
  2. **找不到合適的現有 skill 才新增**：例如「開發 Web／API／MCP」、「環境、依賴、DATA_DIR、安裝更新」、「修改或寫入資料」。新 skill 也算常駐成本（名稱＋描述每次都載入），所以每新增一個，`context report`（R8.15）的常駐大小要重新量測，不得超過 `[context]` 上限。
  3. **觸發條件要寫清楚**：`description` 寫明「做什麼」與「何時觸發」，用使用者實際會說的話（例：「做網頁」「接 Open WebUI」「改資料庫」），避免該觸發時沒觸發。
  4. **兩個 Agent 工具共用同一組 skill**：Claude Code 與 Antigravity 都透過 ADR-004 的軟連結讀同一份 skill，不各寫一套；`STANDARDS.md` 索引仍保留每份規範的路徑，供人查閱與 `docs lint` 檢查。
  5. **不改成 skill 的規則**：「常駐」的底線留在 `AGENTS.md`；「依路徑」的用 `[context.paths]`（R8.8）；「已由工具檢查」的留在 `scripts/`、hooks 與 `code-review-guard`。
  6. 完成後移除 `AGENTS.md` §4 表，並由 `docs lint` 檢查：每份「依任務」規範都至少被一個 skill 的 `SKILL.md` 引用。

- **R8.17 skill 包成 CLI 使用（使用者 2026-12-14 決定加入）**：能打包成 skill 的工作，可執行的部分一律接上 CLI，`SKILL.md` 只寫「何時用、執行哪個指令、怎麼讀結果」：
  1. **判斷與流程分開**：檢查、產生檔案、改狀態、量測這類有固定步驟的工作，寫成 `agentctl` 子指令或 skill 的 `scripts/`；只有需要判斷的部分（例：設計審查、角色計畫的內容）才留在 `SKILL.md` 文字。
  2. **輸出給 Agent 讀**：成功時一行摘要；失敗時每個問題列出規則編號、位置（檔案:行號）、修正方式、下一步要執行的指令。加 `--json` 時輸出同樣欄位的 JSON，讓 Agent 不必解析文字。
  3. **先預覽再執行**：會修改檔案的指令都有 `--dry-run`（呼應回饋 A1）。
  4. **和其他入口共用同一份實作**：CLI、MCP 工具、HTTP 路由呼叫同一組 `services/`（核心規則 13），skill 不另外寫一套邏輯。
  5. `docs lint` 檢查：`SKILL.md` 提到的指令都存在；同一段檢查邏輯沒有同時寫在 `SKILL.md` 文字與腳本兩處。

**對話與輸出**

- **R8.10 一個階段一個乾淨的對話**：規劃、實作、驗證分開進行（新對話或子代理），每個階段只載入需要的規範與工具；交接只靠任務卡、規格編號（R／S）與計畫檔，不靠前一段對話的記憶。寫進 `MULTI_AGENT_COLLABORATION.md`。
- **R8.11 交接看板精簡**：`LATEST.md` 的即時看板＋最近一次交接控制在 40 行內，較舊的交接紀錄移到 `.agents/handoff/archive/`；`agentctl status` 只印看板、進行中任務與下一步。
- **R8.12 指令只在失敗時輸出細節**：`check`、`scan`、測試在全部通過時各只印一行摘要，失敗時才印細節；`--verbose` 可看完整輸出。
- **R8.13 大文件按編號讀取**：新增 `agentctl docs show <編號>`，只印出一節（例：`SPEC-003 R0.7`、`ADR-005`、TEMPLATE_FEEDBACK 的 `A2`），不必把整份文件讀進對話。

**更省 token 的工作方式（使用者 2026-12-14 決定全部加入）**

- **R8.18 只檢查改到的部分**：新增 `agentctl check --changed`，只對 git diff 涉及的檔案跑 code-review-guard、lint 與相關測試，開發途中使用；commit 前（pre-commit）與 CI 一律跑完整檢查，不得用 `--changed` 取代。
- **R8.19 鷹架產生，AI 只填業務邏輯**：樣板程式（新模組、HTTP 路由＋MCP 工具＋網頁三入口、adapter、測試骨架、規格與計畫範本）一律由 `agentctl` 或 pack 的產生指令建立，Agent 只寫業務邏輯；`SKILL.md` 寫明「先跑哪個產生指令」。產生的程式本身要有母版測試。
- **R8.20 用失敗的測試當規格**：實作階段 Agent 以 `spec_trace`（R4.1）列出尚未通過的驗收場景與失敗測試的輸出為主要依據，只有需要釐清時才用 `agentctl docs show` 讀規格的那一段，不重讀規格全文。寫進 `testing/sdd_bdd_tdd.md` 的對應 skill。
- **R8.21 先搜尋再讀檔**：規則寫明「先用 `graphify query`、grep 找到位置，再只讀需要的行；不整檔讀入超過 500 行的檔案」。graphify 圖譜過期時 `status` 提示更新（和回饋 B18 一起做）。
- **R8.22 依工作規模選模型與推理強度**：`MULTI_AGENT_COLLABORATION.md` 寫明建議對照：`feature` 用一般強度；`module` 的規格與計畫、`system` 的設計與審查用最強模型與高推理強度；大範圍搜尋、唯讀掃描、整理 log 交給子代理或較便宜的模型，只回報結論。只寫建議，由使用者在各 Agent 工具中設定；母版不替使用者切換模型。
- **R8.23 開工自動帶入精簡狀態**：新增 `agentctl status --brief`（≤ 20 行：分支、未提交檔案數、進行中任務、上次的下一步、待你測試數）。`agentctl sync` 為 Claude Code 設定 SessionStart hook，開工時自動執行它；Antigravity 若支援同類的開工 hook 就同樣設定，不支援則在它的入口檔寫明「開工先執行 `agentctl status --brief`」。產生的 hook 設定只寫在專案內，不修改使用者的全域設定。
- **R8.24 報告寫進檔案，對話只回摘要**：審查報告、掃描結果、計畫、walkthrough 等長內容寫進 repo（`docs/`）或 `DATA_DIR/reports/`，對話中只回結論、數字與檔案連結；寫進 `MULTI_AGENT_COLLABORATION.md`。
- **R8.25 測試結果快取**：`agentctl check` 以「受測程式＋測試＋相依鎖定檔」的雜湊為鍵，記錄上次通過的結果於 `DATA_DIR/cache/`；鍵相同時開發途中可直接沿用並標示「沿用快取」。pre-commit、`finish`、CI 一律不使用快取。加 `--no-cache` 可強制重跑。
- **R8.26 用數據決定要精簡哪些規則**：`check`、`code-review-guard`、pre-commit、pre-push 每次擋下時，把規則編號與時間追加到 `DATA_DIR/logs/rule-hits.jsonl`（不記程式內容）。新增 `agentctl docs stats`：列出各規則被擋下的次數。精簡原則：常被違反且只有文字的規則，優先改成工具檢查；**只有「已由工具檢查」且長期沒被違反的規則**才可以把文字縮成一行；`[人工]` 規則不因沒被違反而刪除。每次精簡前後各跑一次 `docs stats` 與 `context report`，數字寫進 PR 或 commit 說明。

**支援的 Agent 工具**

- **R8.27 只支援 Claude Code 與 Antigravity（使用者 2026-12-14 決定，見 [ADR-007](../adr/007-support-claude-code-and-antigravity-only.md)）**：
  1. 母版的新功能（依資料夾載入、開工 hook、skill、入口檔）只針對這兩個工具設計與測試；本規格所有「各 Agent 工具」都指這兩者。
  2. `.agents/lib/project_config.py` 的預設 `[agents] adapters` 改為 `["claude", "gemini"]`（`gemini` 產生 `GEMINI.md`，給 Antigravity 讀）；`sync_agent_adapters.py` 不再預設產生 Copilot、Cursor、Windsurf 的入口檔。
  3. **既有檔案不自動刪除**：母版與子專案已有的 `.github/copilot-instructions.md`、`.cursor/rules/`、`.windsurf/rules/`，由 `agentctl sync --prune --dry-run` 列出，經使用者確認後才刪除；`.github/workflows/` 等非入口檔不受影響。
  4. `AGENTS.md` 開頭的支援工具說明、`MULTI_AGENT_COLLABORATION.md`、`tree_annotations.py` 同步改成只列這兩個工具。
  5. 之後要加回其他工具時，以新 ADR 取代 ADR-007，並在 `adapters` 加回對應項目。

**治理與量測**

- **R8.14 `agentctl docs lint`（規範體檢）**：和 R4.4 的 `docs check`（連結）互補，檢查規則本身：
  1. **確定性檢查**（`check` 與 CI 都跑）：同一規則編號定義在兩個檔案、規則沒有編號、標註的檢查名稱不存在、引用已刪除的檔案或指令、`AGENTS.md` 與 `SKILL.md` 超過大小上限、常駐檔案含有會變動的內容。
  2. **語意檢查**（手動或排程，不進每次 CI）：交給推理能力較強的模型掃描所有規範與 skill，找出不同檔案之間條件相反或互相矛盾的規則、重複但措辭不同的規則、過時的規則；只產生建議報告（放 `DATA_DIR/reports/`），**不自動修改**任何文件，由使用者決定。
- **R8.15 量測**：新增 `agentctl context report`，列出每次對話常駐的內容大小（`AGENTS.md`、入口檔、交接看板）與各規範模組的大小；上限寫在 `project.toml` 的 `[context]`（如 `always_loaded_max_chars`），超過時 `check` 報錯。重構前後各跑一次，貼出數字當證據（核心規則 2）。

### 3.3 階段 2：資安底線（所有級別）

- **R2.1（E15）**：pre-push 掃描「要推出去的所有 commit」的內容與新增檔案：API key、token、私鑰、email、電話、身分證字號格式；發現時擋下並列出 commit、檔案與行號，輸出遮蔽秘密原文。
  - **工具（使用者決定：有現成工具就用現成工具）**：採用 `gitleaks`。理由：能直接掃描一段 commit 範圍（pre-push 需要的正是「要推出去的 commit」）、可遮蔽輸出、可用設定檔擴充規則。
  - **安裝**：寫進母版與新專案的 `Brewfile`（`brew "gitleaks"`），由 `brew bundle` 安裝；這是 `ENVIRONMENT_AND_DEPENDENCIES.md` §5 允許的系統工具做法。Agent 執行安裝前仍須徵求使用者同意。
  - **規則**：專案根目錄 `.gitleaks.toml` 沿用 gitleaks 內建規則，再加 email、台灣手機號碼、身分證字號格式；已確認的誤判用 gitleaks 的忽略機制登記（登記指紋，不登記原文）。
  - **沒有安裝 gitleaks 時**：pre-push 不放行，改用母版現有的 `SECRET_PATTERN` 做最低限度掃描，並提示執行 `brew bundle`；`agentctl doctor` 回報缺少。
  - 實作時以當時 gitleaks 版本的官方說明確認子指令與參數，寫進 `docs/standards/GIT_AND_VERSIONING.md`。
- **R2.2（E16）**：`code-review-guard` 擋下程式、測試、前端、預設值中出現的帳號、密碼、PIN、含金鑰網址；設定缺少時程式要明確報錯，不可使用寫死的預設帳密。
- **R2.3（E11、E3）**：`new_project` 建立時完成「開工第一天資安清單」：`.gitignore` 含 `.env` 與憑證、`.env` 與憑證資料夾權限 600／700、伺服器啟動時再次收緊權限。
- **R2.4（F1）**：所有新專案附測試隔離守衛 `tests/__init__.py`：DATA_DIR 與登入資料夾指向暫存目錄、不讀真正的 `.env`、擋下非本機網路連線。
- **R2.5（C1）**：只有 `config` 層可以呼叫設定載入函式；`AppConfig` 集中所有 DATA_DIR 子路徑；由 `code-review-guard` 檢查。
- **R2.6（C16）**：每個 `except` 都要記 log，禁止 `except: pass` 與空的 `except Exception`；HTTP 存取 log 遮蔽 token。
- **R2.7（E7）**：`module` 以上的 CI 範本含 `pip-audit`／`pnpm audit`、GitHub Actions 以 SHA 鎖版、workflow 預設 `permissions: contents: read`、授權檢查（預設禁用 AGPL，可在 `project.toml` 調整）。
- **R2.8（E10、E12）**：`system` 級附 `SECURITY.md` 範本。公開 repo 的規則（去識別化檢查、「公開版預設資料夾名稱不同」、`SECURITY.md` 必備）**依「repo 是否公開」啟用，不依級別**：以 `[project] visibility = "public"` 設定，`agentctl doctor` 用 `gh repo view` 比對實際可見度，不一致時報錯。這樣任何級別的公開 repo 都不會因為降級而失去保護。

### 3.4 階段 3：分級落地、完成定義與協作流程

- **R3.1（A12）**：實作 3.0 節的分級。
- **R3.2（B21）**：`agentctl finish` 依 `scale` 逐項檢查完成定義 11 類（三個入口、安裝與更新、資料、第一次使用、可觀察性、測試與 CI、資安、文件、給別人用、介面、發版）；能自動檢查的自動檢查，不能的列成使用者勾選清單；`new_project` 結束時印出該級別的完成定義。
- **R3.3（G1）**：`module` 以上附 `update.sh`（可重跑、不覆蓋設定、先停服務、備份、依版本標籤更新、遷移），補齊核心規則 14 的「更新」部分。
- **R3.4（F2、F3、F4、F7、F8）**：CI 範本（檢查與端到端兩個 job 平行）、`scripts/ci_status.py --wait`（推送後等 HEAD 的 CI 結果）、覆蓋率總門檻與個別模組下限、快速測試組、README 數字由測試比對。
- **R3.5（B11、B13）**：`system` 級附功能盤點 `feature_inventory.py`、發版前功能檢討、`release_tag.py`（取該版 CHANGELOG 建立 GitHub Release）。
- **R3.6（A1、A9、A11、B5、B18、B22）**：依 R8.2～R8.4 的格式寫成有編號的規則，放進 `MULTI_AGENT_COLLABORATION.md`（只有屬於「常駐」的才進 `AGENTS.md` 核心規則）；「手工」視為「收工」的對照放進 `agentctl help`：設定與驗證一律做成指令（附 `--dry-run`）；「手工」視為「收工」；多個 Agent 共用資料夾時收工只提交自己的檔案；一次只有一個 AI 寫程式、平行用 worktree；開工先查 graphify 圖譜並檢查圖譜新鮮度；各 Agent 工具的外掛與 MCP 設定由 `agentctl sync` 對齊；新專案的 DATA_DIR、登入資料夾、埠號一律以新名稱命名，`doctor` 檢查不與其他已登記專案重複。

### 3.5 階段 4：文件聯動與規格追蹤

- **R4.1（B1）**：`spec_trace.py`：測試以 `@spec SPEC-NNN Sx` 標註；`module` 以上的 CI 擋下沒有測試的驗收場景；被取代的場景標 `[Superseded by ADR-NNN]`。
- **R4.2（B2、B3）**：規格範本必寫「不做什麼」、需求 R 與驗收 S 編號；ISSUE 範本把「防回歸測試」設為必填、根因寫到程式層級、程式碼註解加 `Refs: ISSUE-NNN`、外部根因只能標「已規避」。
- **R4.3（B19、B23、B24、B10）**：新增 `docs/ROADMAP.md` 範本（固定編號 `R-NN`、`#NN`；不刪除只改狀態，含「放棄」「被取代」與原因；「待你測試」清單）與 `docs/plans/`（實作計畫每版一檔、附 Mermaid 心智圖）；Agent 每步更新，`status` 開工時顯示。
- **R4.4（B25）**：`agentctl docs check`（併入 `check` 與 `project-auditor`）：斷鏈、缺少的反向連結、孤兒文件、編號衝突、狀態矛盾；結果分「必須修」與「建議補」，`closeout` 前不得有「必須修」。必須連結的範圍依 `scale`：`module` 只檢查 SPEC／ADR／ISSUE 三者，`system` 檢查聯動表全部。
- **R4.5（B25）**：`adr-issue-tracker` 的 `--add-adr`、`--add-issue` 加 `--roadmap`，自動在 ROADMAP 開對應項目；`--supersedes ADR-NNN` 時列出受影響的 ROADMAP 項目。
- **R4.6（B12、B27）**：`system` 級附 `docs/architecture/GLOSSARY.md`；`session-closeout` 比對對話中的通用規則與 TEMPLATE_FEEDBACK，沒有對應編號的列出來。
- **R4.7（A2）**：新增 `docs/plans/_PLAN_TEMPLATE.md` 與 `multi-role-plan` skill：動工前每個角色列「要求／驗收條件／不做什麼」，最後一節記角色衝突由使用者決定。角色數依這次工作的 `scope`（R0.7）：`feature` 不要求、`module` 3 個（PM、QA、資安）、`system` 11 個。
- **R4.8（A10）**：`legacy-migration` 加「整合或退役舊專案的移植清單」（程式、測試、fixtures、logger 名稱、編號前綴、三個入口、鎖與背景工作、設定、ADR／ISSUE 對照表）。

- **R4.9 習慣沉澱：收工時分類、跨專案定期整合（使用者 2026-12-14 決定加入；不安裝第三方 skill-forge）**：
  1. **收工時分類**：`session-closeout` 把這次對話中出現的每個使用者習慣、指示偏好與通用規則，分到下列一類並寫明出處（對話日期與摘要位置）：

     | 分類 | 去處 |
     |---|---|
     | 只適用本專案 | `docs/standards/PROJECT_RULES.md` |
     | 每個專案都要 | `docs/TEMPLATE_FEEDBACK.md` 總表（附編號與出處，照 B27） |
     | 能用程式檢查 | 在 ROADMAP 開 `R-NN`，之後寫成 hook 或 check（規則下沉，R8.4） |
     | 可重複的固定流程 | skill 草稿（見第 3 點） |
     | 和現有規則重複或衝突 | 列在收工報告，請使用者決定，不自行修改既有規則 |

  2. **分類是 CLI 加判斷**：`agentctl closeout` 先用程式比對（已有的規則編號、TEMPLATE_FEEDBACK 既有項目、關鍵字重複），只把新出現、需要判斷的項目交給模型分類；比對過的項目不再重複處理（呼應 R8.17）。
  3. **skill 只產生草稿，不自動啟用**：分類為「可重複的固定流程」時，用已安裝的官方 `anthropic-skills:skill-creator` 或 superpowers `writing-skills` 產生草稿，放在 `.agents/skill-drafts/<名稱>/`。這個資料夾不在 skill 載入路徑上，不建立 ADR-004 的軟連結，也不計入常駐內容。使用者同意後執行 `agentctl skill promote <名稱>`：先檢查有沒有可以併入的現有 skill（R8.16 第 1 點），再移到 `.agents/skills/`、登記 `catalog.json`、重新量測常駐大小（R8.15），超過上限就拒絕並說明。
  4. **不安裝第三方 skill**：產生與改進 skill 只用已安裝的官方 `skill-creator` 與 superpowers `writing-skills`。日後若要安裝第三方 skill，必須先完整讀過內容（含 `scripts/`），經使用者同意，並以 ADR 記錄來源與版本（E6 提示注入、E7 供應鏈）。
  5. **跨專案定期整合（不在每次收工做）**：母版新增 `python3 scripts/hub.py feedback-consolidate`：
     - 收集所有追蹤專案 TEMPLATE_FEEDBACK 總表中「待決定」的項目（沿用 `collect_feedback.py`，含 R1.6 的修正）；
     - 用程式合併重複項目（相同編號、相同出處、標題高度相似），產生一份整合清單到 `DATA_DIR/reports/feedback-consolidation-<日期>.md`，每項寫明來源專案與建議的去處（母版規範、選用模組、skill、不採用）；
     - 只把無法用程式判斷是否重複的項目交給模型比對；
     - 使用者在清單上決定後，由既有的 `hub.py` 回饋指令（`update_feedback_status`，需 `confirm`）回寫各專案的狀態，不由整合指令直接改。
     - 執行時機：使用者說「整理回饋」時，或 `agentctl status` 提示「待決定的回饋已超過 20 條」時。
  6. **防止越堆越多**：`docs lint` 對 TEMPLATE_FEEDBACK 檢查：總表每列都要有出處；同一專案「待決定」超過 30 條時提示執行整合；已整合或已採用的項目只保留一行總表與連結，詳細說明可移到 `docs/archive/`。

### 3.6 階段 5：網頁與 API 模組（只影響 `--with api`／`--with web`）

- **R5.1（C2、C3、C14）**：`entrypoints/composition.py` 單一組裝點；錯誤類型決定狀態碼、統一錯誤格式 `{"detail","code","hint"}`、500 不洩漏內部訊息；MCP `confirm` 統一回傳格式、給 Open WebUI 的精簡 OpenAPI、HEAD 另外註冊。
- **R5.2（C8、C9、C10、C12、C13、C15、G5、G6）**：併入既有 `db_pack`：冪等鍵中介層、SQLite 預設值（WAL、`busy_timeout`、外鍵、`UTCDateTime`）、還原只用 backup API 與回復演練、完整匯出匯入、偏好存伺服器、時間存 UTC、資料保留政策、加密異地備份（不得寫到 iCloud 路徑）。
- **R5.3（C5、C6）**：單一背景排程器與背景工作佇列範本（規劃與執行分開、啟動時救回卡住的工作、冷卻與重試上限）。
- **R5.4（D1、D2、D3、D4）**：`--with web` 預設嚴格 CSP（`script-src 'self'`、`style-src 'self'`），範本附 `data-on-*` 分派器與 `data-style`；禁用 `prompt/confirm/alert`；不可信內容顯示工具組（`escHtml`、`safeHttpUrl`、沙箱 iframe）。
- **R5.5（D5、D6、D7、D8、D9、D11、D14）**：`@ts-check` 與從 OpenAPI 產生型別；script 合併與版本快取；`apiFetch`、共用狀態元件、第一次使用畫面；無障礙基本要求；RWD 常見問題清單；檔案與資料夾選擇器範本；本機周邊服務預設關閉。
- **R5.6（E1、E2、E4、E14）**：請求大小上限中介層；空 Host 回 400 與遠端裝置 session；路徑安全工具；`ACCESS_MODE = open | token | login` 三種存取模式。
- **R5.7（A3、A6、A7、F5、F6、F9）**：原型關卡改為「使用者線框圖或 3～5 版 HTML 原型」並附 `mockups_gallery.html`；`scripts/ui_snapshots.py` 一次拍 3 種尺寸 × 2 種模式；路徑欄位一律用選的（附 `test_path_pickers.py`）；瀏覽器端到端範本（CSP 違規 0、主控台錯誤 0）；隔離驗收伺服器；外部服務假物件與契約測試。
- **R5.8（G3、G4）**：埠號被占用時列出占用程式；自動產生 `.claude/launch.json` 與 `.vscode/mcp.json`。
- **R5.9（B14，使用者決定：先寫基本版，後期再優化）**：把 `design-psychology-master` 的**通用部分**併進母版 `frontend-design` skill，成為「認知與版面審查」一節：
  1. 設計師與心理學家雙角色檢查清單（視覺焦點單一、間距一致、8pt 網格與 60-30-10 配色；畫面焦點不超過 3 個、沒有誘發焦慮的倒數或警報、動態不干擾閱讀、使用者可自訂）；
  2. 格式塔原則、認知負荷、情感設計三層的簡要說明與檢查方式；
  3. 去掉學習平台專屬的例子（學生、測驗、導讀），改成通用例子；
  4. 能自動檢查的項目（間距是否為 8 的倍數、對比度）併進現有 `taste_auditor.py`，不另外新增 `design_audit.py`，避免兩套標準。
  - 基本版只求可用，後續優化另開 ROADMAP 項目；來源專案保留原 skill，不受影響。

### 3.7 階段 6：規範文件與選用測試

- **R6.1（B17）**：新增規範檔，內容取自回饋同編號小節：`security/owasp_top10.md`（E8）、`security/day_one.md`（E11）、`security/prompt_injection.md`（E6）、`architecture/twelve_factor.md`（E9）、`architecture/access_modes.md`（E14）、`coding/crud.md`（C18）、`coding/patterns.md`（C19）、`coding/observability.md`（C17）、`coding/external_services.md`（C7）、`coding/browser_automation.md`（E13、E5）；擴充 `coding/principles.md` 的 Atomic 一節（C11）與 `coding/data_guard.md`（B4：Spike、Dry-run、只封存不刪除）。
- **R6.2**：新檔依 R8.1 的格式加入 `STANDARDS.md` 索引（名稱、觸發條件、路徑、負責的檢查），需要依資料夾載入的加進 `[context.paths]`（R8.8）；`AGENTS.md` 不另外列出；`compliance-scanner` 對 `system` 級檢查 `ARCHITECTURE.md` 有沒有填 OWASP 與 Twelve-Factor 對照。
- **R6.3（C4）**：技術債上限只減不增（Mixin、`except Exception`、未型別提示的數量記在 `project.toml`，只能往下調）。檔案行數上限**維持現行** `max_file_lines = 500`、`hard_max_file_lines = 800`，不採用回饋建議的 450 行（使用者決定，2026-12-14）。
- **R6.4（A4、F10）**：`[testing.optional]` 開關：`crud`、`load`（Locust／k6，只對隔離伺服器）、`security`（Bandit、Semgrep、ZAP baseline）、`a11y`（axe）、`visual`（截圖比對）；由 `agentctl check --extra` 執行，不進每次 CI。附測試工具總覽。
- **R6.5（A5）**：和 AI 對話的方法寫進 `MULTI_AGENT_COLLABORATION.md`，當參考，不做成強制規則。

### 3.8 選用模組（預設關閉，之後有需要再做）

- **R7.1**：D10（PWA 與離線）、D12（版面參考線與拖拉微調）、D13（平板與 Apple Pencil）、D15（靜態 Demo 與 GitHub Pages）、G2（macOS App 與開機啟動）、A8（報告與簡報範本）列為選用模組，本規格只登記、不實作；各自之後另開規格。

### 3.9 不做 (Out of scope)

- **B20**：不改用 Gherkin 檔與 Cucumber（回饋本身的結論），維持「規格內 Given/When/Then＋`@spec` 標註＋`spec_trace`」。
- **G7**：BART 專案遷移與 GAS 網頁範本補強是另一個專案的工作，另開規格。
- 不直接把來源專案的程式整包複製進母版；每條都要改寫成母版的 pack 或框架腳本，並補母版自己的測試。
- 不在本規格內修改任何子專案；子專案經 `agentctl update` 取得新框架。

## 4. 介面 / API

| 介面 | 變更 | 階段 |
|---|---|---|
| `.agents/project.toml` | 新增 `[project] scale`、`[testing.optional]`、`[quality]` 技術債上限 | 0、3、6 |
| `new_project` | 新增 `--scale feature\|module\|system`；結束時印出完成定義 | 3 |
| `agentctl scale show\|set` | 新指令：查看與調整分級；升級補範本並記錄基準（R0.5），降級須 `--reason`（R0.6） | 3 |
| `[project] visibility` | `private`／`public`；公開 repo 規則依此啟用，`doctor` 比對 GitHub 實際可見度 | 2 |
| `agentctl docs check` | 新指令：文件聯動檢查，併入 `check` 與 `closeout` | 4 |
| `agentctl check --extra` | 執行 `[testing.optional]` 開啟的測試 | 6 |
| `agentctl finish` | 依 `scale` 檢查完成定義 11 類 | 3 |
| `agentctl task create --scope` | 工作規模 `feature\|module\|system`，寫進任務卡；規格範本開頭加「工作規模」欄（R0.7） | 0 |
| `agentctl task defer\|wait-user` | 新狀態 `deferred`、`waiting_user`（沿用來源專案 `agent_task.py` 的子指令名稱，若不同以來源為準） | 0 |
| pre-push hook | 掃描要推出去的 commit 內容 | 2 |
| `adr-issue-tracker` | 新增 `--roadmap`、`--supersedes` | 4 |
| MCP `create_project` | 新增 `scale` 參數（預設 `system`） | 3 |
| `agentctl docs lint` | 新指令：規範體檢（確定性檢查進 `check`；`--semantic` 產生語意建議報告） | 1 |
| `agentctl docs show <編號>` | 新指令：只印出指定的一節（SPEC 的 R／S、ADR、ISSUE、回饋編號） | 1 |
| `agentctl context report` | 新指令：列出常駐內容與各規範模組的大小 | 1 |
| `AGENTS.md` §4「依任務載入」表 | 移除，改由 skill 觸發條件載入（R8.16） | 1 |
| 各 skill 的 CLI（`agentctl <子指令>`、`scripts/`） | 失敗輸出含規則編號、位置、修正方式、下一步指令；支援 `--json` 與 `--dry-run`（R8.17） | 1 |
| `agentctl check --changed` | 只檢查 git diff 涉及的檔案（R8.18） | 1 |
| `agentctl check --no-cache` | 強制重跑，不沿用測試結果快取（R8.25） | 1 |
| `agentctl status --brief` | ≤ 20 行的開工狀態；`sync` 設定 hook 自動執行（R8.23） | 1 |
| `agentctl docs stats` | 各規則被擋下的次數（R8.26） | 1 |
| `agentctl sync --prune` | 列出（`--dry-run`）並經確認後刪除不再支援的入口檔（R8.27） | 1 |
| `agentctl closeout`（擴充） | 收工時把習慣分成五類並寫到對應去處（R4.9） | 4 |
| `agentctl skill promote <名稱>` | 經使用者同意後，把 `.agents/skill-drafts/` 的草稿啟用為正式 skill，並重新量測常駐大小（R4.9） | 4 |
| `hub.py feedback-consolidate` | 收集所有專案待決定的回饋、合併重複項目，產生整合清單（R4.9） | 4 |
| `agentctl help` | 使用者口語 → 指令對照表（自 `AGENTS.md` §1 移出） | 1 |
| `.agents/project.toml` `[context]`、`[context.paths]` | 常駐內容大小上限；路徑樣式對應規範模組 | 1 |

錯誤情況：

- `scale` 值不合法：`agentctl` 回報可用值並以非零結束碼結束，不自行改成預設值。
- pre-push 掃描發現疑似秘密：擋下推送，列出 commit、檔案、行號與命中的規則名稱，不在輸出中印出秘密原文。

## 5. 驗收標準 (BDD Given / When / Then)

- **S1（分級：小專案不變重）**：
  - **Given** 用 `new_project --scale feature` 建立的新專案
  - **When** 執行 `agentctl check` 與 `agentctl scan`
  - **Then** 不要求 ROADMAP、SPEC、多角色計畫、OWASP 對照；只檢查 DATA_DIR、ISSUE、測試與資安底線，且全部通過
- **S2（分級：沒寫 scale 的既有專案）**：
  - **Given** 一個 `project.toml` 沒有 `scale` 的既有專案，原本 `agentctl check` 全部通過
  - **When** 執行 `agentctl update` 後再跑 `agentctl check`
  - **Then** `project.toml` 寫入 `scale = "system"` 並記錄基準；原本通過的檢查依然通過，更新前就存在的文件缺漏只顯示為建議
- **S3（分級：不合法的值）**：
  - **Given** `project.toml` 寫了 `scale = "huge"`
  - **When** 執行任何 `agentctl` 子指令
  - **Then** 回報可用值 `feature|module|system` 並以非零結束碼結束
- **S4（框架修正：任務卡新狀態）**：
  - **Given** 一張 `in_progress` 的任務卡
  - **When** 執行 `agentctl task defer TASK-NNN` 再執行 `agentctl finish`
  - **Then** 卡片狀態為 `deferred`，`finish` 將它列為「使用者暫停」而不是未完成錯誤
- **S5（框架修正：發版同步 uv.lock）**：
  - **Given** 一個有 `uv.lock` 的專案，CHANGELOG 有 Unreleased 內容
  - **When** 執行 `agentctl finish --tag`
  - **Then** `pyproject.toml` 與 `uv.lock` 中本專案的版本一致，`uv sync --locked` 成功
- **S6（框架修正：刪除註解不誤判）**：
  - **Given** 一個 CSS 檔刪掉一條 `#header {}` 規則，以及一個 Python 檔把函式連同註解搬到新檔
  - **When** 執行 `code-review-guard`
  - **Then** 兩者都不回報「刪除註解」
- **S7（資安：推送前擋下秘密）**：
  - **Given** 要推送的第二個 commit 新增了一行含 `sk-` 開頭金鑰的程式，第三個 commit 又刪掉它
  - **When** 執行 `git push`
  - **Then** pre-push 擋下推送，指出第二個 commit 的檔案與行號，輸出中不出現金鑰原文
- **S8（資安：程式中寫死帳密）**：
  - **Given** `services/` 裡有 `password = "abc123"` 作為預設值
  - **When** 執行 `code-review-guard`
  - **Then** 回報 CRITICAL，commit 被擋下
- **S9（資安：測試隔離）**：
  - **Given** 新專案的測試嘗試讀寫 DATA_DIR 並連線到外部網址
  - **When** 執行預設測試指令
  - **Then** DATA_DIR 指向暫存目錄、真正的 `.env` 未被讀取、外部連線被擋下並使測試失敗
- **S10（完成定義）**：
  - **Given** 一個 `system` 級專案缺少 `update.sh` 與 `SECURITY.md`
  - **When** 執行 `agentctl finish`
  - **Then** 列出這兩項為未完成並以非零結束碼結束；同一狀況在 `feature` 級專案不列為錯誤
- **S11（文件聯動：斷鏈）**：
  - **Given** 一份 ADR 引用了不存在的 `ISSUE-099`
  - **When** 執行 `agentctl docs check`
  - **Then** 列為「必須修」，`closeout` 拒絕執行直到修正
- **S12（文件聯動：缺反向連結）**：
  - **Given** ADR-007 寫明起因是 ISSUE-003，但 ISSUE-003 沒有提到 ADR-007
  - **When** 執行 `agentctl docs check`
  - **Then** 列為「建議補」（`module`）或「必須修」（`system`）
- **S13（規格追蹤）**：
  - **Given** SPEC-NNN 有場景 S1、S2，測試只標註了 `@spec SPEC-NNN S1`
  - **When** `module` 級專案的 CI 執行 `spec_trace.py`
  - **Then** 回報 S2 沒有測試並使 CI 失敗；S2 標為 `[Superseded by ADR-NNN]` 時不回報
- **S14（網頁模組：嚴格 CSP）**：
  - **Given** 用 `--with api --with web` 建立的新專案
  - **When** 執行範本內附的瀏覽器端到端測試
  - **Then** 回應標頭含 `script-src 'self'` 與 `style-src 'self'`，CSP 違規數與主控台錯誤數皆為 0
- **S15（選用測試）**：
  - **Given** `[testing.optional]` 只開啟 `security`
  - **When** 執行 `agentctl check --extra`
  - **Then** 只執行 Bandit 與 Semgrep；一般 `agentctl check` 不執行它們，耗時不增加
- **S16（106 條都有結論）**：
  - **Given** 本規格全部階段完成
  - **When** 執行 `collect_feedback.py` 讀取來源專案的 TEMPLATE_FEEDBACK
  - **Then** 106 條沒有任何一條仍是「待決定」；每條是「已採用」「不採用」，或註明「選用模組／另案」及對應規格
- **S17（從 module 升級到 system 不卡關）**：
  - **Given** 一個 `module` 級專案，已有 5 份 ADR（其中 2 份缺少反向連結），沒有 `SECURITY.md`
  - **When** 執行 `agentctl scale set system` 並確認
  - **Then** 補上 `SECURITY.md` 等範本、不覆蓋任何既有檔案；ROADMAP 新增對應的 `R-NN`；那 2 份舊 ADR 的缺漏只列為「建議補」，`closeout` 不被擋下；升級後新寫的 ADR 若缺反向連結則列為「必須修」
- **S18（推送掃描：沒裝 gitleaks）**：
  - **Given** 電腦上沒有安裝 gitleaks，要推送的 commit 含 `ghp_` 開頭的 token
  - **When** 執行 `git push`
  - **Then** pre-push 用備用規則擋下推送，並提示執行 `brew bundle` 安裝 gitleaks
- **S19（從 system 降級到 module）**：
  - **Given** 一個 `system` 級的私人 repo，有 `SECURITY.md` 與 `GLOSSARY.md`
  - **When** 執行 `agentctl scale set module`（沒有 `--reason`），再執行 `agentctl scale set module --reason "改為個人使用"`
  - **Then** 第一次因缺少原因而拒絕；第二次成功，所有檔案保留，`GLOSSARY.md` 開頭加上「最後一次由 system 級檢查」日期，CHANGELOG 記錄原因，資安底線檢查照常執行
- **S20（公開 repo 降級後仍受保護）**：
  - **Given** 一個 `visibility = "public"` 的 `system` 級專案
  - **When** 降級到 `module` 後，新增一個含真實 email 的測試 fixture 並推送
  - **Then** 公開 repo 規則仍然生效，推送被擋下
- **S21（設計審查基本版）**：
  - **Given** 一個 CSS 檔使用 `margin: 13px` 且文字對比度 3:1
  - **When** 執行 `frontend-design` 的審查（`taste_auditor.py`）
  - **Then** 兩項都被列出，並附對應的設計規則說明
- **S22（直接從 system 降到 feature）**：
  - **Given** 一個 `system` 級、有 `v1.0.0` 標籤的私人 repo
  - **When** 執行 `agentctl scale set feature --reason "只剩自己用"`
  - **Then** dry-run 同時列出 system→module 與 module→feature 的影響；完成後所有檔案保留，`ARCHITECTURE.md`、`SPECS.md`、ROADMAP 開頭加上過時提醒，`scale-history.json` 新增一筆；因為有版本標籤，`update.sh` 與資料遷移檢查仍然生效
- **S23（feature 級刪除測試）**：
  - **Given** 一個 `feature` 級專案
  - **When** commit 刪除一個測試檔，訊息沒有寫原因與 `Refs`
  - **Then** pre-commit 擋下
- **S24（降級時有進行中的任務）**：
  - **Given** 一個 `system` 級專案有一張 `in_progress` 任務卡，驗收要求 11 角色計畫
  - **When** 降級到 `module`
  - **Then** dry-run 列出這張卡；降級後 `finish` 仍依建立當時的 `system` 級檢查這張卡
- **S25（工作規模：小改動走輕流程）**：
  - **Given** 一個 `system` 專案，要修一個只在 `services/` 單一模組內的 bug
  - **When** 執行 `agentctl task create "修正日期顯示" --scope feature`，修完後執行 `agentctl check`
  - **Then** 不要求規格與多角色計畫；要求有先失敗再通過的測試與 ISSUE；資安與文件聯動等專案底線照常檢查
- **S26（工作規模：低報被抓到）**：
  - **Given** 一張 `scope = feature` 的任務卡
  - **When** 實際改動修改了 HTTP 路由的參數與資料庫模型
  - **Then** `check` 要求把 `scope` 改為 `module` 或寫明理由
- **S27（工作規模超過專案規模）**：
  - **Given** 一個 `feature` 專案
  - **When** 建立 `--scope system` 的任務卡
  - **Then** 卡片建立成功，並提示可能需要 `agentctl scale set`，附上 dry-run 結果
- **S28（常駐內容縮小）**：
  - **Given** 階段 1 完成的母版
  - **When** 執行 `agentctl context report`
  - **Then** `AGENTS.md` ≤ 4,000 字、交接看板＋最近一次交接 ≤ 40 行，且重構前後的數字都有紀錄；常駐檔案中沒有時間、commit 編號等會變動的內容
- **S29（同一規則定義兩次）**：
  - **Given** `RULE-CODE-001` 同時完整寫在 `coding/principles.md` 和某個 `SKILL.md`
  - **When** 執行 `agentctl docs lint`
  - **Then** 回報錯誤，指出兩個位置，`check` 不通過
- **S30（標註的檢查不存在）**：
  - **Given** 一條規則標註 `[檢查：review_guard:no_such_rule]`
  - **When** 執行 `agentctl docs lint`
  - **Then** 回報檢查名稱不存在
- **S31（舊大檔拆除）**：
  - **Given** `CODING_PRINCIPLES.md` 的規則已拆進 `coding/` 模組
  - **When** 刪除舊檔並執行 `agentctl docs check` 與 `docs lint`
  - **Then** 沒有任何連結指向已刪除的檔案，每條規則只在一個模組有完整內容
- **S32（依資料夾載入）**：
  - **Given** `[context.paths]` 設定 `"src/**/entrypoints/http/**" = ["web/fastapi_mcp.md"]`
  - **When** 執行 `agentctl sync`
  - **Then** 產生 Claude Code 子資料夾的 `CLAUDE.md` 與 Antigravity 對應的規則或入口檔對照；`STANDARDS.md` 索引列出這組對應
- **S33（工具錯誤訊息帶規則編號）**：
  - **Given** 一個違反分層規則的 import
  - **When** 執行 `code-review-guard`
  - **Then** 錯誤訊息包含規則編號與修正方式
- **S34（成功時輸出精簡）**：
  - **Given** 全部檢查都會通過的專案
  - **When** 執行 `agentctl check`（不加 `--verbose`）
  - **Then** 每項檢查只印一行摘要
- **S35（語意體檢只給建議）**：
  - **Given** 兩份規範對同一情境寫了相反的要求
  - **When** 執行 `agentctl docs lint --semantic`
  - **Then** 在 `DATA_DIR/reports/` 產生建議報告，列出兩處位置；不修改任何文件
- **S36（依任務的規範由 skill 載入）**：
  - **Given** 階段 1 完成的母版，`web/fastapi_mcp.md` 已放進某個 skill 的 `references/`
  - **When** 執行 `agentctl docs lint` 與 `agentctl sync`
  - **Then** `AGENTS.md` 沒有 §4 依任務載入表；每份「依任務」規範都被某個 `SKILL.md` 引用；Claude Code 與 Antigravity 讀到的是同一份 skill；常駐大小沒有超過 `[context]` 上限
- **S37（依任務規範沒有 skill 引用）**：
  - **Given** 一份分類為「依任務」的規範，沒有任何 `SKILL.md` 引用，也不在對照中
  - **When** 執行 `agentctl docs lint`
  - **Then** 回報這份規範無法被載入
- **S38（skill 的 CLI 輸出可直接照做）**：
  - **Given** 一個違反分層規則的專案
  - **When** 執行 `agentctl check --json`
  - **Then** 每個問題都有規則編號、檔案與行號、修正方式、下一步指令欄位；Agent 不必讀規範檔就能修正
- **S39（SKILL.md 引用不存在的指令）**：
  - **Given** 某個 `SKILL.md` 寫了 `agentctl no-such-command`
  - **When** 執行 `agentctl docs lint`
  - **Then** 回報指令不存在
- **S40（只檢查改到的部分）**：
  - **Given** 只修改了 `services/a.py` 的專案，`services/b.py` 有一個既有的違規
  - **When** 執行 `agentctl check --changed`，再執行 `git commit`
  - **Then** `--changed` 只檢查 `a.py` 與它的測試；commit 時 pre-commit 跑完整檢查並抓到 `b.py` 的違規
- **S41（鷹架產生三入口）**：
  - **Given** 一個 `--with api` 專案
  - **When** 用產生指令新增一個資源
  - **Then** HTTP 路由、MCP 工具（含 `confirm`）、網頁呼叫、測試骨架一次產生，且產生後 `agentctl check` 通過
- **S42（以失敗測試為依據）**：
  - **Given** SPEC-NNN 有 3 個場景，其中 1 個尚未通過
  - **When** 執行 `spec_trace`
  - **Then** 只列出未通過的場景編號與失敗測試輸出，並附 `agentctl docs show SPEC-NNN Sx` 指令
- **S43（開工精簡狀態）**：
  - **Given** 執行過 `agentctl sync` 的專案
  - **When** 在支援 SessionStart hook 的工具開新對話
  - **Then** 自動帶入 `agentctl status --brief` 的輸出（≤ 20 行）；使用者家目錄的全域設定沒有被修改
- **S44（測試快取只在開發途中使用）**：
  - **Given** 上次 `agentctl check` 全部通過，之後沒有任何程式變更
  - **When** 再執行 `agentctl check`，接著執行 `git commit`
  - **Then** `check` 標示「沿用快取」；pre-commit 不使用快取，完整重跑
- **S45（測試快取失效）**：
  - **Given** 上次通過後修改了一行受測程式
  - **When** 執行 `agentctl check`
  - **Then** 重新執行測試，不沿用快取
- **S46（規則命中紀錄）**：
  - **Given** pre-commit 擋下一次 `RULE-CODE-001` 違規
  - **When** 執行 `agentctl docs stats`
  - **Then** `RULE-CODE-001` 的次數加一；`rule-hits.jsonl` 只有規則編號與時間，沒有程式內容
- **S47（不准刪人工規則）**：
  - **Given** 一條標 `[人工]` 的規則，`docs stats` 顯示從沒被違反
  - **When** 有人把它的文字縮成一行或刪除
  - **Then** `docs lint` 回報 `[人工]` 規則的內容不得因沒有命中紀錄而精簡
- **S48（只產生兩個工具的入口檔）**：
  - **Given** 一個新建立的專案
  - **When** 執行 `agentctl sync`
  - **Then** 只產生 `CLAUDE.md` 與 `GEMINI.md`，沒有 `.github/copilot-instructions.md`、`.cursor/`、`.windsurf/`
- **S49（舊入口檔不自動刪除）**：
  - **Given** 一個已有 `.cursor/rules/` 與 `.github/workflows/` 的既有專案
  - **When** 執行 `agentctl sync --prune --dry-run`
  - **Then** 只列出 `.cursor/rules/` 等不再支援的入口檔，不刪除任何檔案，也不列出 `.github/workflows/`
- **S50（收工時分類習慣）**：
  - **Given** 一次對話中，使用者說了「這個專案的報表都放 reports/」與「以後每個專案推送前都要先列出 commit」
  - **When** 執行 `agentctl closeout`
  - **Then** 前者寫進 `PROJECT_RULES.md`，後者寫進 `TEMPLATE_FEEDBACK.md` 總表，兩者都附對話日期與摘要位置
- **S51（skill 只產生草稿）**：
  - **Given** 收工時有一個習慣被分類為「可重複的固定流程」
  - **When** 收工完成
  - **Then** 草稿出現在 `.agents/skill-drafts/<名稱>/`；`.agents/skills/`、`catalog.json` 與 `~/.claude/skills` 都沒有新增項目；`context report` 的常駐大小不變
- **S52（啟用 skill 超過常駐上限）**：
  - **Given** 一份 skill 草稿，啟用後常駐大小會超過 `[context]` 上限
  - **When** 執行 `agentctl skill promote <名稱>`
  - **Then** 拒絕啟用，列出目前大小、上限，以及可以併入的現有 skill
- **S53（跨專案整合重複回饋）**：
  - **Given** 兩個追蹤專案各有一條出處相同、標題相似的待決定回饋
  - **When** 執行 `hub.py feedback-consolidate`
  - **Then** 整合清單中合併成一項並列出兩個來源專案；兩個專案的 TEMPLATE_FEEDBACK 都沒有被修改

## 6. 回饋編號對照（每條只出現一次）

- **階段 1（精簡規則與載入方式）**：沒有對應的回饋編號；來源是 2026-12-14 對話中的全面掃描結果與使用者提供的搜尋建議。
- **階段 0**：B6、B7、B8、B9、B15、B16、B26
- **階段 2**：C1、C16、E3、E7、E10、E11、E12、E15、E16、F1
- **階段 3**：A1、A9、A11、A12、B5、B11、B13、B18、B21、B22、F2、F3、F4、F7、F8、G1
- **階段 4**：A2、A10、B1、B2、B3、B10、B12、B19、B23、B24、B25、B27
- **階段 5**：A3、A6、A7、B14、C2、C3、C5、C6、C8、C9、C10、C12、C13、C14、C15、D1、D2、D3、D4、D5、D6、D7、D8、D9、D11、D14、E1、E2、E4、E14、F5、F6、F9、G3、G4、G5、G6
- **階段 6**：A4、A5、B4、B17、C4、C7、C11、C17、C18、C19、E5、E6、E8、E9、E13、F10
- **選用模組（只登記）**：A8、D10、D12、D13、D15、G2
- **不做／另案**：B20（不採用）、G7（另案）

## 7. 決定紀錄與未決問題

### 已決定（使用者，2026-12-14）

- **C4 檔案行數上限**：維持 `max_file_lines = 500`、`hard_max_file_lines = 800`（見 R6.3）。
- **R2.1 秘密掃描工具**：有現成工具就用現成工具 → 採用 `gitleaks`，經 `Brewfile` 安裝（見 R2.1）。
- **階段順序**：全部依序推進：階段 0 → 1 → 2 → 3 → 4 → 5 → 6，前一階段的驗收場景全部通過才開始下一階段；選用模組（3.8）不在本規格內實作。

- **B14 `design-psychology-master`**：先寫基本版，後期繼續優化 → 通用部分併進 `frontend-design`（見 R5.9）。
- **名稱**：專案規模改名為 `scale`，值為 `feature`／`module`／`system`；另加工作規模 `scope`，用同一組值（見 3.0、R0.7）。
- **習慣沉澱**：不安裝第三方 skill-forge；收工時把習慣分成五類寫到對應去處，skill 只產生草稿、經同意才啟用；跨專案回饋由 `hub.py feedback-consolidate` 定期整合（見 R4.9）。
- **支援的 Agent 工具**：只支援 Claude Code 與 Antigravity，其他工具的入口檔不再產生，既有檔案經確認才刪除（見 R8.27、ADR-007）。
- **更省 token 的工作方式**：只檢查改到的部分、鷹架產生、以失敗測試為依據、先搜尋再讀檔、依工作規模選模型、開工自動帶入精簡狀態、報告寫進檔案、測試快取、依命中數據精簡規則，全部加入（見 R8.18～R8.26）。
- **skill 包成 CLI 使用**：固定步驟寫成指令，`SKILL.md` 只寫何時用、執行什麼、怎麼讀結果（見 R8.17）。
- **依任務的規範改寫成 skill**：優先併入現有 skill，找不到才新增；Claude Code 與 Antigravity 共用同一組 skill（見 R8.16）。
- **新增階段 1「精簡規則與載入方式」**：排在階段 0 之後、資安底線之前，原本的階段 1～5 依序改為 2～6（見 3.2）。
- **預設級別**：`system`（新專案與沒寫級別的既有專案皆同，見 R0.1、S2）。
- **降級**：允許逐級與跨級降級到 `feature`；保護既有承諾的檢查依事實啟用、不受級別影響（見 R0.6、R2.8、S19～S24）。

### 實作時的調整（階段 1，2026-12-14）

- **R8.16**：規範檔仍集中在 `docs/standards/`（由框架同步到各專案，是唯一來源），skill 的 `SKILL.md` 以路徑引用並寫明何時讀；沒有把檔案搬進各 skill 的 `references/`，避免專案沒裝某個 skill 時規範跟著消失。`STANDARDS.md` 索引的「由誰載入」欄寫 skill 名稱，該 skill 沒安裝的專案不檢查這份規範。
- **R8.18、S40**：pre-commit 原本就只檢查已暫存的檔案（避免受其他並行修改干擾），所以「完整檢查」由 `agentctl check`（不加 `--changed`）、`finish` 與 CI 負責。
- **R8.25、S44**：`agentctl check` 預設不跑測試（母版自己的測試會呼叫 `check`，避免遞迴）；加 `--tests` 才跑 `[commands] test` 並使用快取。
- **R8.11**：舊交接紀錄移到既有的 `.agents/handoff/ARCHIVE.md`，`LATEST.md` 只保留最近 3 筆。
- **RULE-CORE-016**：沿用現行兩級（TDD／SDD→BDD→TDD），改成三級工作規模留到階段 3（R0.7、R3.1）。

### 實作時的調整（階段 2，2026-12-14）

- **R2.1、R2.8 email 的處理**：電話、身分證字號、秘密一律擋下；email 在私人 repo 只警告、公開 repo 擋下（`pyproject.toml` 的作者 email 等在私人 repo 是常見的正當內容）。身分證字號會驗證檢查碼，降低誤判。
- **R2.1 gitleaks 設定**：基本規則放在框架檔 `.agents/lib/gitleaks-base.toml`（隨 `agentctl update` 更新）；專案根目錄的 `.gitleaks.toml` 只用 `[extend] path` 繼承，專案自己的規則和例外寫在這裡，更新時不會被覆蓋。`agentctl doctor --fix` 會替既有專案補建。
- **R2.5 範圍**：「設定載入函式」分成兩種：讀 `.env` 的函式只能在 config 層；`load_config()` 可在 config 與 entrypoints（組裝入口）呼叫，services 以下以參數接收 `AppConfig`。各層自己組 `data_dir / "x"` 列為 IMPORTANT（建議改成 `AppConfig` 屬性），不擋 commit。
- **R2.6 嚴重度**：只有 `pass` 的 except 是 CRITICAL；有處理但沒記 log 也沒 raise 的是 IMPORTANT。母版既有的 17 處已全部補上 log。
- **R2.4 母版自己的測試守衛**：母版的 `tests/__init__.py` 只擋外部連線，不輸出 `DATA_DIR`、`APP_SKIP_DOTENV` 等環境變數，否則子程序裡產生的新專案會繼承它們、行為和真實新專案不同。
- **R2.7、R2.8 與規模**：專案規模（R0.1）在階段 3 才落地，所以 CI 加固與 `SECURITY.md` 目前對所有新專案都產生（預設規模本來就是 `system`）；階段 3 再依規模調整 CI 加固。公開 repo 規則依 `visibility` 啟用，已與規模無關。對既有專案，CI 加固與測試守衛先列為警告（WARN），等 `agentctl update` 後補上，避免更新後立刻無法 commit。
- **母版本身**：GitHub 上是公開 repo，已設 `visibility = "public"` 並補上 `SECURITY.md`。

### 實作時的調整（階段 3，2026-12-15）

- **R0.2 補齊**：`agentctl scale set <目前級別>` 在缺少範本檔時等於「補齊」（同升級的步驟：補檔、開 ROADMAP、記錄基準），讓預設 `system` 但檔案不齊的專案（含母版自己）不必先降級再升級。
- **R0.3 `code-review-guard`**：程式品質與資安規則（註解、帳密、設定層、例外處理）不分規模；隨規模變動的是分層方向——`feature` 級的分層違規由 `build_graph` 列為警告，`module` 以上才擋下。`scan` 把規模要求的檔案併入「核心鐵律」。
- **R0.5、S17 的文件聯動部分**：基準（`.agents/scale-baseline.json`）與 `scale.is_pre_baseline()` 已實作；「舊 ADR 缺反向連結只列建議」由階段 4 的 `agentctl docs check`（R4.4）使用這個基準判斷。
- **R0.6 第 6 點、S24**：降級時把進行中的任務卡記在 `scale-history.json`；在下一次發版（新的 `v*` 標籤）之前，`finish` 依這些卡片建立時的級別檢查完成定義。
- **S23**：只有 git 的 `commit-msg` hook 看得到 commit 訊息，所以「刪測試檔要寫 `Reason:` 與 `Refs:`」放在 `.agents/hooks/commit-msg`，不是 pre-commit；`agentctl commit --reason ... --refs ...` 會寫好這兩行。新增規則 RULE-TEST-022。
- **R3.2 完成定義**：能自動檢查的項目（DATA_DIR、測試、資安、`update.sh`、CI、規格索引、`SECURITY.md`、名詞表、ROADMAP 核心項目、功能盤點）由 `.agents/lib/dod.py` 檢查；三個入口、第一次使用、給別人用、介面、可觀察性、發版說明列為使用者勾選清單。
- **R3.3 `update.sh`**：`module` 級以上產生；已有 `v*` 標籤時不論規模都必須存在。預設切到最新版本標籤；開發中的 repo 用 `--branch`（`git pull --ff-only`）；`--dry-run` 只列步驟。
- **R3.4**：CI 拆成平行的 `check` 與 `tests` 兩個 job，`[commands] e2e` 有設定時再加 `e2e` job（瀏覽器端到端測試由階段 5 提供）；覆蓋率用 `uv run --with coverage`（不新增依賴），`[testing] coverage_min` 預設 0（只回報），由專案逐步調高；快速測試組是 `[commands] test_quick`，用 `agentctl check --tests --quick` 執行，未設定時跑改到的檔案相關的測試；README 數字用 `<!-- fact:名稱 -->` 標記，由 `check` 的 `readme facts` 關卡比對。
- **R3.5**：`agentctl inventory` 產生 `docs/architecture/FEATURES.md`，`system` 級的 `finish` 要求它是最新的（發版前功能檢討）；`agentctl release` 預設只預覽，`--yes` 需要使用者同意且 tag 已在 GitHub 上。
- **R3.6**：新增 RULE-COLLAB-011～016；「手工」在階段 1 已加入 `agentctl help` 的收工說法；MCP 伺服器以 `.agents/mcp_config.json`（Antigravity）為唯一來源，`agentctl sync` 產生 Claude Code 的 `.mcp.json`；`doctor` 比對已登記專案的 DATA_DIR、憑證資料夾與 HTTP 埠號。
- **發現並修正的問題**：安裝 gitleaks 後，新專案的 `.agents/framework.lock` 雜湊被誤判成金鑰，第一次推送就被擋下（ISSUE-007）；用系統內建的 Python 3.9 執行 pre-push 時，簡易 TOML 解析器讀不懂 `[[help.intents]]`（已支援 arrays of tables）。

### 實作時的調整（階段 4，2026-12-15）

- **R4.1 場景格式**：`spec_trace.py` 同時接受 `S1` 與舊格式「場景 1」；只要求狀態為 `Implemented` 的規格（`--spec` 可指定其他），母版的 SPEC-001、SPEC-002 已補上 `@spec` 標註。檢查放進 `agentctl check` 的「spec trace」關卡（CI 執行 `check`，所以 CI 也會擋），新增規則 RULE-TEST-023。
- **R4.4 判斷方式**：寫在行內程式碼或程式碼區塊裡的編號（例如 `ISSUE-099`）視為範例，不算引用；基準前的文件只列建議，但**新文件**引用舊文件而缺反向連結時仍是「必須修」（S17）。新增規則 RULE-DOCS-010；`project-auditor` 與 `finish` 也會執行。母版既有的 9 個缺反向連結已補上。
- **R4.6 編號**：新加入 TEMPLATE_FEEDBACK 的回饋自動編號 `TF-NNN`；既有的列不改號。
- **R4.7 角色**：`system` 的 11 個角色是 PM、架構、後端、前端、UX、QA、資安、DevOps、資料、文件、維運。計畫範本放在 `multi-role-plan` skill，新專案另有一份可修改的 `docs/plans/_PLAN_TEMPLATE.md`。
- **R4.9 分類方式**：由 Agent 判斷類別、以 `closeout --habit 類別:內容` 傳入（可重複）；程式負責比對既有內容與規則編號、寫入去處並附出處。啟用的 skill 在 `catalog.json` 標 `tier: project`；因為 `catalog.json` 是框架檔，之後 `agentctl update` 會把它列為需要手動合併的衝突。
- **S41（鷹架產生三入口）移到階段 5**：一次產生 HTTP、MCP、網頁三個入口需要階段 5 的單一組裝點（R5.1），在那裡實作與測試。
- **S42**：`spec_trace.py --failing` 執行測試，只列出失敗測試對應的場景、失敗輸出與 `agentctl docs show` 指令（R8.20）。
- **發現並修正的問題**：`scale_templates` 的 ROADMAP、GLOSSARY 引用了母版自己的 SPEC-003、ADR-006，新專案一建立 `docs check` 就失敗（由 S17 測試發現）；新專案 AGENTS.md 的 ADR-007 改寫為「母版的 ADR-007」。

### 實作時的調整（階段 5，2026-12-15）

- **R5.1 組裝點與既有程式**：沒有重寫 `create_app()`，而是讓它呼叫 `install_platform(app, Container(...))`（錯誤格式、資安中介層、資源路由、HEAD、`/openapi.tools.json`）；`http/server.py`、MCP stdio 與資源模組都從 `composition.compose()` 取得 `Container`。新增資源由 `entrypoints/resources.py` 的 `RESOURCE_NAMES` 登記，`agentctl resource new` 會自動加入。
- **R5.1 HEAD**：這版 FastAPI 會延後展開被 include 的 router，逐條註冊 HEAD 路由抓不到它們，所以改用 ASGI 中介層：HEAD 依 GET 處理但不送內容。
- **R5.2 加密與 iCloud**：異地副本用系統的 `openssl`（AES-256、pbkdf2，密碼從標準輸入傳入，不出現在指令列與環境變數），不新增套件；`backup()` 與 `encrypt_offsite()` 拒絕 iCloud、Dropbox、Google Drive、OneDrive 資料夾。平台資料表放在第二個遷移 `0002`。
- **R5.3 排程器**：由 `http/server.py` 啟動（一個伺服器程序一個排程器），不放在 app 的 lifespan，讓測試可以直接呼叫 `tick()`。
- **R5.4、R5.5 前端**：`data-style` 透過 CSSOM 套用（CSP 允許）；ES modules 加上 `Cache-Control: no-cache` 重新驗證已經保證拿到最新檔案，所以不做 script 合併與檔名版本號；本機周邊服務以 `Permissions-Policy` 預設關閉；OpenAPI 型別由 `python -m <pkg>.entrypoints.gen_api_types` 按需產生 `web/api_types.js`（`--check` 比對是否過時）。
- **R5.6 遠端裝置 session**：HMAC 簽章的 cookie（金鑰是 `ACCESS_TOKEN`，有效 `SESSION_HOURS`）；這台電腦本身的請求不受 `ACCESS_MODE` 限制。
- **R5.7 瀏覽器測試**：Playwright 用 `uv run --with playwright` 取得，不加進專案依賴；瀏覽器要先 `playwright install chromium` 下載一次（CI 的 `e2e` job 會自動下載）。本次在母版這台電腦沒有下載 Chromium，改用 Claude 內建瀏覽器對產生的專案驗收：CSP 違規 0、主控台錯誤 0、偏好設定存在伺服器。假物件與契約測試先為資料庫專案提供（`tests/fakes.py`、`tests/test_contracts.py`）。
- **R5.8**：占用埠號時列出程式、`.vscode/mcp.json` 原本就有；新增 `.claude/launch.json`。
- **R5.9**：8pt 網格允許 4px 半格；審查工具在母版自己產生的頁面抓到深色模式按鈕對比只有 2.93:1，已改成每種模式各自的文字顏色。
- **S41**：在階段 5 完成（`agentctl resource new <名稱>`），產生後專案的 ruff、mypy、測試與 `agentctl check` 全部通過（`TEMPLATE_UV_TESTS=1` 的測試實際跑過一次）。
- **程式結構**：範本內容分成 `api_platform_templates`、`api_http_templates`、`db_platform_templates`、`db_storage_templates`、`db_runtime_templates`、`web_platform_templates` 等模組，每個都在 500 行以內；`AppConfig` 的附加欄位集中在 `settings_extras.py`，和 `.env.example` 用同一份定義。

### 實作時的調整（階段 6，2026-12-15）

- **R6.1 規範內容**：十份新規範檔依來源回饋的同編號小節改寫成有編號的規則（RULE-SEC-020～043、RULE-ARCH-020～034、RULE-CODE-035～037、050～096、RULE-DATA-006～008、RULE-TEST-030），各由一個 skill 載入並列入 `STANDARDS.md`；沒有需要依資料夾載入的檔案，所以 `[context.paths]` 沒有變動。
- **R6.1 只寫規範、工具另案**：C11 的共用寫檔工具、C17 的 activity 資料表／SSE／logs 查詢、E5／E13 的 Chrome 登入範本是較大的工具，已在母版 ROADMAP 開 R-04～R-06；母版總控台網頁套用嚴格 CSP 開 R-03（規格見 [SPEC-006](006-hub-strict-csp.md)）。
- **R6.2 對照表**：`ARCHITECTURE.md` 範本內建兩節，範本已做到的先填好，專案要決定的寫「待填」；`system` 級時 `agentctl scan` 列出待填的格子、`finish` 把它當成完成定義的一項；升級到 `system` 時缺少就補上（只加不改）。母版自己的對照已填。
- **R6.3 技術債**：計算 Mixin、籠統的 `except`、沒有型別提示的函式三種；上限寫在 `[quality.ceilings]`，新專案以產生當下的數量為起點；比上一個 commit 調高上限或超過上限都擋下，數量下降時提示調低。檔案行數上限依使用者決定維持 500／800，不採用回饋建議的 450。
- **R6.4 選用測試**：`security` 預設用 `uv run --with` 執行 Bandit 與 Semgrep（不加進專案依賴）；`crud`、`load`、`a11y`、`visual` 和專案內容有關，打開時要在 `[testing.optional.commands]` 寫指令，沒寫會提示。
- **S16**：§6 的 106 個編號各出現一次（測試檢查）。使用者 2026-12-15 同意後，已把結論寫進 gemini-notebook-study-studio 的 TEMPLATE_FEEDBACK 總表（98 條已採用、7 條已整合、1 條不採用，只改狀態欄）；`collect_feedback.py` 回報 0 條待決定。該專案的修改留給它自己 commit。

### 未決問題

（目前沒有未決問題。）

> 後續：[SPEC-004](004-release-safety-and-agent-efficiency.md) 處理 v3.7.x 發版發現的問題與 Agent 效率。

## 相關文件

- [SPEC-008](008-changelog-fragments.md)
