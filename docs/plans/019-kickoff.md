# PLAN-019：project_template 啟動計畫（第四次深度檢查）

<!-- plan-type: kickoff -->
- **類型**：啟動計畫（全部 25 個角色；角色目錄：`agentctl roles`）
- **日期**：2026-12-25
- **狀態**：實作中 <!-- 草稿 | 使用者確認 | 實作中 | 完成 -->

> 開工前從每個角色看一次整個專案：先寫「現況診斷」（看到的事實），再寫要求、驗收條件、不做什麼。
> 之後的開發不再全部角色都看：`agentctl roles suggest` 依改動建議角色，由使用者決定。

## 心智圖

```mermaid
mindmap
  root((project_template 啟動計畫（第四次深度檢查）))
    產品範圍（PM）
    軟體架構與後端
    AI Agent 協作
    資訊安全
    測試品質（QA）
    發版與 DevOps
    開發者體驗（CLI）
    文件與可追溯性
    規則治理
    隱私與個資
    可靠性
    程式碼健康
    供應鏈
    跨平台
    可觀測性與維運
    決策紀錄成本
    前端、UX 與無障礙
    威脅建模
    AI 上下文成本
    新使用者上手
    效能
    資料與升級遷移
    並行與狀態一致性
    授權與法遵
    長期維護成本
```

## 各角色的計畫

### 產品範圍（PM）

> 要看什麼：要解決誰的什麼問題？ 做到哪裡就夠？哪些明確不做？

- **現況診斷**：母版的工作是建立、遷移、更新專案；車隊 6 個在用、2 個暫停／封存。v3.21.0→v3.25.0（4 天）Python 從 56,721 行增加到 61,742 行（+8.9%），新增功能多半來自深度檢查而不是使用者要求。
- **要求**：新功能要能說出是哪個專案或哪次使用遇到的需求；每週發版時回顧一次 ROADMAP。
- **驗收條件**：ROADMAP 每一項都有來源（使用者、專案回饋或 ISSUE）。
- **不做什麼**：不為了「看起來完整」加功能。

### 軟體架構與後端

> 要看什麼：分層方向對嗎？ 模組責任清楚、沒有循環依賴？ 後端的介面與錯誤處理一致？
> 相關規範：`docs/standards/architecture/layers.md`

- **現況診斷**：graphify：7,645 個節點、14,279 條邊。src→.agents 有 14 次呼叫，全部經過 `config/framework.py`（設計如此）；反方向 1 次是 `probe_cmd`→`scaffold_project`（母版專用，在子專案會被擋下）。分層檢查通過。核心節點：`t()` 88 條邊、`scaffold_project()` 83 條。
- **要求**：框架↔產品的邊界只能走 `config/framework.py`；母版專用指令不放進子專案收到的檔案。
- **驗收條件**：build_graph 分層 0 違規；子專案 `.agents/bin` 不含母版專用腳本。
- **不做什麼**：不搬動既有模組。

### AI Agent 協作

> 要看什麼：AI 照規則做得到嗎？指令與說法對得上？ skill 會在對的時候觸發？
> 相關規範：`docs/standards/MULTI_AGENT_COLLABORATION.md`

- **現況診斷**：help 說法表有缺口：「建立新專案」「遷移」完全找不到（母版的兩個主要工作）；「推送」第一個結果是「發版並更新」；這一輪新增的 secrets move、update_all --revert、健康欄、取消工作都沒有說法。ISSUE-060 的同一類問題再次發生。
- **要求**：每個 agentctl 子指令與主要旗標都要有說法；完全相符的說法排第一。
- **驗收條件**：新增測試：每個 COMMANDS 項目在 INTENTS 出現；「推送」第一個結果是推送。
- **不做什麼**：不把說法表變成完整手冊。

### 資訊安全

> 要看什麼：輸入有驗證？秘密不進程式與 log？ 權限最小、預設關閉？
> 相關規範：`docs/standards/security/owasp_top10.md`

- **現況診斷**：Bash 守門實測 13 個指令：`git config core.hooksPath /dev/null`（永久關掉 pre-push 與秘密掃描）、刪改 `.git/hooks/pre-push`、改 `bash_guard.py`、`gh pr merge`、`gh repo delete --yes`、`cat ~/.config/<專案>/secrets.env`、`curl -d @.env` 都放行；只有 `git -c core.hooksPath=` 被擋。4 份 `redact()`：run_status 漏 AWS key 與 Bearer token，四份都漏網址裡的帳密（`https://user:pass@host`）。網頁端 Host／Origin 檢查完整（擋得住 DNS rebinding）。
- **要求**：持久關閉 hook、改守門檔案與 hook、讀秘密檔、對外不可逆的 gh 動作都要 ask 或擋；redact 只留一份實作。
- **驗收條件**：guard 測試涵蓋上述 7 個指令；redact 對 7 種樣本全部遮蔽。
- **不做什麼**：不宣稱 guard 是安全邊界（SPEC-021）。

### 測試品質（QA）

> 要看什麼：每個需求都有會失敗的測試？ 測試離線、可重複？

- **現況診斷**：覆蓋率門檻只量 `src`（CI `--source=src`）。`.agents` 以 import 方式被測到的部分 56%（8,406 行敘述）；約一半的框架檔（含 `bash_guard.py`、`agentctl.py`、`auto_commit.py`）只以子行程執行，覆蓋率完全看不到。新專案還沒建 `.venv` 時，`agentctl test` 印「✅ 測試通過：未設定 [commands] test」（實際有設定、有 6 個測試檔，只是被略過）；`check` 略過 lint／型別仍說「全部通過」。測試檔依規格／ISSUE 編號命名，找某模組的測試不容易。
- **要求**：略過不能顯示成通過；框架要量覆蓋率（含子行程）。
- **驗收條件**：沒有 .venv 時 test 回非 0 並說明 `setup --install`；CI 覆蓋率含 `.agents` 並設門檻。
- **不做什麼**：不追求 100%。

### 發版與 DevOps

> 要看什麼：CI 會擋下壞掉的版本？ 發版步驟能重來、能回退？

- **現況診斷**：CI：3.11／3.12／3.13 矩陣、actions 固定 SHA、`permissions: contents: read`；ADR-023 每週發版；目前 3 個 commit 待下次每週發版；Dependabot PR #1 已合併。
- **要求**：照 ADR-023；發版前 `release preflight`。
- **驗收條件**：每週發版有紀錄在 FLEET_UPDATE_LOG。
- **不做什麼**：不為小修正單獨發版。

### 開發者體驗（CLI）

> 要看什麼：指令好找、參數一致？ 錯誤訊息說明原因與下一步？

- **現況診斷**：實測：status 0.1 秒、help 0.1 秒、check 3.5 秒、check --changed 2.7 秒、doctor 1.3 秒、update_all 預覽 0.6 秒、guard 0.1 秒；完整測試 146 秒；init_project 2 秒。
- **要求**：常用指令維持 5 秒內。
- **驗收條件**：-
- **不做什麼**：-

### 文件與可追溯性

> 要看什麼：文件與程式同步？ 需求、決策、問題、測試互相連得到？

- **現況診斷**：ADR 25、ISSUE 66、規格 24、計畫 18、規範 34；docs links／lint 通過。
- **要求**：每次改動同步規格與索引（check 已檢查）。
- **驗收條件**：docs links、docs lint 通過。
- **不做什麼**：-

### 規則治理

> 要看什麼：新規則能自動檢查嗎？ 和既有規則、ADR 衝突嗎？

- **現況診斷**：規則 157 條人工、71 條有自動檢查（本次加上 kickoff）。母版專用指令（`probe`）與它的 help 說法也被送到子專案。
- **要求**：能自動檢查的規則逐步轉成檢查；母版專用的東西不送子專案。
- **驗收條件**：子專案 help 不出現「（母版）」說法。
- **不做什麼**：不硬把判斷型規則轉成檢查。

### 隱私與個資

> 要看什麼：收集了哪些個資？存哪裡、多久？ log、紀錄與匯出會不會帶出個資？

- **現況診斷**：對話紀錄資料夾 700、檔案 600；docs/history 只留本機（ADR-022）。只有 transcripts 的 redact 會遮 email，其他 log 不會。
- **要求**：log 與紀錄一律遮 email 與網址帳密（統一 redact）。
- **驗收條件**：redact 測試含 email。
- **不做什麼**：-

### 可靠性

> 要看什麼：外部呼叫有逾時與重試？ 失敗時資料不會壞、能恢復？

- **現況診斷**：工作每步 30 分鐘逾時、可取消；CI 查詢 10 秒逾時並快取。
- **要求**：-
- **驗收條件**：-
- **不做什麼**：-

### 程式碼健康

> 要看什麼：函數夠小、命名清楚？ 沒有重複與死碼？

- **現況診斷**：最大檔案：review_guard 1,210 行、auto_commit 819、agent_task 807、closeout_runner 794、messages 777。重複：`framework_lib()` 在 10 個 skill 腳本各一份、`tr()` 8 份、`find_root()` 6 份、`redact()` 5 份。git 輔助函式都已改用 gitrun。
- **要求**：skill 腳本共用一個載入 framework 的小模組；redact 合併。
- **驗收條件**：`framework_lib`、`tr` 只剩 1 份。
- **不做什麼**：不為了行數拆檔。

### 供應鏈

> 要看什麼：新增的套件必要、維護中、版本鎖定？ CI action 固定到 commit？

- **現況診斷**：pip-audit：沒有已知漏洞；actions 固定 SHA；Dependabot 管 uv 與 github-actions；uv.lock 12/24 更新。
- **要求**：維持。
- **驗收條件**：-
- **不做什麼**：-

### 跨平台

> 要看什麼：Windows、macOS、Linux 都能跑？ 路徑與換行沒有寫死？

- **現況診斷**：CI 只跑 ubuntu-latest；README 寫了支援平台，但 macOS（使用者實際環境）與 Windows 沒有在 CI 驗證。
- **要求**：至少在 CI 加 macOS。
- **驗收條件**：CI 矩陣含 macos-latest。
- **不做什麼**：Windows 只在 README 標示「未驗證」，不承諾。

### 可觀測性與維運

> 要看什麼：重要流程有開始、結束、例外的 log？ 出事時查得到是哪一次執行？

- **現況診斷**：框架 log 寫到 `DATA_DIR/logs/agentctl.log`；`fw_log.py` 覆蓋率 47%。
- **要求**：補 fw_log 測試。
- **驗收條件**：-
- **不做什麼**：-

### 決策紀錄成本

> 要看什麼：這個決定要寫 ADR 嗎？這個 bug 要寫 ISSUE 嗎？ 紀錄的成本與價值相稱？

- **現況診斷**：本輪新增 ISSUE-065（Dependabot commit 被當成未署名）；紀錄流程運作正常。
- **要求**：-
- **驗收條件**：-
- **不做什麼**：-

### 前端、UX 與無障礙

> 要看什麼：鍵盤操作、對比、螢幕閱讀器可用？ 流程步驟少、錯誤說得清楚？
> 相關規範：`docs/standards/web/taste_design.md`

- **現況診斷**：總控台設計稽核 100 分；鍵盤焦點、減少動態、aria-label 都有。
- **要求**：-
- **驗收條件**：-
- **不做什麼**：-

### 威脅建模

> 要看什麼：攻擊者從哪裡進來（MCP、HTTP、hook、更新通道、檔案內容）？ 被注入的文字能讓 AI 做什麼？

- **現況診斷**：入口：MCP（policy.py 確認＋信任資料夾）、HTTP（Host／Origin）、hook（守門可被持久設定與改檔繞過）、更新通道（ADR-019 commit 核對，首次信任）、檔案內容注入（SPEC-020 語料）。最弱的一環：被注入的 AI 用 Edit／Write 改 `.claude/settings.json`、`.git/hooks/`、守門程式本身，這些都沒有 hook。
- **要求**：守門相關檔案的修改要 ask：Edit／Write 也加 PreToolUse hook（matcher `Edit|Write`）保護 `.claude/settings*.json`、`.git/hooks/*`、`.agents/lib/bash_guard.py` 等。
- **驗收條件**：hook 測試：改這些檔案回 ask。
- **不做什麼**：不擋一般程式檔的編輯。

### AI 上下文成本

> 要看什麼：每次開工要讀多少 token？ MCP 工具說明與 skill 描述夠短、不互相打架？

- **現況診斷**：開工讀入約 3,400 token（AGENTS.md 約 1,800、PROJECT_RULES 約 1,500、status 約 150）；10 個 SKILL.md 共 23.8 KB；規範 176 KB 依需要載入。messages.py 中英各 349 個鍵完全對應，但 `.agents/bin` 有大量寫死的中文（agent_task 104 行、docs_tool 71 行），英文介面不完整。
- **要求**：維持開工上下文在 4,000 token 內。
- **驗收條件**：-
- **不做什麼**：英文化不列為優先（使用者只用中文）。

### 新使用者上手

> 要看什麼：第一次照 README 能從零裝好並完成第一個操作？ 預設值合理、不用先讀一堆文件？

- **現況診斷**：新專案 158 個檔案；第一次 check 在沒有 .venv 時說「全部通過」（假綠燈）；help 找不到「建立新專案」。
- **要求**：新專案第一次 check／test 明確要求 `setup --install`。
- **驗收條件**：見 qa、ai-collab 的驗收條件。
- **不做什麼**：-

### 效能

> 要看什麼：最常用的指令與頁面夠快？ 資料變多時會不會變慢？

- **現況診斷**：最慢的是完整測試 146 秒，其餘指令都在 4 秒內。
- **要求**：測試維持 3 分鐘內。
- **驗收條件**：-
- **不做什麼**：-

### 資料與升級遷移

> 要看什麼：資料結構改了，舊資料怎麼辦？ 升級不覆蓋使用者設定與資料、能回退？

- **現況診斷**：update_framework 對專案改過的檔案只另存 `.template`、不覆蓋；`update_all --revert` 可回退；子專案只剩 gemini 1 個 `.template` 未處理。
- **要求**：維持。
- **驗收條件**：-
- **不做什麼**：-

### 並行與狀態一致性

> 要看什麼：兩個工作或兩個 session 同時跑會不會互相覆蓋？ 狀態檔寫到一半中斷會怎樣？

- **現況診斷**：`project_registry._save()` 直接 `write_text`，總控台與 CLI 同時登記專案時可能互相覆蓋或寫壞；records_io 已用原子寫入；graphify 更新有鎖。
- **要求**：登記檔改原子寫入（暫存檔＋os.replace）。
- **驗收條件**：並行登記測試不遺失資料。
- **不做什麼**：-

### 授權與法遵

> 要看什麼：專案有授權嗎？引入的程式與素材授權相容？ 第三方內容有標示來源？

- **現況診斷**：repo 是公開的但沒有 LICENSE；skills.lock 裡 obra-superpowers 與 vercel 標「verify upstream LICENSE」尚未確認；frontend-design 參考 taste-skill，授權未記錄；Apache-2.0 的 anthropic skills 需要保留授權聲明。
- **要求**：決定母版的授權；確認第三方來源授權並記錄。
- **驗收條件**：LICENSE 存在；skills.lock 沒有「verify」字樣。
- **不做什麼**：-

### 長期維護成本

> 要看什麼：這次新增的程式之後誰維護？ 能不能用既有的東西代替新增？

- **現況診斷**：4 天增加 5,021 行 Python；母版 `.agents` 16 MB，vendored 子專案 5.2 MB。
- **要求**：新增模組前先找能重用的；每週發版回顧行數變化。
- **驗收條件**：-
- **不做什麼**：-

## 角色衝突（由使用者決定）

| 衝突 | 角色 A 的主張 | 角色 B 的主張 | 使用者的決定 |
|---|---|---|---|
| 守門範圍 | 資安／威脅建模：Edit／Write 改守門檔案也要 ask | AI 協作：每次改設定都跳確認框，會打斷工作 | 跳確認框（2026-12-25） |
| 母版授權 | 授權：公開 repo 應有 LICENSE | 產品：母版只給自己用，選哪種授權是使用者的事 | MIT（2026-12-25） |
| 框架覆蓋率門檻 | QA：`.agents` 也要設門檻 | 效能：量子行程覆蓋率會讓測試變慢 | 量＋門檻只升不降（2026-12-25） |

## 整合後的優先順序

1. [x] P0 資安：守門補上持久關閉 hook、改 hook／守門檔、讀秘密檔、gh 不可逆動作；redact 合併成一份並補網址帳密、email（security、threat-model、privacy）
2. [x] P0 假綠燈：沒有 .venv 時 test／check 不能顯示通過（qa、onboarding）
3. [x] P1 help 說法表：建立新專案、遷移、推送排序、本輪新指令；加測試防再漏（ai-collab）
4. [x] P1 框架覆蓋率：CI 量 `.agents`（含子行程）並設門檻（qa）
5. [x] P1 登記檔原子寫入（concurrency）
6. [x] P2 母版專用指令不送子專案（governance、architecture）
7. [x] P2 skill 腳本共用載入模組，移除 10 份 `framework_lib`／8 份 `tr`（code-health）
8. [x] P2 CI 加 macOS（portability）
9. [x] P2 授權：LICENSE 與第三方來源確認（licensing，需使用者決定）
