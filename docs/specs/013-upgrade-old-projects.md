# SPEC-013：舊專案升級不再卡關：退役檔自動處理、AGENTS.md 換新格式、專案自己的問題另列

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-22
- **相關任務 / ADR**：TASK-023 / [ADR-013](../adr/013-update-removes-retired-files-and-migrates-agents-md.md)；ROADMAP R-12
- **工作規模**：system（理由：改所有既有專案的框架更新流程 `update_framework`、`update_all`；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

2026-12-22 用 `update_all --apply` 把 5 個 v3.6.0 專案更新到 v3.13.1，5 個都因 `agentctl check` 不通過而沒有 commit，只好全部還原。在專案複本重現（chhskel_teacher）後，失敗有四種來源：

1. 母版已刪除的三份規範檔（`ARCHITECTURE_RULES.md`、`CODING_PRINCIPLES.md`、`TESTING_AND_QUALITY.md`）留在專案：更新器只「列出、不刪」，`docs lint` 因它們不在 `STANDARDS.md` 索引而失敗。
2. `AGENTS.md` 是 v3.6 的舊格式（15 KB，規則用 `1. **…**` 編號）：超過 4000 字上限。
3. 從母版複製來的 `rules.lock.json` 登記了 `RULE-CORE-001～016`，舊格式 `AGENTS.md` 沒有這些編號，`docs lint` 把它們當成「[人工] 規則被刪除」（6 個錯誤）。
4. 專案自己的程式問題：分層違規（`graph`）、未宣告的依賴（`imports`）。這些是專案該修的，不是更新造成的，卻讓整個更新不能 commit。

成功的樣子：同樣的 `update_all --apply` 讓沒有衝突的專案都更新並 commit；1–3 由更新器自動處理；4 寫進該專案的 ROADMAP，留給專案自己修。

## 2. 使用情境

- 使用者在母版執行 `python3 scripts/update_all.py --apply`（或網頁／MCP 的「更新所有專案」，它們呼叫同一支程式），一次更新所有 v3.6 專案。
- Agent 在單一專案執行 `agentctl update --from <母版>`：退役檔與 AGENTS.md 的處理一樣會發生。
- 更新後，Agent 在專案開工時從 `status --brief` 的 ROADMAP 看到「更新後待修的檢查」並處理。

## 3. 需求

- **R1**：母版已移除的框架檔（`framework.lock` 有、母版的檔案清單沒有、專案裡還在）：內容和安裝時的雜湊相同就刪除（git 歷史保留）；專案改過就搬到 `.agents/retired/<原路徑>`，不丟棄修改（RULE-DATA-008，同 skill 退役的做法）。`--dry-run` 只說「會刪除／會封存」。
- **R2**：`AGENTS.md` 的規則區段（`RULES_START`～`RULES_END`）沒有任何 `**RULE-CORE-NNN**` 時視為舊格式：原檔封存到 `.agents/retired/AGENTS.v<舊版本>.md`，用母版的新格式重寫，保留專案名稱與第一段說明（`> …`）與 `[project]` 的語言設定（同新專案的產生方式）。訊息列出舊檔有、新格式沒有的章節標題，提醒把專案專屬內容搬到 `PROJECT_RULES.md`。已是新格式的 `AGENTS.md` 不動。
- **R3**：產生 `AGENTS.md` 的範本與函式只有一份，放在框架函式庫（`.agents/lib/agents_md.py`，只用標準函式庫）；新專案產生器（`packs/project_docs.py`）與更新器都用它。
- **R4**：`rules.lock.json` 維持是框架檔、由母版複製，不在專案內重建：R2 之後專案的 `AGENTS.md` 就有 lock 登記的 `RULE-CORE` 編號；在專案重建會讓它的雜湊和母版不同，下次更新被當成「專案改過」。
- **R5**：`update_all --apply` 更新後用 `agentctl check --json` 判斷：失敗的檢查都屬於專案自己的程式（`code-review-guard`、`graph`、`imports`、`lint`、`typecheck`、`dbcheck`）時，照樣 commit 框架更新，並在該專案的 `docs/ROADMAP.md` 新增一項「更新到 vX 後 check 未通過：<檢查名稱與第一行原因>」（同一個 commit；沒有 ROADMAP 時從框架範本建立）。之前更新加入、還沒結束的項目問題相同時沿用它不新增；問題不同時新增一項並把舊的標「被取代」（ISSUE-041）。其他檢查失敗（框架或文件檢查）維持不 commit。`check` 無法執行或輸出不是 JSON 時也不 commit。
- **R6**：更新結果表的狀態寫明哪一種：「✅ 已更新並 commit」、「✅ 已更新並 commit；專案程式有 N 項檢查待修（ROADMAP R-NN）」、「⚠️ 已更新，但框架檢查 <名稱> 未通過，未 commit」。

### 不做 (Out of scope)

- 不自動修專案自己的程式（分層違規、未宣告依賴）：只列進 ROADMAP。
- 不自動把舊 `AGENTS.md` 的專案專屬內容搬到 `PROJECT_RULES.md`：哪些是專案自己的規則要人判斷；舊檔封存並列出章節。
- 不處理 notebooklm-batch-studio 的 7 個雙方都改過的檔案（R-13 人工合併）。
- 不推送任何專案。

## 4. 介面 / API

- `update_framework.retire_files(root, lock_files, removed, sha256_of, dry_run) -> list[str]`：R1，回傳給使用者的訊息。
- `update_framework.migrate_agents_md(root, template_dir, old_version, dry_run) -> list[str]`：R2。
- `agents_md.build_agents_md(project_name, description, languages) -> str`、`agents_md.is_old_format(text) -> bool`：R2、R3。
- `update_all.split_failures(check_json) -> tuple[list[str], list[str]]`：R5，回傳（專案程式的失敗、其他失敗），每項是 `名稱：第一行原因`。

## 5. 驗收標準 (BDD Given / When / Then)

- **S1（沒改過的退役檔刪除）**：
  - **Given** 專案的 lock 記錄了一個框架檔、母版已沒有它、專案裡的內容和 lock 雜湊相同
  - **When** 執行更新
  - **Then** 檔案被刪除，訊息說明已移除
- **S2（改過的退役檔封存）**：
  - **Given** 同上，但專案改過那個檔案
  - **When** 執行更新
  - **Then** 檔案搬到 `.agents/retired/<原路徑>`，內容不變；`--dry-run` 時兩種情況都不動檔案，只列出「會刪除／會封存」
- **S3（舊格式 AGENTS.md 換新）**：
  - **Given** `AGENTS.md` 的規則區段只有 `1. **…**` 舊編號
  - **When** 執行更新
  - **Then** 新 `AGENTS.md` 有 `RULE-CORE-001`～`016`、保留專案名稱與說明、不超過 4000 字；舊檔在 `.agents/retired/AGENTS.v<舊版本>.md`；訊息列出舊檔多出的章節
- **S4（新格式 AGENTS.md 不動）**：
  - **Given** `AGENTS.md` 已有 `**RULE-CORE-001**`
  - **When** 執行更新
  - **Then** `AGENTS.md` 一個字都不變
- **S5（只有一份範本）**：
  - **Given** 新專案產生器與更新器
  - **When** 各自產生 `AGENTS.md`（同樣的名稱、說明、語言）
  - **Then** 內容相同
- **S6（專案程式的失敗不擋更新）**：
  - **Given** 更新後 `check --json` 只有 `graph`、`imports` 失敗
  - **When** `update_all --apply`
  - **Then** 框架更新與新的 ROADMAP 項目在同一個 commit；狀態寫「專案程式有 2 項檢查待修（ROADMAP R-NN）」
- **S7（框架檢查失敗仍不 commit）**：
  - **Given** 更新後 `docs lint` 失敗，或 `check` 的輸出不是 JSON
  - **When** `update_all --apply`
  - **Then** 不 commit，狀態寫出未通過的檢查
- **S8（舊專案更新後文件檢查通過）**：
  - **Given** 母版產生的專案，換上 v3.6 格式的 `AGENTS.md`，lock 記錄著一份退役規範檔
  - **When** 用母版更新並執行 `docs lint`
  - **Then** 退役檔已移除、舊 `AGENTS.md` 已封存、`docs lint` 沒有錯誤。人工驗收（2026-12-22）：chhskel_teacher（v3.6.0）的 git 複本更新後，`agentctl check` 只剩 `graph`、`imports` 兩項專案自己的問題（原本 `docs lint` 10 個錯誤）

## 6. 未決問題

- 無。

## 相關文件

- [ADR-012](../adr/012-evaluate-copier-for-template-updates.md)（專案改過的框架檔用三方合併）
- [ISSUE-038](../known-issues/038-migrated-agents-md-links-missing-integrations.md)
- [ISSUE-039](../known-issues/039-roadmap-item-shows-banner-not-finding.md)
- [ISSUE-040](../known-issues/040-spec013-test-literal-matches-release-version.md)
