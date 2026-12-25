# ISSUE-069：help 找不到建立新專案與遷移、推送排錯、13 個指令沒有說法

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-25
- **Agent**：`claude-code`
- **任務**：第四次深度檢查（PLAN-019 P1）

## 1. 現象

- **錯誤訊息**：`agentctl help 建立新專案`、`help 遷移` →「沒有符合」；`help 推送` 第一個結果是「發版並更新」。
- **重現步驟**：在母版執行上面三個指令；比對 `agentctl` 的 40 個子指令與說法表，13 個（audit、graph、inventory、migration、modules、resource、secrets、setup、sync、tree、update 等）沒有任何說法。
- **影響範圍**：AI 依 AGENTS.md §1 用 `help <說法>` 找指令時找不到或找錯；母版專用的說法（「（母版）」）也出現在每個子專案的 help 裡。ISSUE-060 修過同一類問題，但沒有防止再漏的測試。

## 2. 根本原因

`.agents/bin/docs_tool.py` 的 `INTENTS` 靠人工維護，新增指令時沒有檢查；`print_help()` 依表格順序輸出符合的列，命令文字裡剛好有「推送」的列排在真正的推送列前面；沒有依專案過濾母版專用的列。

## 3. 修正或規避方式

- 補上 16 列說法（建立新專案、遷移、秘密、回退更新、專案健康、取消工作與 11 個缺少的指令）（Refs: ISSUE-069）。
- `match_rank()`：完全相同的說法排第一，其次是說法包含，最後才是只符合命令文字。
- `visible_rows()`：標「（母版）」的列只在有 `src/project_template` 的母版顯示。
- 測試要求每個 agentctl 指令（hook 入口 `guard` 與 `help` 除外）都有說法，之後新增指令忘了補會直接失敗。

## 4. 防回歸

`tests/test_issue069.py`：`HelpCoverageTest`（`test_every_command_has_a_phrase`、`test_common_words_find_the_right_row_first`、`test_template_rows_are_hidden_in_projects`）

## 相關文件

- [ISSUE-071](071-template-only-commands-shipped.md)
