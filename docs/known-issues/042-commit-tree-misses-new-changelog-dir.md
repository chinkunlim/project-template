# ISSUE-042：第一次建立 changelog.d 的 commit，目錄樹沒有列出它

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

CI of literature-parser, ndhu-course-rush and wk13 failed 'directory tree not in sync' after the v3.14.3 update: the first agentctl commit created changelog.d/_TEMPLATE.md after it had refreshed PROJECT_TREE.md

- **錯誤訊息**：CI `Directory tree is committed and up to date`：`❌ 目錄樹尚未同步，請執行：python3 scripts/agentctl.py tree`
- **重現步驟**：從 v3.6 更新上來、沒有 `changelog.d/` 的專案，用 `agentctl commit` 提交一個會寫變更片段的修改，再在乾淨的 checkout 執行 `agentctl tree`。
- **影響範圍**：舊專案第一次寫變更片段的那個 commit；本機的 `check` 看得到資料夾所以會通過，只有 CI 失敗。literature-parser、ndhu-course-rush、wk13、chhskel_teacher 已各補一個目錄樹 commit。

## 2. 根本原因

`.agents/bin/auto_commit.py` 的 `main()` 先呼叫 `refresh_generated_docs()` 產生目錄樹，之後 `update_changelog()` 才透過 `write_fragment()` 建立 `changelog.d/_TEMPLATE.md`。資料夾不存在時，commit 進去的 `PROJECT_TREE.md` 少了它。新專案由 scaffold 建好資料夾，所以之前的測試沒有遇到。

## 3. 修正或規避方式

`update_changelog()` 回傳的檔案包含新的 `changelog.d/_TEMPLATE.md` 時，再跑一次 `refresh_generated_docs()`，把變動的產生檔一起 commit（程式註解有 ISSUE-042）。

## 4. 防回歸

tests/test_spec008.py::CommitFragmentTest.test_first_fragment_folder_is_in_the_committed_tree
