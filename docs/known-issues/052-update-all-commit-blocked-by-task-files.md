# ISSUE-052：專案有進行中的任務卡時，update_all 的 commit 被擋下

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`R-13`

## 1. 現象

update_all 在 gemini-notebook-study-studio 連續兩次（v3.21.0、v3.21.1）回報「已更新，但 commit 失敗（看 pre-commit 訊息）」，只好手動用 `--paths` 提交框架檔。

- **錯誤訊息**（在專案重跑同一個 commit）：`❌ 這些未提交的檔案屬於其他 Agent 進行中的任務，沒有 commit…  • TASK-002 (@claude-code) ➔ .agents/framework.lock`
- **重現步驟**：專案有一張別的 Agent 進行中的任務卡，`paths` 涵蓋 `.agents` → 跑 update_all。
- **影響範圍**：有長期進行中任務卡的專案，每次框架更新都要人工補 commit；update_all 的訊息也沒說原因。

## 2. 根本原因

`src/project_template/services/update_all.py` 的 `_apply()` 以 `agentctl commit --agent update_all` 提交，沒有指定路徑。`auto_commit.py` 在沒有 `--paths`／`--task` 時會檢查 `foreign_files_block()`：改到的檔案落在別的 Agent 進行中任務卡的 `paths` 內就拒絕 commit。update_all 本身就是另一個 Agent，所以只要任務卡涵蓋框架檔就一定被擋。

## 3. 修正或規避方式

`_apply()` 的 commit 加 `--force-all`。安全的理由：update_all 只更新乾淨的專案（有未 commit 修改的會略過），所以 commit 時的所有改動都是這次更新產生的，不會夾帶別人做到一半的修改。

## 4. 防回歸

`tests/test_update_all_sync.py::test_open_task_card_does_not_block_the_commit`：專案先建立 `other-agent` 的任務卡（paths 含 `.agents`、`docs`）並提交，再跑 update_all → 回報「已更新並 commit」，最新 commit 是框架更新。
