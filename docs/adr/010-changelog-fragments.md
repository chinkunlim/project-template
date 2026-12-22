# ADR-010：CHANGELOG 改用每個變更一個片段檔

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-016`

## 1. 背景與問題

每次 commit 都改 CHANGELOG.md 與交接看板（最近 12 個 commit 全部改到），多個 Agent 或平行 session 同時工作時會衝突，也讓每個 diff 多出雜訊。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 維持現狀：每次 commit 改 `CHANGELOG.md` 的 Unreleased | 不用改 | 平行工作必衝突；每個 diff 都多一個檔案 |
| B. 每個變更一個片段檔 `changelog.d/`，發版時合併 | 不會衝突；發版時才產生正式內容 | 要改 commit、finish、release 與更新流程 |
| C. 發版時從 commit 訊息產生 CHANGELOG | 不必維護任何檔案 | commit 訊息品質決定 CHANGELOG 品質；無法事後潤飾 |

## 3. 決策與理由

選 B（2026-12-22 使用者決定）：每個變更寫一個 `changelog.d/<時間>-<亂數>.md` 片段，`finish --tag` 時合併進 `CHANGELOG.md` 並刪除；交接看板的即時區不再寫分支與最新 commit，改由 `agentctl status` 讀取時產生。規格見 SPEC-008。

## 4. 影響與代價

需要改 auto_commit、finish、release 與既有專案的更新流程；既有的 Unreleased 段落要能和片段並存一段時間。

## 相關文件

- [SPEC-007](../specs/007-rules-by-tools-and-noun-verb-cli.md)
- [SPEC-008](../specs/008-changelog-fragments.md)
