# ISSUE-060：agentctl help 對使用者最常說的「發版並更新」「更新各專案」給錯指令

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

help 發版並更新 回 status/quick/task create；help 更新各專案 回 hub graphify，都不是 release ship 加 update_all

- **錯誤訊息**：TODO（貼上完整訊息或 log 片段）
- **重現步驟**：TODO
- **影響範圍**：TODO

## 2. 根本原因

`help` 的說法對照表沒有「發版並更新」「更新各專案」這類說法；比對到字面最接近的「開工」「新工作」與 hub 指令。

## 3. 修正或規避方式

`.agents/bin/docs_tool.py`：
- 真正的根因：`print_help()` 用整段說法做子字串比對，沒有一列符合時**默默印出整張表**，前幾列（開工、小改動、新工作）看起來就像答案。
- `phrase_matches()`：每個說法（以 、 和括號切開）各自比對，使用者的話包含它或被它包含都算。
- 沒有符合時印 `docs.help_no_match`，只列共用字最多的 5 列（`closest_rows()`）。
- 新增「發版並更新」「更新各專案」兩列（標明在母版用）；「推送」加進推送那一列。

## 4. 防回歸

`tests/test_issue060.py` 的 `HelpPhraseTest`。

## 相關文件

- [ISSUE-069](069-help-misses-commands.md)
