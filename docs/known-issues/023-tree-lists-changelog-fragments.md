# ISSUE-023：The project tree listed CHANGELOG fragments and went stale after every commit

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-017`

## 1. 現象

發 v3.11.0 時 `release prepare` 停在「所有變更都已 commit」：`docs/architecture/PROJECT_TREE.md` 少列了上一個 commit 新增的片段檔。

- **錯誤訊息**：`❌ 所有變更都已 commit`；`git diff` 只有 PROJECT_TREE.md 多一行 `changelog.d/20261222T022227-acbc94.md`。
- **重現步驟**：`agentctl commit` 任一個會寫片段的修改，再執行 `agentctl tree`。
- **影響範圍**：每次 commit 後工作區都不乾淨，`finish --tag` 一定失敗；也違背 SPEC-008「commit 不改共用檔案」的目的。

## 2. 根本原因

`.agents/bin/update_tree.py` 的 `is_hidden()` 會列出 `changelog.d/` 裡的每個檔案；而 `auto_commit.py` 先執行 `refresh_generated_docs()`（含目錄樹）、後執行 `update_changelog()` 寫片段，所以 commit 進去的目錄樹永遠少了剛寫的片段。

## 3. 修正或規避方式

`is_hidden()` 不列出 `changelog.d/` 裡非 `_` 開頭的檔案（片段只存在到下次發版，不是專案結構），只列 `_TEMPLATE.md`。

## 4. 防回歸

`tests/test_spec008.py` 的 `CommitFragmentTest.test_commit_writes_a_fragment`（commit 後目錄樹不含片段檔名、工作區乾淨）。
