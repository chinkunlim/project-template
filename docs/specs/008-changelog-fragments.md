# SPEC-008：CHANGELOG 片段檔與不再每次變動的交接看板

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-22
- **相關任務 / ADR**：TASK-017 / [ADR-010](../adr/010-changelog-fragments.md)（Accepted）
- **工作規模**：module（理由：改 `commit`、`finish --tag`、`scale set` 寫 CHANGELOG 的方式與交接看板的內容；不改分層與安裝流程；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

每次 commit 都改 `CHANGELOG.md` 的 Unreleased 段落與交接看板的即時區（時間、最新 commit），最近 12 個 commit 全部改到這兩個檔案。兩個 session 或兩個 Agent 平行工作時，合併一定衝突；每個 diff 也多了不相干的變動。

成功的樣子：一般 commit 只新增一個自己的片段檔，不改任何共用檔案；交接看板只在任務狀態改變時才變；發版時片段合併進正式的 CHANGELOG。

## 2. 使用情境

- 兩個 session 各自 `agentctl commit`：各新增 `changelog.d/<時間>-<亂數>.md`，合併時沒有衝突。
- 發版：`agentctl finish --tag` 把片段與舊的 Unreleased 內容一起寫進 `## [X.Y.Z]`，刪除片段檔，放在同一個發版 commit。
- 開工：`agentctl status` 顯示分支、最新 commit（讀取當下產生）與看板上的任務；檔案裡的看板不再記這些會變的欄位。

## 3. 需求

- **R1**：`commit` 不再改 `CHANGELOG.md`，改成新增一個片段檔 `changelog.d/<UTC 時間>-<6 碼亂數>.md`，內容是 `### <分類>` 加一行 `- <摘要>`。`--bump none` 不寫片段。commit 失敗時片段檔一起移除。
- **R2**：`scale set` 的 CHANGELOG 紀錄同樣寫成片段。
- **R3**：`finish --tag` 把片段和既有 `## [Unreleased]` 的內容合併成新版本段落（同分類放在一起），刪除片段檔並放進發版 commit；版本檢查失敗時片段檔原封不動。
- **R4**：所有判斷「有沒有未發布的變更」與自動升版幅度的地方（`finish` 檢查、`--bump auto`、完整性審計）都把片段算進去。
- **R5**：`changelog.d/_TEMPLATE.md` 說明用途與格式（整個專案只有根目錄一份 README）；讀取片段時略過 `_` 開頭的檔案與非 `.md` 檔。格式不對的片段讓 `finish --tag` 停下並列出檔名，不猜內容。
- **R6**：交接看板寫進檔案的即時區只放任務表（只在任務指令時改變），不再寫更新時間、最近操作 Agent、分支、最新 commit；`commit` 與發版 commit 不再改看板。`agentctl status` 讀取時才產生分支與最新 commit。
- **R7**：原本「有 commit 沒更新看板」的提醒（SPEC-003 R1.9 的目的：抓出沒用 `agentctl commit` 的 commit）改成：自最近一個 tag 起，沒有 `Agent:` trailer 的非合併 commit 列為 WARN。
- **R8**：新專案帶 `changelog.d/_TEMPLATE.md`；既有專案不需遷移，第一次 commit 自動建立資料夾，舊的 Unreleased 內容在下次發版時一起合併。

### 不做 (Out of scope)

- 不改交接看板的時間軸（任務事件仍寫入，次數少，衝突機率低）。
- 不改 `release_tag.py` 讀取版本段落的方式（發版後 CHANGELOG 格式不變）。
- 不引入 towncrier 等外部套件（格式只有兩行，自己讀寫比加依賴簡單）。

## 4. 介面 / API

片段檔範例 `changelog.d/20261222T101500-a1b2c3.md`：

```markdown
### Added
- feat(agent): add changelog fragments (TASK-017, by `@claude-code`)
```

`.agents/lib/changelog_fragments.py`：`write_fragment(root, section, line) -> Path`、`read_fragments(root) -> list[Fragment]`、`pending_entries(root, text) -> dict[str, list[str]]`、`merge_into(root, text) -> tuple[str, list[Path]]`、`FragmentError`。

## 5. 驗收標準 (BDD Given / When / Then)

- **S1（commit 寫片段）**：
  - **Given** 一個新專案與一個新的程式檔
  - **When** `agentctl commit`
  - **Then** commit 包含一個新的 `changelog.d/*.md`，`CHANGELOG.md` 沒有改變
- **S2（不寫片段）**：
  - **Given** 只改了任務卡或交接檔
  - **When** `agentctl commit`（推斷為 `--bump none`）
  - **Then** 沒有新的片段檔
- **S3（commit 失敗會清掉片段）**：
  - **Given** 新檔案裡有 token
  - **When** `agentctl commit` 被秘密掃描擋下
  - **Then** 沒有留下片段檔，`CHANGELOG.md` 不變
- **S4（發版合併）**：
  - **Given** 兩個片段（一個 Added、一個 Fixed）與 Unreleased 裡一行舊的 Changed
  - **When** `finish.release(config, "auto")`
  - **Then** `## [0.2.0]` 同時有三行且依分類排列、片段檔已刪除並在發版 commit 裡、升版幅度是 minor、工作區乾淨
- **S5（格式錯誤）**：
  - **Given** 一個沒有 `### ` 標題的片段
  - **When** 合併
  - **Then** 拋出 `FragmentError` 並列出檔名，CHANGELOG 與片段檔都不變
- **S6（範本被略過）**：
  - **Given** `changelog.d/_TEMPLATE.md` 與一個片段
  - **When** `read_fragments`
  - **Then** 只回傳那一個片段
- **S7（未發布判斷算進片段）**：
  - **Given** Unreleased 是空的、有一個 Added 片段
  - **When** `pending_entries` 與 `release_bump`
  - **Then** 回傳那一行，升版幅度為 minor
- **S8（看板不隨 commit 變動）**：
  - **Given** 有交接看板的新專案
  - **When** 連續兩次 `agentctl commit`
  - **Then** `LATEST.md` 沒有改變，看板不含「最新 Git Commit」與「最後更新時間」
- **S9（status 讀取時產生）**：
  - **Given** 同上
  - **When** `agentctl status`
  - **Then** 輸出含目前分支與最新 commit 的摘要
- **S10（沒有署名的 commit）**：
  - **Given** 一個用 `git commit` 直接提交、沒有 `Agent:` trailer 的 commit
  - **When** `scan_compliance` 的紀錄檢查
  - **Then** 提醒列出那個 commit；用 `agentctl commit` 提交的不會被列出
- **S11（scale set 寫片段）**：
  - **Given** 新專案
  - **When** `agentctl scale set module --reason 測試`
  - **Then** 有一個 Changed 片段，`CHANGELOG.md` 不變
- **S12（新專案）**：
  - **Given** 建立新專案
  - **When** 查看 `changelog.d/`
  - **Then** 有 `_TEMPLATE.md`，沒有第二份 README

## 6. 未決問題

- 無。

## 相關文件

- [ISSUE-020](../known-issues/020-surgical-counts-deleted-functions.md)
- [ISSUE-023](../known-issues/023-tree-lists-changelog-fragments.md)
- [SPEC-011](011-collaboration-and-records.md)
- [ISSUE-011](../known-issues/011-commit-does-not-refresh-handoff-board.md)
- [ISSUE-014](../known-issues/014-framework-lock-timestamp-not-idempotent.md)
- [SPEC-007](007-rules-by-tools-and-noun-verb-cli.md)
