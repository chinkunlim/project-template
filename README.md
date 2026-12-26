# 01 project_template — 新專案母版（v3.6.0）

執行一個指令，就為新專案建立**統一的資料夾與文件結構**、AI Agent 規則、交接與溯源紀錄、品質檢查與語言範本。適用情境：**同一時間只有一個 AI Agent 在改程式**，不同 Agent（Claude Code、Gemini/Antigravity、Cursor、Windsurf、Copilot、Codex）或不同對話輪流接手。

---

## 0. 這台電腦需要什麼（只要一次）

| 工具 | 用途 | 安裝 |
|---|---|---|
| git、`python3`（macOS 內建即可） | 執行框架指令 | Xcode Command Line Tools |
| uv | Python 專案（自動下載 Python 3.11 到專案內） | `brew install uv` |
| nvm + Node（`.nvmrc`）＋ corepack pnpm | 網頁、GAS、手機 App | 見 `docs/standards/ENVIRONMENT_AND_DEPENDENCIES.md` |
| Xcode（App Store）、Android Studio | 只有手機 App 需要（iOS / Android 模擬器） | 專案內 `Brewfile` 與 `mobile/MOBILE.md` |

所有套件都裝在各專案資料夾內（`.venv/`、`node_modules/`），不用全域 pip、`npm -g` 或 `sudo`。

**支援範圍**：
- **作業系統**：macOS 與 Linux。git hooks 是 shell 腳本，CI 在 Ubuntu（Python 3.11–3.13）與 macOS（Python 3.13）測試，**Windows 不支援**（可用 WSL2）。
- **Python**：3.11 以上；CI 在 3.11、3.12、3.13 都跑完整測試。
- **AI 工具的技術防線**：Claude Code 有 deny 清單、Bash 守門 hook 與推送／MCP `confirm` 確認框（ADR-015～017）；Antigravity 沒有對應機制，只靠 `AGENTS.md` 的 RULE-CORE-017 等文字規則。

---

## 1. 用網頁或 AI 工具操作（建議）

所有功能都有網頁版。打開就是**總覽**（含頂部**快速啟動專案網頁**卡片區）：自動偵測並顯示所有具 FastAPI 服務的專案即時燈號（運行中／未啟動），按「**啟動並開啟**」即在背景啟動對應專案並自動跳轉，用完按「**停止**」或「**停止全部子服務**」釋放記憶體；下方專案列表同步顯示框架版本、未 commit 的修改、**還沒推送到 GitHub 的 commit**、待決定的改進建議、是否已接上 AI 工具（MCP），可一鍵檢查並更新框架、收集建議、`git fetch`、推送，以及執行 doctor / check / 安裝依賴。另有建立專案與遷移舊專案的分頁。

背景總控台統一指令（推薦，立即返回不卡終端；亦可前景執行 `python3 scripts/web_ui.py`）：

```bash
python3 scripts/hub.py start
```

常用總控台控制指令（啟動子專案、查看狀態、跨專案更新 Graphify / 合規掃描 / 寫入改進建議、關閉釋放記憶體、設定 macOS 開機常駐）：

```bash
python3 scripts/hub.py status
python3 scripts/hub.py launch video-studio
python3 scripts/hub.py graphify
python3 scripts/hub.py scan
python3 scripts/hub.py feedback-add video-studio "補充建議內容"
python3 scripts/hub.py stop-all
python3 scripts/hub.py stop
python3 scripts/hub.py autostart on
```

用母版建立或遷移的專案會記錄在母版的 `.local/projects.json`（只在這台電腦、不進 git；在母版所在資料夾內的專案存成相對路徑）。放在別處、還沒記錄的專案（例如在另一台電腦建立後 clone 下來的），用總覽的「**加入既有專案**」選資料夾加入：只接受有 `.agents/framework.lock` 和 `scripts/agentctl.py` 的資料夾（舊專案請用「遷移舊專案」），只寫入登記清單，不修改專案。專案搬走或刪除時，總覽會標示「找不到」，可以從清單移除。

總覽、專案清單、改進建議、框架更新和快速啟動（網頁、API、MCP、第 5 節與 `scripts/hub.py` 指令）都作用在**同一組專案**：母版所在資料夾裡的專案，加上登記清單中仍存在的專案。

打開 `http://127.0.0.1:8766` （只綁本機；`--port` 改埠號）。「選擇…」按鈕會開啟 macOS 的資料夾選擇視窗。網頁用 FastAPI；第一次執行時會自動透過 `uv run --with fastapi,uvicorn,mcp` 建立暫存環境（在 uv 的快取，不安裝到主機）。

**讓 AI 工具使用母版**（同一組功能，三種接法）：

| 工具 | 怎麼接 |
|---|---|
| Claude Code、OpenCode、Antigravity CLI | 在母版資料夾內使用即可：`.mcp.json`、`opencode.json`、`.agents/mcp_config.json` 會啟動 `python3 scripts/template_mcp.py`（MCP stdio）。Claude Code 第一次會問是否允許 |
| Claude Desktop、Antigravity App、其他資料夾 | 在該工具的 MCP 設定加入 command `python3`、args `<母版資料夾>/scripts/template_mcp.py`（v3.1 以前是 `tools/template_mcp.py`，請改成新路徑） |
| Open WebUI（MCP，管理員） | 先執行網頁，再到 ⚙ 設定 → 管理員 → Integrations → External Tool Servers → MCP (Streamable HTTP)，URL `http://127.0.0.1:8766/mcp` |
| Open WebUI（OpenAPI，一般使用者） | ⚙ 設定 → Integrations → Tools → ➕，URL `http://127.0.0.1:8766`；或貼上 `src/project_template/entrypoints/openwebui_tool.py` 當工具 |

- 之後可以直接說「幫我建立一個叫 xxx 的 Python 專案，要有網頁」「列出我的專案」「預覽框架更新」。
- 你說要網頁時，Agent 會先依 `docs/standards/LOCAL_AI_ENVIRONMENT.md` 的清單確認需求（誰用、哪些動作會改資料、接哪些 AI 工具、要不要本機模型、資料、介面、啟動方式、埠號、驗收），整理成摘要請你確認後才建立。這份文件也記錄這台電腦的 AI 工具與埠號，每個新專案都會有一份。
- **會修改檔案的工具（建立、遷移、加入既有專案、doctor --fix、安裝依賴、更新框架、推送）一定先列出要執行的指令，你同意後才會執行**（`confirm`）。
- Open WebUI 在 Docker 時：網頁加 `--allow-host host.docker.internal`，網址改成 `http://host.docker.internal:8766`。
- API 說明：[`src/project_template/entrypoints/web/API.md`](src/project_template/entrypoints/web/API.md)；互動文件：http://127.0.0.1:8766/docs 。

---

## 2. 用指令建立新專案

在母版資料夾內執行（路徑有空格，記得加引號；`--target` 換成你的新專案位置）。專案建議和母版放在同一個資料夾（例如 `~/Desktop/projects/`）：第 5 節的 `collect_feedback.py`、`update_all.py` 與網頁預設掃描**母版所在的資料夾**（再加上登記清單中的專案），母版搬到哪裡都跟著走（專案放別處時在指令後面加上該資料夾，或在網頁「加入既有專案」）。

```bash
cd "$HOME/Desktop/projects/01 project_template"
```

```bash
python3 scripts/init_project.py --target ~/Desktop/projects/my_app --stack python
```

Python + 網頁 + GAS

```bash
python3 scripts/init_project.py --target ~/Desktop/projects/my_app --stack python --with web gas
```

手機 App（Android + iOS）＋ Python 後端；只有 App 時用 `--stack mobile`

```bash
python3 scripts/init_project.py --target ~/Desktop/projects/my_app --stack python --with api mobile
```

```bash
python3 scripts/init_project.py --target ~/Desktop/projects/my_gas --stack gas
python3 scripts/init_project.py --list-skills
```

| 參數 | 說明 |
|---|---|
| `--stack` | 主要語言：`python` / `node` / `gas` / `go` / `rust` / `generic`；`both` = python+web，`all` = python+web+gas，`mobile` = 只有手機 App |
| `--with` | 附加：`web`（`web/` 純 HTML+CSS+JS）、`gas`（`gas/` Apps Script + Node 測試 + 專案內 clasp）、`api`（FastAPI，只綁 127.0.0.1）、`db`（SQLAlchemy 2.0 + Alembic + SQLite）、`ollama`（本機模型 client + 硬體檢查 + PromptRegistry + 隔離區）、`evals`（輸出品質評分）、`mobile`（`mobile/` Expo：React Native + TypeScript，Android 與 iOS 共用） |
| `--timezone` | GAS 時區，預設讀這台電腦（例如 `Asia/Taipei`） |
| `--license` | `MIT` 會產生 LICENSE（預設不授權） |
| `--skills` | 額外安裝 optional skills（例如 `legacy-migration`） |
| `--force` | 允許寫入非空資料夾（預設會拒絕，避免覆蓋既有檔案；此時不會自動 commit） |
| `--no-git` | 不建立 git repo |
| `--data-dir` | 資料資料夾（預設 `../../projects-data/<名稱>`）；同一顆硬碟會存成相對路徑，外接硬碟的絕對路徑只寫進 `.env`（不進 git） |
| `--http-port` | FastAPI 本機埠號（`--with api` 時未指定會自動避開 `PORTS.md` 與既有追蹤專案已用埠號並寫入 `[web]`） |

建立後（第一次 commit 已自動完成）：

1. 進入新專案，檢查並修復環境（啟用 git hook、建立 `.env` 與 DATA_DIR）：

```bash
cd ~/Desktop/projects/my_app && python3 scripts/agentctl.py doctor --fix
```

2. 打開 `.env` 填入金鑰；安裝依賴（只裝在專案內）：

```bash
python3 scripts/agentctl.py setup --install
```

3. 確認一切正常：

```bash
python3 scripts/agentctl.py check
```

4. 用 Claude Code / Antigravity / Cursor 打開這個資料夾，對 Agent 說「開工」。Agent 會自動讀 `AGENTS.md`，之後用口語即可（「新功能：…」「commit」「收工」「出版本」…，對照表在新專案的 `AGENTS.md` §1 與 `README.md`）。

### 把舊專案搬進新結構

```bash
python3 scripts/migrate_project.py --from ~/Desktop/projects/old_app --target ~/Desktop/projects/old_app_v2
```

- 舊專案**不會被修改**；新資料夾由舊 repo clone（保留 git 歷史），舊檔案以 `git mv` 放進 `legacy/`，再套用模板。
- 自動偵測語言（可用 `--stack` / `--with` 指定），產生 `docs/migration/MIGRATION.md`：檔案清單與建議位置、依批次排序的任務卡、`uv add` / `pnpm add` 轉換指令、風險（被追蹤的機密檔等）與完成標準。
- 之後請 Agent 依 `legacy-migration` skill 逐批搬移；**每一批都要符合新專案的全部規範**（註解、型別、分層、測試、文件、uv/pnpm）。
- `python3 scripts/agentctl.py migration --verify` 全部通過才算完成（`legacy/` 清空、check 與測試通過、任務全部完成、README 已改寫…）。
- `--mode maintain`（預設）：舊專案已完工，保留 Flask，只整理結構與規範；`--mode develop`：要繼續開發，Flask 全部改寫成 FastAPI。之後也可用 `agentctl migration --develop` 切換。
- 舊專案必須先 commit（未 commit 的修改不會搬過去）；不是 git repo 的舊資料夾會改成複製（不含 `.env`、金鑰、`.venv`、`node_modules`）。

遷移後的步驟：

1. `cd` 進新資料夾，執行 `python3 scripts/agentctl.py doctor --fix`。
2. 依 `docs/migration/MIGRATION.md` §4.5 把舊資料複製到 `DATA_DIR`（不會自動搬，舊專案的資料原封不動）。
3. 對 Agent 說「繼續遷移」。Agent 依 `legacy-migration` skill 一批一批做：每批**先單獨 commit 原樣搬移**（保留 git 歷史），**下一個 commit 補齊註解、型別、log 與測試**。
4. 進度：`python3 scripts/agentctl.py migration`；全部完成時 `migration --verify` 會通過。

---

## 3. 新專案會有什麼

```text
my_app/
├── AGENTS.md                 # Agent 規則（唯一來源）+「文件放哪裡」對照表 + Skills 索引 + 資料夾摘要
├── CLAUDE.md / GEMINI.md     # 各工具入口（自動產生：CLAUDE.md 匯入 AGENTS.md，其他工具複製 AGENTS.md 的規則段落）
├── README.md  CHANGELOG.md  .env.example  .gitignore
├── .agents/
│   ├── project.toml          # 專案設定：分層、測試指令、品質門檻、啟用的 skills
│   ├── framework.lock        # 框架版本與檔案雜湊（update 時判斷檔案是否被專案修改）
│   ├── bin/                  # 框架腳本：agent_task, auto_commit, doctor, setup_env, update_framework, ...
│   ├── hooks/                # 版本控管的 hooks（core.hooksPath）：pre-commit（秘密、資料檔、code-review-guard）、pre-push
│   ├── handoff/LATEST.md     # 交接看板 + 時間軸（agentctl status 會顯示上一次的下一步）
│   ├── tasks/                # 任務卡
│   ├── lib/                  # 框架共用函式庫
│   └── skills/               # core + 依 stack 安裝的 skills（catalog.json）
├── docs/
│   ├── adr/                  # 架構決策（DECISIONS.md 總表）
│   ├── known-issues/         # 已知問題與根因（KNOWN_ISSUES.md 總表）
│   ├── specs/                # 需求規格
│   ├── architecture/         # ARCHITECTURE.md + 目錄樹（依賴圖、溯源報告需要時才產生，不進 git）
│   └── standards/            # 工程規範（含註解規範）
├── scripts/
│   └── agentctl.py           # 單一入口：status / task / commit / closeout / check / sync / finish / doctor / update / scan …
│                             # （scripts/ 其餘留給專案自己的腳本）
├── src/ tests/ ...           # 語言範本（完整註解、分層、log、可直接跑測試）
└── web/ gas/ mobile/ alembic/ evals/   # 依 --with 加入，各有說明檔（WEB.md、GAS.md、MOBILE.md、DB.md、EVALS.md）
```

---

## 4. 設計重點

1. **統一結構**：所有專案相同的 `docs/` 骨架與 AGENTS.md「文件放哪裡」對照表。命名規則：只有根目錄一份 `README.md`；每個 docs 資料夾用全大寫的說明/總表檔（`DECISIONS.md`、`KNOWN_ISSUES.md`、`SPECS.md`、`ARCHITECTURE.md`），新增紀錄照同資料夾的 `_TEMPLATE.md`。
2. **交接與溯源**：
   - Git trailers（`Agent:` `Model:` `Task:` `Version:`）記錄每個 commit 是誰做的。
   - 說「收工」時，Agent 先**全面更新所有 Markdown 文件**，再由 `agentctl closeout` 跑測試、commit 並**推送到 GitHub**（`--no-push` 只留在本機）；同時在 `.agents/conversations/` 產生**逐字稿＋摘要**兩個檔案（去除個資、只存本機、不進 git，專案結束可刪除）；交接看板 `LATEST.md`（在 git）保留目標、錯誤根因、下一步各一行。
   - 任務卡 `history` 記錄經手過程；需要時 `agentctl audit` 彙整成報告。
   - 版本：commit 只在 `changelog.d/` 新增一個片段檔（平行工作不衝突）；要發布時 `agentctl finish --tag` 才升版、打本機 tag。
3. **完整註解**：每個檔案開頭說明、每個函數說明與每個參數（Python `Args:`、JS `@param`、Go `//`、Rust `///`）。`code-review-guard` 與 pre-commit hook 會擋下缺漏；範本程式本身就照規範寫。
4. **換電腦也能用、不污染主機**：
   - Python 一律用 uv：`.python-version`（3.11）+ uv 自己下載的直譯器 + `uv.lock` + 專案內 `.venv/`；不用全域 pip。
   - Node 版本寫在 `.nvmrc`、pnpm 版本寫在 `packageManager`（corepack）；工具（clasp 等）是 devDependencies，裝在專案內 `node_modules/`，用 `pnpm exec` 執行；不用 `npm -g`。
   - 型別檢查用 mypy（strict），和 ruff 一樣裝在專案 `.venv`。
   - **路徑不寫死**：框架用相對位置找檔案，專案和母版資料夾都可以搬移或改名（`.agents/project.toml` 的專案名稱才是名字）；資料資料夾預設也是相對路徑，`projects/` 和 `projects-data/` 一起搬就不用改設定。專案搬家後執行一次 `agentctl doctor --fix`：`.venv` 內的工具會記住舊位置，doctor 會依 `uv.lock` 重建。
   - 主機只需要 git、uv、nvm（Node + corepack pnpm）；手機 App 另需 Xcode 與 Android Studio（見第 0 節）。hook 納入版本控管；`.claude/skills` 由 `agentctl doctor --fix` 重建；`agentctl setup --install` 一鍵安裝。
5. **資料和程式分開**：輸入、輸出、資料庫、log 都在 `.env` 的 `DATA_DIR`（預設是相對路徑 `../../projects-data/<專案>`：`projects/` 旁邊的 `projects-data/`；外接硬碟時寫絕對路徑）；pre-commit 擋下 PDF、壓縮檔、資料庫與超過 10 MB 的檔案。
6. **Git 安全**：commit 訊息一律英文；pre-push hook 擋下未經同意的 push（`ALLOW_PUSH=1` 才放行）；`agentctl pause` 中途離開、`agentctl finish` 專案完成驗收。
7. **專案規模與工作規模**（ADR-006）：`new_project --scale feature|module|system`（預設 `system`）決定底線，`agentctl scale show|set` 查看與調整（升級補範本、降級必須寫原因，資安等保護依事實繼續生效）；任務卡用 `--scope` 標這次工作的大小，`agentctl check` 會抓低報。`agentctl finish` 依規模檢查 11 類完成定義；`system` 級附 `update.sh`、`SECURITY.md`、名詞表與 ROADMAP。
8. **CI 與發版工具**：CI 的檢查與測試是兩個平行 job，Python 測試在 coverage 下執行並受 `[testing] coverage_min` 把關；推送後 `agentctl ci --wait` 等結果；`agentctl inventory` 產生功能盤點；`agentctl release vX.Y.Z` 用 CHANGELOG 該版內容建立 GitHub Release（預設預覽）。
9. **文件聯動與規格追蹤**：`agentctl docs check` 檢查 ADR／ISSUE／SPEC 的斷鏈、反向連結、孤兒文件、編號與狀態，有「必須修」時 `closeout` 不執行；測試在 docstring 標 `@spec SPEC-NNN Sx`，`spec_trace.py` 檢查 Implemented 規格的每個場景都有測試（`--failing` 只列出未通過的場景）；`agentctl plan` 依工作規模產生多角色計畫；收工用 `--habit 類別:內容` 把使用者習慣寫到對應的地方（skill 只產生草稿，`agentctl skill promote` 經同意才啟用）；母版用 `python3 scripts/hub.py feedback-consolidate` 合併各專案重複的回饋。
10. **網頁與 API 模組**（`--with api`／`--with web`／`--with db`）：HTTP、MCP、網頁三個入口共用 `entrypoints/composition.py` 的單一組裝點；錯誤一律 `{detail, code, hint}`、500 不洩漏內部訊息；嚴格 CSP（只能跑自己的檔案）、請求大小上限、`ACCESS_MODE`（open／token／login）讓手機平板安全連線；資料庫預設 WAL 與 UTC、冪等鍵、偏好設定存伺服器、備份含還原演練與加密異地副本（拒絕 iCloud）、單一背景排程器；`agentctl resource new <名稱>` 一次產生服務、路由、MCP 工具（含 confirm）、網頁呼叫與測試；CI 的 `e2e` job 用瀏覽器確認 CSP 違規與主控台錯誤都是 0；`frontend-design` 會檢查 8pt 間距與文字對比，並用 `--gallery` 比較 3～5 版原型。
11. **規範與選用測試**：`docs/standards/` 新增 OWASP Top 10、Twelve-Factor、存取模式、開工第一天資安清單、提示注入、CRUD、設計模式、可觀察性、外部服務、瀏覽器自動化與選用測試總覽；`system` 級專案在 `ARCHITECTURE.md` 填 OWASP 與 Twelve-Factor 對照；`[quality.ceilings]` 讓技術債只減不增；負載、資安掃描、無障礙、視覺回歸測試在 `[testing.optional]` 打開後用 `agentctl check --extra` 執行，不拖慢一般檢查。
7. **AGENTS.md**：4000 字以內，只放開工步驟、規則優先順序、核心規則 `RULE-CORE-001～016` 與索引；口語對應哪個指令用 `agentctl help <說法>`；專案特有規則寫 `docs/standards/PROJECT_RULES.md`（模板更新不會覆蓋）。
8. **可擴充、可升級**：Skills 分 core / stack / optional（`.agents/skills/catalog.json`）；`agentctl update --from <母版>` 依 `framework.lock` 只更新未被專案修改的檔案；專案改過的檔案用三方合併（ADR-012），兩邊改到同一行才另存 `*.template`。
   - **規則交給工具、在對的時機出現（SPEC-010）**：新專案的 ruff 多檢查吞掉例外、時區、print、私有成員與注入；動到 `services`、`adapters`、`entrypoints`、`adapters/db`、`web` 時，巢狀 `CLAUDE.md`、`commit` 與 `check --changed` 列出那個資料夾的人工規則；`check` 自動更新產生的檔案；`spec done`、`issue new --symptom … --test …` 一個指令完成。
   - **協作安全與自動紀錄（SPEC-011）**：`commit` 不會提交其他 Agent 進行中任務的檔案；任務卡與看板原子寫入加鎖；Claude Code 的 hook 自動保存對話、WIP 快照與 `docs/history/` 摘要；`conversations bundle` 產生交接包；`records check|renumber` 處理平行工作的撞號；母版測試平行執行（約 1.5 分鐘）。
   - **框架放在專案外（新專案預設）**：新專案的 `.agents/bin`、`.agents/lib`（約 2 萬行）不放進專案，改用 `~/.cache/agentctl/<版本>/`（依 `framework.lock` 的版本從 `[framework] source` 取一次，之後離線可用，多版本並存）；Agent 搜尋與圖譜只看到專案自己的程式。建立時取不到框架（離線、版本還沒推送）會先用 vendored 並提示。`init_project.py --framework vendored` 建立時就複製進專案；既有專案用 `agentctl framework mode external|vendored --yes` 切換（SPEC-009、SPEC-018、ADR-011、ADR-014）。
   - **框架訊息中文／英文（SPEC-017）**：框架印出的訊息都來自 `.agents/lib/messages.py` 的訊息目錄（中文與英文各一份）；`.agents/project.toml` 設 `[project] language = "en"`，或在單一 shell 設 `AGENTCTL_LANG=en`，就顯示英文；沒設定時是原本的中文。新訊息一律用 `t()`（skills 腳本用 `tr()`），`tests/test_spec017.py` 不允許再直接印中文。
   - **從 v3.0 升級**：v3.1 把框架腳本從 `scripts/` 搬到 `.agents/bin/`、hooks 搬到 `.agents/hooks/`。`update` 會移除沒改過的舊 `scripts/*.py`（改過的封存到 `.agents/retired/`，ADR-013）；接著執行 `python3 scripts/agentctl.py doctor --fix` 切換 hooks（`scripts/update_all.py --apply` 會自動做這一步）。
   - **從 v3.6 升級（SPEC-013）**：母版刪掉的框架檔（例如 v3.13 拆掉的三份大規範檔），沒改過的直接移除、改過的封存到 `.agents/retired/`；`AGENTS.md` 還是舊格式（沒有 `RULE-CORE` 編號）時，舊檔封存為 `.agents/retired/AGENTS.v<舊版本>.md` 並改用新格式，訊息會列出要搬到 `PROJECT_RULES.md` 的章節。`update_all --apply` 更新後若只有專案自己的程式檢查沒過（分層、imports、lint 等），照樣 commit，並把待修項目寫進該專案的 ROADMAP。
   - **從 v3.1 升級到 v3.2**：v3.2 的母版本身改成新專案的結構（框架檔案在 `.agents/`、`docs/standards/`，母版程式在 `src/project_template/`，指令在 `scripts/`）。v3.1 專案裡的 `agentctl update` 不認得新結構，**第一次請在母版執行 `python3 scripts/update_all.py`**（它用母版自己的更新程式處理每個專案）；更新後專案內的 `agentctl update --from` 也能用。

---

## 5. 維護母版

不加資料夾時，本節的兩個指令都處理**所有追蹤的專案**：母版所在的資料夾，加上 `.local/projects.json` 登記、放在其他位置的專案（建立、遷移或在網頁「加入既有專案」的）。指定資料夾時只掃描那些資料夾；要同時包含登記的專案，加 `--registered`（例如 `python3 scripts/update_all.py ~/work --registered`）。網頁「一鍵更新全部」也會更新登記的專案。

1. 使用時發現「以後每個專案都要這樣」的規則，Agent 會記在該專案的 `docs/TEMPLATE_FEEDBACK.md`（每個專案各一份）。累積一些後，在母版一次列出所有專案中「待決定」的建議（只讀，不修改專案；`--all` 連已決定的也列出，`--out <檔名>` 存成檔案）：

```bash
python3 scripts/collect_feedback.py
```

   決定後到各專案的檔案把狀態改成 `已採用` 或 `不採用`。
2. 改完母版，跑測試（見第 7 節），再 commit 母版。
3. 讓既有專案拿到新版框架（被專案改過的檔案不會覆蓋，另存 `*.template`）。一次處理所有專案，先預覽：

```bash
python3 scripts/update_all.py
```

   確認後再更新（會再問一次）。乾淨、沒有衝突且 `check` 通過的專案會自動本機 commit；有衝突或沒通過的保留變更讓你檢查；有未 commit 修改的專案會略過。母版本身要先 commit。

```bash
python3 scripts/update_all.py --apply
```

   只更新單一專案時，在該專案內執行（母版和專案在同一個資料夾時，用相對路徑即可）：

```bash
python3 scripts/agentctl.py update --from "../01 project_template"
```

4. **母版自己的 log**：每個母版指令（`init_project`、`migrate_project`、`update_all`、`collect_feedback`、`sync_github_skills`、網頁、MCP）都寫 log 到母版 `.env` 的 `DATA_DIR`（預設 `../../projects-data/project_template`）下的 `logs/`：`app.log` 是全部（`LOG_LEVEL`，預設 INFO），`errors.log` 只有警告與錯誤。每次執行有一個 run id（例如 `[3f9a1c2e]`），用 `grep 3f9a1c2e app.log` 就能看到那一次做了什麼；網頁背景工作的行標成 `[job3]`。終端機的輸出和以前一樣（log 不印到 stdout，MCP stdio 也不受影響）；`LOG_TO_FILE=false` 可關掉 log 檔。

---

## 6. 母版資料夾結構

母版本身就是一個用自己產生的 Python 專案（[ADR-001](docs/adr/001-template-uses-project-layout.md)）：和第 3 節的新專案結構相同，框架檔案就放在新專案拿到它們的**同一個路徑**，安裝與更新都是路徑對路徑複製。

```text
01 project_template/
├── AGENTS.md  CLAUDE.md  GEMINI.md  README.md  CHANGELOG.md  pyproject.toml  uv.lock  .env.example
├── .agents/
│   ├── bin/  hooks/  lib/    # 【框架】→ 新專案同一路徑（框架腳本、git hooks、共用函式庫）
│   ├── skills/               # 【框架】→ 新專案 .agents/skills/（依 catalog.json 選擇；skills.lock.json 只留在母版）
│   ├── project.toml          # 母版自己的設定（分層、品質門檻、指令）
│   └── handoff/  tasks/      # 母版自己的交接看板與任務卡
├── docs/
│   ├── standards/            # 【框架】→ 新專案 docs/standards/（PROJECT_RULES.md 是母版自己的，不複製）
│   └── adr/ known-issues/ specs/ architecture/   # 母版自己的決策、問題、規格、架構
├── scripts/
│   ├── agentctl.py           # 【框架】→ 新專案 scripts/agentctl.py（唯一入口）
│   └── init_project.py  migrate_project.py  web_ui.py  template_mcp.py
│       collect_feedback.py  update_all.py  sync_github_skills.py   # 母版的指令（只是啟動器）
├── src/project_template/     # 母版自己的程式（不會複製到新專案）
│   ├── entrypoints/          # 指令列、FastAPI 網頁 + JSON API + /mcp（web_ui、web_routes、web/）、MCP stdio、Open WebUI 工具
│   ├── services/             # scaffold（建立）、migration（遷移）、update_all、feedback、template_service（三個入口共用）
│   ├── packs/                # 語言範本與專案文件：python / api / db / ollama / evals / web / gas / mobile / other、stack_config、project_docs
│   ├── adapters/             # project_registry（.local/projects.json）
│   └── config/               # settings（路徑、環境變數）、framework（.agents/lib）、runtime（uv 暫存環境）
├── tests/test_framework.py   # 端對端測試（含：母版結構 = 新專案結構、母版通過自己的 check）
├── .local/                   # 建立過的專案清單（git 忽略，只在這台電腦）
└── .skills-cache/            # 上游參考原始碼快取（git 忽略，不會複製到新專案）
```

上游參考原始碼不放進母版或新專案；需要時：`python3 scripts/sync_github_skills.py fetch <name>`。

在母版開發時和其他專案一樣：`python3 scripts/agentctl.py status / check / commit`；母版專屬的規則在 [`docs/standards/PROJECT_RULES.md`](docs/standards/PROJECT_RULES.md)。

---

## 7. 驗證框架本身

母版目前有 <!-- fact:tests -->631<!-- /fact --> 個測試、<!-- fact:skills -->8<!-- /fact --> 個 skill、<!-- fact:rules -->242<!-- /fact --> 條編號規則（數字由 `agentctl check` 比對，不一致時自動更新）。

```bash
python3 tests/test_framework.py -v
```

母版自己的品質檢查（註解、分層、ruff、mypy strict、目錄樹）

```bash
python3 scripts/agentctl.py check
```

需要網路的實裝測試（預設略過）：用 uv 實際安裝 Python 專案、用 pnpm 實際安裝 Expo 並打包 iOS / Android。

```bash
TEMPLATE_UV_TESTS=1 python3 tests/test_framework.py UvIntegrationTest
```

```bash
TEMPLATE_MOBILE_TESTS=1 python3 tests/test_framework.py MobileIntegrationTest
```

## 授權

MIT（見 [`LICENSE`](LICENSE)）。部分 skill 參考了第三方專案的內容，來源與授權列在 [`NOTICE`](NOTICE)。
