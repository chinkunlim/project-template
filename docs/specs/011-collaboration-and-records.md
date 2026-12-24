# SPEC-011：協作安全、自動紀錄與交接、框架品質門檻、更快的測試

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-22
- **相關任務 / ADR**：TASK-020 / [ADR-012](../adr/012-evaluate-copier-for-template-updates.md)（Proposed）；延續 [SPEC-008](008-changelog-fragments.md)、[SPEC-010](010-rules-at-the-right-moment.md)
- **工作規模**：module（理由：改 `commit`、紀錄檔寫入、`sync` 產生的 hooks、`status`、新增 CLI 子指令與檢查；不改分層、安裝與發版步驟；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

2026-12-22 深度掃描（v3.12.1）的結論：

- Bug：`closeout --habit` 用了沒 import 的 `date`；`tree_annotations` 重複鍵；母版 `[skills] enabled` 漏 `multi-role-plan`；兩處 `except Exception: pass` 不記錄；1.7 萬行框架程式不在任何 lint 範圍。
- 多 Agent：`commit` 會提交別人進行中任務的檔案（`closeout` 會擋）；任務卡與看板非原子寫入、無鎖；編號是「最大號＋1」，平行時撞號。
- 紀錄：對話紀錄只在「收工」時寫，v3.7–v3.12 的 Claude Code 對話一份都沒有；沒收尾就離開時，沒有「做到哪裡」的紀錄；專案結束沒有交接包。
- 效率：完整測試 7–12 分鐘；幾條框架規則可以用 AST 檢查；母版自己的測試會改到工作區。

成功的樣子：紀錄由工具自動寫；兩個 Agent 同時或輪流工作都不會互相覆蓋或混提交；專案結束一個指令產生交接包；框架程式和專案程式一樣有門檻；測試更快。

## 2. 使用情境

- Claude Code 對話被壓縮或結束：hook 自動保存逐字稿（遮蔽秘密）與 WIP 快照（未提交檔案依任務分組、diff 摘要、最後的任務筆記）。
- 下一位 Agent（或 Antigravity）開工：`status --brief` 顯示「上一次對話沒有收尾：誰、何時、哪些檔案屬於哪張任務卡」。
- A 有一張進行中的任務卡、B 在同一個資料夾 `agentctl commit`：被擋下並列出 A 的檔案；B 用 `--paths` 只提交自己的。
- 專案結束：`agentctl conversations bundle` 在 `DATA_DIR/handover/` 產生交接包（摘要索引、時間軸、ADR／ISSUE 清單、逐字稿，可加密）。

## 3. 需求

### Bug（B1、B6、B7、B9）

- **R1**：`closeout --habit` 可以正常執行（`date` 已 import）。
- **R2**：`tree_annotations` 沒有重複鍵。
- **R3**：母版的 `[skills] enabled` 包含 `multi-role-plan`，`scan` 沒有框架同步警告。
- **R4**：`scan_compliance`、`audit_trail` 的 `except Exception` 改成具體例外並記錄。

### 框架品質門檻（B5）

- **R5**：母版的 `lint` 也檢查 `.agents/bin`、`.agents/lib`、`.agents/skills`（錯誤類規則：未定義名稱、未使用 import、重複鍵、空字串 f-string、吞掉例外），目前的發現全部修正。

### 協作安全（B2–B4）

- **R6**：`commit` 遇到屬於其他 Agent 進行中任務卡的未提交檔案就停下並列出；`--paths`／`--task` 只提交指定範圍、`--force-all` 確認接手後全部提交。判斷邏輯與 `closeout` 共用一份（`.agents/lib/collab.py`）。
- **R7**：任務卡、交接看板、歸檔與紀錄索引用原子寫入（暫存檔再改名）；讀改寫整段在跨程序檔案鎖內（`.agents/lib/records_io.py`；鎖放在 git 的共用資料夾，所有 worktree 共用同一把）。
- **R8**：新編號（TASK、ADR、ISSUE、SPEC）在同一個鎖內取號，同一個資料夾平行建立不會撞號。
- **R9**：`agentctl records check` 列出重複編號；`agentctl records renumber <檔案>` 把其中一份改成下一個空號（檔名、標題、索引列），並列出其他提到舊編號、需要人工確認的地方。

### 自動紀錄與交接（R10–R15）

- **R10**：`sync` 在 `.claude/settings.json` 加上 `PreCompact` 與 `SessionEnd` hook，執行 `agentctl conversations autosave`（保留使用者自己的 hook，不重複加）。
- **R11**：`conversations autosave` 從 hook 的 stdin（`transcript_path`、`session_id`）或自動偵測取得逐字稿，遮蔽秘密後寫進 `.agents/conversations/`（同一個 session 覆寫同一份，不重複），並把 WIP 快照寫進這個 worktree 的 git 資料夾（`<git-dir>/agentctl/wip.json`：不會被 git 追蹤，既有專案也不必改 `.gitignore`）。不呼叫任何模型，失敗也不擋 Agent（結束碼 0）。
- **R12**：`status --brief` 依任務卡分組列出未提交檔案；有 WIP 快照且比最近一次收尾新時，顯示「上一次對話沒有收尾」與它的 Agent、時間。
- **R13**：`closeout` 與 `autosave` 另外把摘要（目標、決策、根因、下一步；遮蔽秘密）寫進 `docs/history/`（進 git），並更新 `docs/history/INDEX.md`；逐字稿仍只在本機。
- **R14**：`agentctl conversations bundle [--encrypt]` 在 `DATA_DIR/handover/<專案>-<日期>/` 產生交接包：`README.md`（怎麼讀）、摘要、時間軸（`LATEST.md`＋`ARCHIVE.md`）、ADR／ISSUE／SPEC 索引、逐字稿；`--encrypt` 用 openssl（密碼從標準輸入讀，不放命令列）。
- **R15**：`finish` 的提醒加上「專案結束前執行 `agentctl conversations bundle`」。

### 效率與檢查（R16–R19）

- **R16**：`agentctl test --parallel [N]` 依測試模組平行執行並彙總結果（失敗時列出失敗的測試與輸出），母版的 `[commands] test` 改用它。
- **R17**：`code-review-guard` 新增 AST 檢查：模組頂層 `app = FastAPI(...)`（RULE-WEB-002）；MCP 工具名稱是寫入類（create／delete／update／set／remove／write／apply／push）卻沒有 `confirm` 參數（RULE-WEB-023）；已 commit 的遷移檔被修改（RULE-WEB-034）。規則標成檢查。
- **R18**：母版測試的「母版通過自己的 check」改在 HEAD 的暫時 worktree 執行，不改工作區。
- **R19**：ISSUE-006 依既有回歸測試驗收並更新狀態。

### 決策與待辦（R20、R21）

- **R20**：ADR-012（Proposed）評估改用 copier 做範本更新，等使用者決定。（後續：2026-12-22 使用者選方案 C，改為 Accepted：衝突檔用三方合併。）
- **R21**：ROADMAP 加上：external 模式改預設（需要使用者指定試用專案）、框架訊息集中管理以便翻譯、feature 級的最短流程。

### 不做 (Out of scope)

- 不改成 copier（只寫 ADR）；不改 external 預設；不做框架的 mypy strict（只做錯誤類 lint）。

## 4. 介面 / API

- `agentctl commit [--force-all]`；`agentctl records check|renumber <檔案>`
- `agentctl conversations autosave [--event PreCompact|SessionEnd]`（stdin：Claude Code hook JSON）；`agentctl conversations bundle [--encrypt]`
- `agentctl test --parallel [N]`
- `<git-dir>/agentctl/wip.json`：`{"agent", "session", "saved_at", "event", "files": {"TASK-NNN|-": [...]}, "diffstat", "notes"}`

## 5. 驗收標準 (BDD Given / When / Then)

- **S1（closeout --habit）**：Given 新專案 When `closeout --habit 工具:test` Then 不出現 NameError。
- **S2（重複鍵與 skills）**：Given 母版 When 讀 `tree_annotations` 原始碼與 `project.toml` Then 沒有重複鍵、`enabled` 含 `multi-role-plan`。
- **S3（框架 lint）**：Given 母版 When 執行 `[commands] lint` Then 包含 `.agents` 且通過。
- **S4（commit 防呆）**：Given 另一個 Agent 的進行中任務卡涵蓋 `src/x/a.py` 且該檔未提交 When `commit` Then 結束碼非 0 並列出；`--paths` 自己的檔案則成功、對方檔案未提交。
- **S5（原子寫入加鎖）**：Given 同一個專案 When 8 個程序同時建立任務卡 Then 編號 8 個都不同、看板時間軸 8 筆都在、沒有半份檔案。
- **S6（編號衝突）**：Given 兩份 `ISSUE-003` When `records check` 與 `records renumber <較新的>` Then 列出衝突；改名後編號不重複、索引正確、印出要人工確認的提及處。
- **S7（hooks）**：Given 新專案 When `sync` Then `.claude/settings.json` 有 `PreCompact` 與 `SessionEnd`；再 `sync` 不重複。
- **S8（autosave）**：Given 一份含 token 的 Claude Code 逐字稿與未提交檔案 When `conversations autosave` 收到 hook JSON Then 逐字稿寫進 `.agents/conversations/` 且 token 被遮蔽、`wip.json` 依任務分組、同一 session 再存一次不產生新檔、結束碼 0。
- **S9（status 顯示）**：Given 有 WIP 快照 When `status --brief` Then 顯示「上一次對話沒有收尾」與 Agent，未提交檔案依任務分組。
- **S10（history 摘要）**：［2026-12-24 ADR-022：`docs/history/` 改為只留本機、git 忽略；`sync` 會把舊版已 commit 的摘要移出 git］Given autosave 或 closeout When 完成 Then `docs/history/` 有摘要且 `INDEX.md` 有一列，內容沒有秘密；收尾後 WIP 快照被清掉。
- **S11（bundle）**：Given 有對話與紀錄的專案 When `conversations bundle` Then `DATA_DIR/handover/<專案>-<日期>/` 有 README、摘要、時間軸、索引與逐字稿；`--encrypt` 產生 `.enc` 且沒有明文逐字稿。
- **S12（finish 提醒）**：Given 專案 When `finish` Then 提醒裡有 `conversations bundle`。
- **S13（平行測試）**：Given 兩個測試模組（一個失敗） When `test --parallel 2` Then 兩個都跑、結束碼非 0、列出失敗的測試。
- **S14（AST 檢查）**：Given 頂層 `app = FastAPI()`、寫入類 MCP 工具沒有 `confirm`、修改已 commit 的遷移檔 When `review_guard` Then 各自報出對應規則；`create_app()` 裡建立、有 `confirm` 的工具則不報。
- **S15（測試不改工作區）**：Given 母版 When 執行「母版通過自己的 check」測試 Then 工作區的 `git status` 不變。
- **S16（決策與待辦）**：Given 母版 When 讀 ADR-012 與 ROADMAP Then ADR-012 是 Proposed、ROADMAP 有三個新項目；ISSUE-006 已根治。

## 6. 未決問題

- copier 是否採用（ADR-012）、external 預設的試用專案：等使用者決定。

## 相關文件

- [ISSUE-033](../known-issues/033-closeout-skips-commit-in-external-mode.md)
- [ISSUE-034](../known-issues/034-parallel-tests-used-system-python.md)
- [ISSUE-035](../known-issues/035-wip-snapshot-cut-first-path.md)
- [SPEC-012](012-records-required-at-commit.md)
