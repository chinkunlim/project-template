# ADR-022：對話自動存檔摘要只留本機，不進 git

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：2026-12-24 第三次深度檢查

## 1. 背景與問題

母版與各專案的 repo 都是公開的。PreCompact／SessionEnd 的自動存檔把對話摘要寫進 git 追蹤的 `docs/history/`，推送後專案的目標與下一步就公開了；只有收工才提交，對話沒收工就留下未提交檔，讓 update_all 略過專案（ISSUE-059）。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 只留本機（.gitignore，已追蹤的移出 git） | 不公開；工作區不再被存檔弄髒 | 換電腦看不到舊摘要（逐字稿本來就只在本機） |
| B. 繼續 commit | 交接紀錄在 git | 公開、會卡住更新 |
| C. 只記標題 | 公開內容較少 | 仍會弄髒工作區 |

## 3. 決策與理由

選 **A**（使用者 2026-12-24 決定）。`docs/history/` 加進框架管理的 `.gitignore` 區塊；`sync` 遇到已追蹤的 `docs/history/` 檔案時 `git rm --cached`（本機檔案保留）；交接改看 `.agents/handoff/LATEST.md`（照舊在 git）。

## 4. 影響與代價

- update_all 的 ISSUE-059 處理（先提交存檔）保留給舊版專案，之後不再觸發。
- 已推送到 GitHub 的舊摘要仍在 git 歷史裡；要從歷史抹除需要改寫歷史，這次不做。

## 相關文件

- [SPEC-011](../specs/011-collaboration-and-records.md)
