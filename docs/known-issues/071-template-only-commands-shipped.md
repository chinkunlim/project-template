# ISSUE-071：母版專用的 probe 指令與說法被送進子專案

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-25
- **Agent**：`claude-code`
- **任務**：第四次深度檢查（PLAN-019 P2）

## 1. 現象

- **錯誤訊息**：在子專案執行 `agentctl probe` →「❌ probe 只能在母版使用」。
- **重現步驟**：`ls <子專案>/.agents/bin/probe_cmd.py`（chhskel、junior、literature-parser、ndhu、video 都有）；子專案的 `agentctl --help` 與 `help 新專案` 列出母版專用的指令與說法。
- **影響範圍**：子專案的 AI 看到用不了的指令，浪費上下文，也可能照著執行；graphify 也因此出現「框架 → 產品」的反向依賴（`probe_cmd` → `scaffold_project`）。

## 2. 根本原因

`.agents/lib/framework_install.py` 的 `framework_file_map()` 把 `.agents/bin/` 整個資料夾送出，沒有母版專用清單；`agentctl` 的子指令說明與 `docs_tool.INTENTS` 也不分專案。

## 3. 修正或規避方式

- `framework_install.TEMPLATE_ONLY`：`probe_cmd.py` 不再送出；`update` 會把子專案沒改過的舊檔刪除（ADR-013 的退役流程）（Refs: ISSUE-071）。
- `agentctl --help` 不列出腳本不存在或非母版的 `probe`；`help` 說法表的「（母版）」列只在母版顯示（ISSUE-069 的 `visible_rows`）。

## 4. 防回歸

`tests/test_issue071.py`：`TemplateOnlyTest`（`test_not_in_the_file_map`、`test_project_does_not_list_probe`）
