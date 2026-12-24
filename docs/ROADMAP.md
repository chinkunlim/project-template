# ROADMAP — project_template

> 編號固定不重用：需求 `R-NN`、待辦 `#NN`。項目不刪除，只改狀態；放棄或被取代要寫原因。
> 狀態：`待辦`／`進行中`／`待你測試`／`完成`／`放棄`／`被取代`（放棄與被取代要在備註寫原因或取代它的編號）。
> Agent 每完成一步就更新狀態；`agentctl status --brief` 開工時會顯示進行中與待你測試的項目。
> 類別「核心」的項目沒有結束前，`agentctl finish` 列為未完成。

| 編號 | 類別 | 項目 | 狀態 | 來源 | 備註 |
|---|---|---|---|---|---|
| R-01 | 核心 | 檢查並填寫 docs/architecture/GLOSSARY.md（名詞表） | 完成 | scale set system 2026-12-15 | 已填入母版的 14 個名詞 |
| R-02 | 核心 | 檢查並填寫 update.sh（一鍵更新（可重跑、先備份、依版本標籤）） | 完成 | scale set system 2026-12-15 | 母版是開發中的 repo，用 `./update.sh --branch`；已用 --dry-run 驗證 |
| R-03 | 資安 | 母版總控台網頁套用嚴格 CSP（同 --with web 範本；事件不改寫成 data-on-*，見 SPEC-006 D1） | 完成 | SPEC-003 階段 6 2026-12-15 | [SPEC-006](specs/006-hub-strict-csp.md)、TASK-014：拆出 app.js／app.css、資安標頭、頁面內確認框；/docs 依 ADR-009 放寬 |
| R-04 | 改進 | 共用寫檔工具 atomic_write、file_lock、RunLock 與兩程序同寫測試範本（回饋 C11） | 完成 | SPEC-003 階段 6 2026-12-15 | [SPEC-005](specs/005-shared-io-and-run-status.md)；SPEC-005：adapters/storage/fileio.py（atomic_write、file_lock、RunLock）＋新專案的兩程序測試範本 |
| R-05 | 改進 | 執行狀態工具：activity 資料表、看門狗、SSE 與 logs 查詢指令（回饋 C17） | 完成 | SPEC-003 階段 6 2026-12-15 | [SPEC-005](specs/005-shared-io-and-run-status.md)；SPEC-005：run_status.py（SQLite、心跳、卡住偵測）與 agentctl runs；SSE 另列 R-07 |
| R-06 | 改進 | api-adapter-scaffold 加「需要登入的網站」選項：Chrome 工作階段、驗證後才取代登入狀態（回饋 E5、E13） | 完成 | SPEC-003 階段 6 2026-12-15 | 2026-12-23：SPEC-015；scaffold_adapter.py --with browser 產生 session（Chrome 啟動參數、登入 cookie 狀態、驗證後才取代、驗證頁兩次通過、CDP 逾時）、selectors 與離線測試；設定頁／HTTP／MCP 入口由專案自己接 |
| R-07 | 改進 | 有網頁的專案用 SSE 推送執行進度（只綁 127.0.0.1）；母版總控台是否也接 | 完成 | SPEC-005 R2.3 2026-12-15 | 2026-12-23：SPEC-014；有 api＋web 的新專案產生 /api/runs/{id} 與 /api/runs/{id}/events（SSE）及 web/runs.js 的 watchRun()；總控台另開項目 |
| R-08 | 資安 | commit 時的秘密掃描在有 gitleaks 時也用 gitleaks（和推送時同一套規則，ISSUE-018） | 完成 | v3.9.0 推送 2026-12-16 | TASK-013：pre-commit 執行 `push_scan.py --staged`；ISSUE-018 已根治 |
| R-09 | 改進 | external 模式（SPEC-009）改成新專案預設：先由使用者指定一個真實專案試用 | 完成 | SPEC-011 R21 | 2026-12-23：SPEC-018、ADR-014：init_project.py（Hub、MCP 都經過它）預設 --framework external；取不到框架時退回 vendored 並提示；母版框架和 tag 相同時直接放進快取；framework mode external 會先列出直接指向 .agents/bin、.agents/lib 的專案檔案。 |
| R-10 | 改進 | 框架訊息集中管理（中文／英文），方便給其他團隊使用 | 完成 | SPEC-011 R21 | 2026-12-23：SPEC-017；messages.t()、[project] language／AGENTCTL_LANG。框架（.agents/bin、.agents/lib、.agents/skills）直接印中文的行數 284 → 0，全部改經訊息目錄（中文、英文各 313 則）；tests/test_spec017.py 的上限是 0，之後新增的訊息也要用 t()／tr()。skills 腳本用 tr()（找 framework lib 後查訊息）。 |
| R-11 | 改進 | feature 級的最短流程：小工具不需要 SPEC 與計畫時的一頁指引與指令 | 完成 | SPEC-011 R21 | 2026-12-23：agentctl quick "標題" 建立並接手 feature 級任務卡、列出 TDD 四步；一頁指引在 testing/sdd_bdd_tdd.md；help「小改動」對應 |
| R-12 | 維運 | v3.6 → v3.13 升級轉移：update 時自動處理退役的規範檔（ARCHITECTURE_RULES 等三份）、AGENTS.md 改成新格式並重建 rules.lock；專案自己的分層違規另列清單，不讓更新失敗（試套用 5 個專案都被 check 擋下，已還原） | 完成 | 2026-12-22 對話整理 | SPEC-013、ADR-013、TASK-023：退役框架檔沒改過的刪除、改過的封存；舊格式 AGENTS.md 封存後換新格式；rules.lock 是框架檔不需重建；update_all 只有專案程式的檢查失敗時照樣 commit 並寫進專案 ROADMAP |
| R-13 | 維運 | R-12 完成後，用 update_all 更新各專案到最新版；notebooklm-batch-studio 有 7 個雙方都改過的框架檔要人工合併 | 進行中 | 2026-12-22 對話整理 | 2026-12-23：video-studio、junior-project-hub、ndhu-course-rush、wk13、gemini-notebook-study-studio 已更新到 v3.20.1 並推送（ISSUE-049：只改文件的 commit 不再誤報 graphify 圖譜過期）。ndhu CI 通過；其他四個的 CI 紅燈是專案自己的程式與文件檢查，各列在專案 ROADMAP（gemini 的 R-16 由使用者在專案的對話處理，只用 --paths 提交框架檔）。chhskel_teacher 更新到 v3.20.1、只在本機；literature-parser 暫停；notebooklm-batch-studio、literature-fetch、note-studio 已終止。之後母版每次發版再用 update_all 更新。2026-12-23（v3.21.0，SPEC-019 防提示注入）：video-studio、junior-project-hub、ndhu-course-rush、wk13、chhskel_teacher 由 update_all 更新並 commit；gemini-notebook-study-studio 的 2 個衝突自動合併，update_all 的 commit 被 pre-commit 擋下，改用 --paths 只提交框架檔（52c42db）。各專案尚未推送。新的三項檢查只在 video-studio 抓到 14 筆 [UntrustedHtml]（static/*.js，專案自己的程式，併入其 ROADMAP R-02 的 check 未通過）；其他五個 0 筆。literature-parser（暫停）、notebooklm-batch-studio（終止）未更新。v3.21.1（ISSUE-050）／v3.21.2（ISSUE-051、052）：同五個專案更新並推送（chhskel 只在本機）；v3.21.2 起 deny 清單（13 項、無管線規則）實際寫進各專案的 .claude/settings.json。gemini 在 v3.21.1 手動提交框架檔（7220813），v3.21.2 時有那邊對話的未提交紀錄而略過。v3.21.3（ISSUE-053）：同五個專案更新，RULE-CORE-017 已補在各專案 AGENTS.md 的 RULE-CORE-016 之後並同步到 GEMINI.md；video、junior、ndhu、wk13 已推送，chhskel 只在本機。gemini 仍有那邊對話的未提交紀錄，停在 v3.21.1。v3.22.0（SPEC-021 Bash 守門 hook、SPEC-020 測試資料集、ISSUE-054）：同五個專案更新，各專案 .claude/settings.json 有 guard bash hook、.agents/lib/injection_corpus/ 有 11 個檔，在專案內實測 git -C . push --force 被擋（exit 2）、git status 放行；video、junior、ndhu、wk13 已推送，chhskel 只在本機。gemini 仍停在 v3.21.1。v3.23.0（ISSUE-055～058）：同五個專案更新，專案內實測 git push --no-verify 被擋；video、junior、ndhu、wk13 經使用者同意推送，chhskel 只在本機。gemini 仍停在 v3.21.1。v3.24.0（ISSUE-059～061、update_all --only／lifecycle）：六個專案在本機更新並 commit；gemini 由 update_all 先提交對話自動存檔再更新，從 v3.21.1 追上（hook、deny、RULE-CORE-017 都到位）。待使用者同意推送。 |
| R-14 | 改進 | external 模式試用：Gemini Notebook Study Studio（先由專案 commit 目前 59 個未提交檔案，並完成 R-12） | 完成 | 2026-12-22 對話整理 | 2026-12-23：gemini-notebook-study-studio 切到 external（63fe272、ecca7cf）。本機 status、check、commit 與 hooks、doctor、898 個測試正常；推送後 GitHub CI（ecca7cf）從 GitHub 取到 v3.17.4，check 跑的是 v3.17 的規則、e2e 通過；check 紅燈是專案自己的問題（其 ROADMAP R-16），切換前的 CI 也一樣紅。 |
| R-15 | 改進 | 修正判斷更準：spec done 與 closeout 列出「實作中修掉的 bug」要求各寫 ISSUE；一個 commit 修多個 bug 時提示拆開 | 完成 | 2026-12-22 對話整理 | 2026-12-23：spec done 與收尾列出上次發版以來沒有 ISSUE 的修正並要求補寫；fix commit 提到兩個以上 ISSUE 時提示拆開 |
| R-16 | 改進 | 繼續把人工規則改成工具檢查（目前 176 條）：優先資料庫交易（RULE-WEB-032）、路徑穿越（RULE-WEB-010）、log 秘密（RULE-CODE-006） | 完成 | 2026-12-22 對話整理 | 2026-12-23：RULE-WEB-032（[Transaction]）、RULE-WEB-010（[PathTraversal]）、RULE-CODE-006（[LogSecret]）改由 code-review-guard 檢查；人工規則剩 174 條，下一批見新項目 |
| R-17 | 改進 | 框架程式逐步型別檢查：先對 .agents/lib 開 mypy（非 strict），再逐檔提高 | 完成 | 2026-12-22 對話整理 | 2026-12-23：tests/test_framework.py 以 tests/mypy_framework.ini（check_untyped_defs，非 strict）檢查 .agents/lib，修掉 test_select 的 2 個錯誤；下一步逐項加嚴（disallow_untyped_defs、warn_return_any…） |
| R-18 | 改進 | Windows 支援：records_io 的檔案鎖改用 msvcrt.locking | 完成 | 2026-12-22 對話整理 | 2026-12-23：records_lock 在 Windows 用 msvcrt.locking；只用假的 msvcrt 測過，使用者沒有 Windows 電腦，暫不實機驗證 |
| R-19 | 改進 | 平行測試預設程序數改成 CPU 數減 2，並可用 [testing] parallel_jobs 設定 | 完成 | 2026-12-22 對話整理 | 2026-12-23：test --parallel 預設 CPU 數減 2（至少 1），[testing] parallel_jobs 可設定，--parallel N 優先 |
| R-20 | 改進 | hook 自動摘要補上目標與下一步：讀任務卡的筆記與最後的 task note，沒有收尾也能寫出有內容的摘要 | 完成 | 2026-12-22 對話整理 | 2026-12-23：自動摘要加上目標（進行中任務卡、ROADMAP 進行中）、今天的 commit、下一步（任務卡待辦，否則最後的 task note）；沒填 paths 的任務卡筆記之前不會出現，一併修正 |
| R-21 | 維運 | 收尾的兩個問題：「本次沒有更新 ISSUE／ADR」的警告只看未推送的 commit（已推送的紀錄被誤判）；提示的指令還是 tracker_cli.py，改成 agentctl issue new／adr new | 完成 | 2026-12-22 收尾 | 2026-12-23：ISSUE-043；收尾從對話檔取本次開始時間，已推送的 commit 也算；提示改成 agentctl issue new／adr new |
| R-22 | 改進 | 下一批人工規則改成工具檢查（剩 174 條）：先挑容易用 AST 判斷、常被忘記的規則 | 完成 | R-16 完成後 2026-12-23 | 2026-12-23：RULE-CODE-071（[Timeout] HTTP 呼叫要有 timeout）、RULE-TEST-001（[OfflineTest] 單元測試不連網，連自己 127.0.0.1 伺服器的除外）、RULE-CODE-003（[Raises]，SystemExit／NotImplementedError 除外）改由 code-review-guard 檢查；RULE-CODE-002 登記到 mypy --strict；母版補了 8 個 Raises；人工規則剩 170 條 |
| R-23 | 改進 | 母版總控台也用 SSE 顯示 update_all 等長工作的進度（SPEC-014 的專案端穩定後） | 完成 | R-07 完成後 2026-12-23 | 2026-12-23：SPEC-016；總控台 GET /api/job/events（SSE），jobs.js 用 EventSource、失敗退回輪詢；瀏覽器實測 git fetch 7 個專案逐行出現、沒有輪詢、主控台 0 錯誤 |
| R-24 | 改進 | 再下一批人工規則改成工具檢查（剩 170 條）：先挑能從程式結構判斷、常被忘記的規則 | 完成 | R-22 完成後 2026-12-23 | 2026-12-23：guard_design.py 新增 4 項檢查：RULE-CODE-027 繼承超過 2 層 [Inherit]、RULE-WEB-024 MCP 工具寫 stdout [McpStdout]、RULE-CODE-030 持有鎖時呼叫網路 [LockNetwork]、RULE-WEB-030 adapters/db 以外 import ORM 模型 [OrmImport]；母版與新產生的 api+db+web 專案都沒有誤判。人工規則剩 168 條。 |
| R-25 | 改進 | 再下一批人工規則改成工具檢查（剩 168 條）：多數需要判斷，先挑能從程式結構或設定檔判斷的 | 完成 | agentctl 2026-12-23 | 2026-12-23：guard_structure.py 新增 4 項檢查：RULE-WEB-003 services／domain import fastapi、starlette [WebInServices]、RULE-WEB-009 直接用 StaticFiles [StaticCache]、RULE-CODE-026 domain 的 dataclass 沒有 frozen [Frozen]、RULE-CODE-021 依同一變數分派超過 5 段的 if/elif [ElifChain]；母版與新產生的完整專案（api db web gas ollama evals）都沒有誤判。人工規則剩 167 條。 |
| R-26 | 改進 | 再下一批人工規則改成工具檢查（剩 167 條）：多數需要判斷，先挑能從程式結構或設定檔判斷的 | 完成 | agentctl 2026-12-23 | 2026-12-23：新增 3 項檢查：RULE-ENV-033 網址寫 localhost [Localhost]（guard_structure；來源白名單與多行的程式範本不算）、RULE-UI-004 網頁從 CDN 載入字型或 JS [CdnAsset]、RULE-ARCH-013 .graphifyignore 沒排除 vendor/、node_modules/、site-packages/、.venv/ [GraphIgnore]（guard_project，整個專案檢查一次）。母版與新產生的完整專案沒有誤判；現有專案只有 junior-project-hub 的 Google Fonts 會被列出。人工規則剩 164 條，多數要靠判斷（流程、取捨、文字內容），之後只在找到能完整判斷的規則時再加。 |
| R-27 | 資安 | 防提示注入的測試資料集：一組夾帶惡意指令的測試文件（上傳檔、網頁、工具回傳值），新專案的 AI 功能用它驗證不會被誘導去呼叫寫入工具或外洩資料；另開規格（SPEC-019 不做） | 完成 | SPEC-019 後續 2026-12-23 | 2026-12-24：SPEC-020 實作：.agents/lib/injection_corpus/ 10 類 30 筆虛構惡意內容＋code_samples，injection_corpus.py 的 load() 與四個斷言；母版用它測 Hub 的 esc()、MCP 寫入工具 confirm、ollama pack prompt、三項靜態檢查。S5 找到 ollama pack 的 prompt 沒有界線（ISSUE-054），已修正 |
| R-28 | 資安 | 實際驗證框架 deny 清單：在真的 Claude Code session 試 Read(./.env)、Bash(curl * \| 完成 |sh、bash -c "$(curl …)"），需要時調整 agent_permissions.FRAMEWORK_DENY | 2026-12-23：本 session 實測：Read(.env)、~/.ssh、npm、npx、sudo、pip install、git push --force／-f 都擋下，.env.example 可讀；管線規則比對不到（ISSUE-050）→ 改成 Bash(sh)、Bash(bash)，echo | sh 改為被擋、sh -c 照常；Read(./.env) 改成 Read(.env)（任何深度）。仍擋不住：sh -c "$(curl …)"、/usr/bin/curl、git -C . push --force（文件明寫 deny 不是安全邊界，見 R-29） | SPEC-019 後續 2026-12-23 | |
| R-29 | 資安 | 評估 PreToolUse hook（agentctl guard bash）解析指令、補 deny 清單擋不住的寫法；ADR-015 決定初版不做，等上一項驗證或實際遇到繞過再決定 | 完成 | SPEC-019 後續 2026-12-23 | 2026-12-24：ADR-016 方案 B 定案並實作（SPEC-021）：agentctl guard bash 由 sync 寫進 .claude/settings.json 的 PreToolUse hook；本 session 實測 bash -lc 被擋、正常指令照常；開發中發現 heredoc 內文被當指令誤擋，已改為不比對 heredoc 內文並補測試 |

## 待辦（#NN）

> 比需求小的工作項目。完成後改狀態，不刪除。

| 編號 | 項目 | 狀態 | 關聯 | 備註 |
|---|---|---|---|---|

## 待你測試

（需要使用者親自驗收的項目列在這裡，驗收後把上表狀態改成 `完成`。）
