# ISSUE-038：舊專案換新格式 AGENTS.md 後，連到專案沒有的 docs/INTEGRATIONS.md

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-023`

## 1. 現象

在 video-studio（v3.6.0、`addons = ["api"]`）的 git 複本執行 `update_all --apply`：更新器把 `AGENTS.md` 換成新格式後，`docs lint` 不通過，更新沒有 commit。

- **錯誤訊息**：`docs lint：❌ AGENTS.md 的連結指向不存在的檔案：docs/INTEGRATIONS.md`
- **重現步驟**：v3.6 的 api 專案（沒有 `docs/INTEGRATIONS.md`）執行框架更新，再執行 `agentctl check`
- **影響範圍**：有 `api` 附加元件、但建立時還沒有 `docs/INTEGRATIONS.md` 的舊專案（SPEC-013 R2 的遷移）

## 2. 根本原因

`.agents/bin/update_framework.py` 的 `migrate_agents_md` 把 `[project]` 的 stack＋addons 原樣交給 `agents_md.build_agents_md`；只要有 `api`，RULE-CORE-013 就加上 `docs/INTEGRATIONS.md` 的連結。新專案建立時一定會產生那個檔案，但 v3.6 以前的專案沒有，所以遷移後的 `AGENTS.md` 有斷鏈。

## 3. 修正或規避方式

`migrate_agents_md` 在專案沒有 `docs/INTEGRATIONS.md` 時不傳 `api`，`AGENTS.md` 就不連到它（`Refs: ISSUE-038`）；有這個檔案的專案照常有連結。

## 4. 防回歸

tests/test_spec013.py::MigrateAgentsMdTest.test_link_only_to_files_the_project_has
