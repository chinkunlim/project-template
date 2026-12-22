# SPEC-004：安全發版、重跑不變、快速回饋與 Agent 效率

- **狀態**：Implemented
- **日期**：2026-12-15
- **相關任務 / ADR**：TASK-010 / ADR-008（方法論交給 superpowers）、ISSUE-003、ISSUE-009、ISSUE-010
- **工作規模**：system（理由：改發版流程、安裝更新與每個專案都會收到的框架檔；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

v3.7.0 與 v3.7.1 發版時，本機的驗收與測試全部通過，推上 GitHub 後 CI 卻連續失敗 4 個原因，而且全都是本機測不出來的：

| 原因 | 為什麼本機測不出來 |
|---|---|
| `FRAMEWORK_VERSION` 沒有跟著升版（ISSUE-003） | 測試在升版**之前**跑，升版後沒有再檢查 |
| README 測試數量多算了被忽略的檔案（ISSUE-009） | 本機有只存在這台電腦的快取檔，CI 沒有 |
| 測試把版號寫死成 `"3.6.0"` | 同上，升版後才會壞 |
| 間接依賴 `opentelemetry-api` 有新漏洞 | pip-audit 只在 CI 跑 |

同時發現 `agentctl sync` 每跑一次就多加一份 SessionStart hook（ISSUE-010），母版累積了 13 份，每次開對話都把同一份狀態摘要放進上下文 13 次。

成功的樣子：

1. **發版前就抓到 CI 會抓到的問題**：本機驗收與 CI 用同樣乾淨的環境、同樣的檢查。
2. **任何產生或更新檔案的指令重跑都不會改變結果**。
3. **Agent 改一點只跑相關的測試**，幾秒內知道結果；發版才跑全部。
4. **每次對話常駐的內容只放必要的**：沒有重複的 hook、沒有重疊的 skill、沒有每次都會變的文字（讓 prompt cache 命中）。

## 2. 使用情境

- 使用者說「發版並推送」：Agent 執行一個指令，從驗收、升版、乾淨環境測試、漏洞掃描到推送與等 CI，失敗時告訴使用者原因與下一步。
- Agent 修一個 bug：改完執行 `agentctl test --changed`，只跑受影響的測試；commit 前 `check --changed`。
- 專案執行 `agentctl update`：重跑幾次結果都一樣，舊版本留下的重複設定被清掉。
- 使用者換電腦或裝了新的全域 skill：`agentctl doctor --agents` 列出重複的 hook、和母版重疊的全域 skill、MCP 工具數量。

## 3. 需求

> 每條需求一個固定編號，不重用；取消的需求標 `[Superseded by ADR-NNN]`，不刪除。

### 階段 1：安全發版

- **R1.1**：`finish --tag` 升版後、commit 前，重新讀取 `[release] version_files` 的每個檔案與 `uv.lock`，版本不一致就還原修改並停止，不 commit、不打 tag。
- **R1.2**：`finish` 的完整測試在乾淨的 checkout 裡跑（`git worktree add` 到暫存資料夾，只有 git 追蹤的檔案；跑完移除）。被忽略的本機檔案不能影響結果。
- **R1.3**：`finish` 執行依賴漏洞掃描（Python：`pip-audit`；Node：`pnpm audit`），規則與 CI 相同；沒有網路時標示「未檢查」並列入 ☐ 讓使用者確認，不當作通過。只放在 `finish`，`check` 維持不連網（2026-12-15 使用者決定）。
- **R1.4**：新增 `agentctl release push`：用 `git push --atomic` 一次推送 commit 與 tag（CI 看得到 tag，版本與 tag 的檢查不會先失敗），再等 CI 結果。需要使用者同意才執行（同 RULE-CORE-010）。
- **R1.5**：CI 失敗時只往前修（下一個修補版號），**不刪除也不移動已推送的 tag**；`release push` 失敗時印出失敗的 job、原因摘要與「修好後再發 X.Y.Z+1」的指令。
- **R1.6**：測試不得寫死目前的框架版本字串；新增檢查：`tests/` 出現等於 `FRAMEWORK_VERSION` 的字串常數時，`check` 報錯並提示改用 `project_config.FRAMEWORK_VERSION`。

### 階段 2：重跑不變（冪等）

- **R2.1**：新增通用測試：對新產生的專案連續執行兩次 `sync`、`update`（套用）、`scale set` 到同一個規模、`inventory`、`readme_facts --fix`，第二次之後 `git status` 必須是乾淨的。
- **R2.2**：寫入設定檔（JSON、TOML、YAML）的程式一律解析後依欄位比對與合併，不用文字搜尋判斷「是否已存在」；寫成規則放進 `docs/standards/coding/data_guard.md`。
- **R2.3**：`update` 遇到舊版本留下的重複項目（例如重複的 hook）時清掉重複，保留使用者自己加的項目，並在結果裡列出清了什麼。

### 階段 3：快速回饋

- **R3.1**：新增 `agentctl test --changed`：依目前修改的檔案找出相關測試，只跑那些（2026-12-15 使用者決定：優先用 graphify）。對應方式依序為：
  1. **graphify**（已安裝且有 `graphify-out/graph.json` 時）：先 `graphify update .`（只重新解析語法樹，不呼叫 LLM、不耗 token），再對每個修改的模組執行 `graphify affected "<模組>"`，結果中屬於 `tests/` 的檔案就是要跑的測試；
  2. 沒有 graphify 或圖譜無法更新時：Python 的 import 分析（測試檔 import 了修改的模組，含間接 import）；
  3. 測試檔名與模組名對應、`@spec` 標註對應到修改的規格，補進前兩者的結果。

  修改到框架核心（`.agents/lib/`、`project_config.py`）或找不到任何對應時，改跑全部並說明原因。輸出註明用了哪一種方式。
- **R3.2**：`test`、`check`、`status`、`finish` 都支援 `--json`；成功時預設只印一行摘要，失敗才印細節。
- **R3.3**：`finish` 與 `release push` 一律跑全部測試，不使用 `--changed`。

### 階段 4：Agent 環境與 token

- **R4.1**：新增 `agentctl doctor --agents`，列出：
  - 專案與使用者設定裡重複的 hook；
  - 全域 skill 中與母版 skill 名稱相同、或觸發描述高度重疊的項目；
  - 同一個 skill 同時出現在全域與專案的連結；
  - 已啟用的 MCP server 與工具數量；
  - 每次對話常駐的字數（AGENTS.md、skill 描述、hook 輸出）與預算。
- **R4.2**：`compliance-scanner` 與 `project-auditor` 的功能已由 `agentctl check`、`finish`、`closeout` 涵蓋，移除這 2 個 skill，程式移到 `.agents/bin/`；`update` 從專案移除它們，並在結果裡說明改用哪個指令。使用者不會直接叫這 2 個名字，平常由 Agent 自動選用（2026-12-15 確認），所以移除後要讓 Agent 仍然找得到：`agentctl help` 的說法對應（例：「檢查合規」「發版前稽核」）指向新指令，`session-closeout` 與 `code-review-guard` 的 SKILL.md 寫明何時執行 `check`／`finish`。
- **R4.3**：SKILL.md 上限 60 行，超過的細節移到該 skill 的 `references/`；`docs lint` 檢查。目前超過的有 `frontend-design`（131 行）、`legacy-migration`（109 行）、`session-closeout`（91 行）、`code-review-guard`（69 行）、`compliance-scanner`（78 行，R4.2 移除）。
- **R4.4**：AGENTS.md、CLAUDE.md、GEMINI.md 不放每次都會變的內容（日期、數量、版本號）；會變的資訊只透過 SessionStart hook 注入。`check` 檢查，讓 prompt cache 能命中。
- **R4.5**：`context report` 的常駐預算把 skill 描述算進去（專案的與全域的分開列）。

### 階段 5：共用函式庫 [移至 SPEC-005]

- **R5.1**：[移至 SPEC-005 R1] 原子寫入與跨程序鎖。
- **R5.2**：[移至 SPEC-005 R2] 執行狀態工具。

與發版、token 關係較小，2026-12-15 使用者決定另開規格。

### 不做 (Out of scope)

- 不移除 `multi-role-plan`、`session-closeout`、`code-review-guard`（ADR-008：superpowers 沒有涵蓋）。
- 不修改 superpowers 本身，也不把它複製進母版。
- 不刪除或移動已推送的 tag（包括有問題的 v3.7.0）。
- 不改 gemini-notebook-study-studio、junior-project-hub 等其他專案；它們在 `agentctl update` 時收到這些修改。
- 不導入新的測試框架（維持 unittest＋`@spec`，同 SPEC-003 的 B20 決定）。

## 4. 介面 / API

| 指令 | 需求 | 作用 |
|---|---|---|
| `python3 scripts/agentctl.py finish --tag` | R1.1–R1.3 | 驗收、乾淨環境測試、漏洞掃描、升版並檢查版本一致、本機 tag |
| `python3 scripts/agentctl.py release push` | R1.4 | 一次推送 commit 與 tag，等 CI（需使用者同意） |
| `python3 scripts/agentctl.py test --changed [--json]` | R3.1 | 只跑受影響的測試 |
| `python3 scripts/agentctl.py doctor --agents [--json]` | R4.1 | Agent 環境檢查 |

`test --changed --json` 範例：

```json
{"ok": true, "selected": 7, "total": 231, "reason": "依 import 對應", "failed": [], "seconds": 4.2}
```

## 5. 驗收標準 (BDD Given / When / Then)

- **S1（版本不一致時不發版）**：
  - **Given** `version_files` 中有一個檔案的版本格式無法寫入
  - **When** 執行 `finish --tag`
  - **Then** 修改被還原、沒有新的 commit 與 tag，訊息指出是哪個檔案
- **S2（被忽略的檔案不影響測試）**：
  - **Given** 一個 `.gitignore` 忽略的資料夾裡有會失敗的測試檔
  - **When** 執行 `finish`
  - **Then** 完整測試在乾淨的 checkout 裡跑，那個檔案不被執行，暫存資料夾在結束後被移除
- **S3（漏洞在推送前被抓到）**：
  - **Given** `uv.lock` 中有已知漏洞的套件版本（測試用假的掃描結果）
  - **When** 執行 `finish --tag`
  - **Then** 停止發版並列出套件、漏洞編號與修正版本
- **S4（沒有網路時不當作通過）**：
  - **Given** 漏洞掃描無法連線
  - **When** 執行 `finish`
  - **Then** 該項顯示 ☐「未檢查」，不顯示 ✅
- **S5（一次推送 commit 與 tag）**：
  - **Given** 本機有發版 commit 與 tag `vX.Y.Z`
  - **When** 使用者同意後執行 `release push`
  - **Then** 用 `git push --atomic` 推送兩者並等待 CI；CI 失敗時印出失敗的 job 與下一個修補版號的指令，不刪除 tag
- **S6（測試寫死版號）**：
  - **Given** 一個測試檔含有和 `FRAMEWORK_VERSION` 相同的字串常數
  - **When** 執行 `check`
  - **Then** 報錯並指出檔案與行號，提示改用 `project_config.FRAMEWORK_VERSION`
- **S7（重跑不變）**：
  - **Given** 剛產生並 commit 的新專案
  - **When** 連續兩次執行 `sync`、`update`、`inventory`、`readme_facts --fix`
  - **Then** 第二次之後 `git status` 沒有任何變更
- **S8（清掉舊版本留下的重複）**：
  - **Given** `.claude/settings.json` 有 3 份框架的 hook 與 1 份使用者自己的 hook
  - **When** 執行 `update`
  - **Then** 框架的 hook 只剩 1 份、使用者的 hook 保留，結果列出清掉了 2 份
- **S9（只跑受影響的測試）**：
  - **Given** 只修改了一個服務模組
  - **When** 執行 `test --changed`
  - **Then** 只跑相關的測試，輸出被選中的數量、總數與對應方式
- **S18（有 graphify 時用圖譜）**：
  - **Given** 專案有 `graphify-out/graph.json`，修改的模組只被另一個模組間接使用
  - **When** 執行 `test --changed`
  - **Then** 先更新圖譜（不呼叫 LLM），用 `graphify affected` 找到間接使用它的測試並執行，輸出標示「依 graphify」
- **S19（沒有 graphify 時退回）**：
  - **Given** 沒有安裝 graphify 或沒有圖譜
  - **When** 執行 `test --changed`
  - **Then** 改用 import 分析，輸出標示「依 import」，不報錯
- **S10（核心修改改跑全部）**：
  - **Given** 修改了 `.agents/lib/project_config.py`
  - **When** 執行 `test --changed`
  - **Then** 跑全部測試，並說明原因
- **S11（成功時一行）**：
  - **Given** 所有檢查都通過
  - **When** 執行 `check`、`test --changed`
  - **Then** 只印一行摘要；加 `--json` 時輸出可解析的 JSON
- **S12（Agent 環境檢查）**：
  - **Given** 使用者設定有重複的 hook，且全域有與母版同名的 skill
  - **When** 執行 `doctor --agents`
  - **Then** 列出兩者、MCP 工具數量與常駐字數，並給出處理指令
- **S13（移除重疊的 skill）**：
  - **Given** 專案有 `compliance-scanner` 與 `project-auditor`
  - **When** 執行 `update`
  - **Then** 兩個 skill 被移除，原本的掃描仍可從 `agentctl check`／`finish` 執行，結果說明改用哪個指令
- **S14（SKILL.md 長度）**：
  - **Given** 一個超過 60 行的 SKILL.md
  - **When** 執行 `docs lint`
  - **Then** 報錯並提示把細節移到 `references/`
- **S15（入口檔不放會變的內容）**：
  - **Given** AGENTS.md 中出現日期或測試數量
  - **When** 執行 `check`
  - **Then** 報錯並提示改由 hook 注入
- **S16**：[移至 SPEC-005 S1]
- **S17**：[移至 SPEC-005 S6]

## 6. 已決定的問題（2026-12-15）

1. 漏洞掃描只放 `finish`，`check` 不連網（R1.3）。
2. `test --changed` 優先用 graphify（使用者已安裝 `graphifyy`），沒有時退回 import 分析（R3.1、S18、S19）。
3. 移除 `compliance-scanner`、`project-auditor`：使用者不直接叫名字，由 Agent 自動選用，所以要補說法對應（R4.2）。
4. 階段 5 另開 [SPEC-005](005-shared-io-and-run-status.md)。

## 7. 未決問題

- 依 RULE-CORE-016，system 級工作在實作前要寫多角色計畫（`agentctl plan`）；規格確認後先寫計畫再動工。

> 實作紀錄：[ISSUE-012](../known-issues/012-spec-trace-fixture-and-moved-scenarios.md)、[ISSUE-013](../known-issues/013-changed-tests-silently-passed.md) 是實作時發現並根治的問題。
> 發版後：[ISSUE-014](../known-issues/014-framework-lock-timestamp-not-idempotent.md) 由 v3.8.0 tag 的 CI 發現，以 v3.8.1 修正。

## 相關文件

- [ISSUE-031](../known-issues/031-opentelemetry-cve-2026-126360.md)
- [ADR-013](../adr/013-update-removes-retired-files-and-migrates-agents-md.md)
