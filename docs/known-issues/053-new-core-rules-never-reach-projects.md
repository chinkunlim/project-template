# ISSUE-053：母版新增的核心規則進不到已是新格式的專案 AGENTS.md

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`R-13`（v3.21.2 更新各專案後的驗證）

## 1. 現象

v3.21.2 修好 ISSUE-051 後，update_all 已在專案重跑 sync，deny 清單也送到了，但各專案的 `GEMINI.md` 仍沒有 RULE-CORE-017。

- **錯誤訊息**：沒有。
- **重現步驟**：更新一個 AGENTS.md 已有 `**RULE-CORE-NNN**` 編號（v3.7 之後建立或遷移過）的專案 → AGENTS.md 停在原本的核心規則（實測 video、ndhu、wk13 都停在 RULE-CORE-016）。
- **影響範圍**：所有已是新格式的專案。母版之後新增的核心規則（目前是 RULE-CORE-017）不會出現在專案的 AGENTS.md、CLAUDE.md（import AGENTS.md）、GEMINI.md（由 AGENTS.md 產生）。SPEC-019 R5 以為「ADR-013 的遷移會帶入 RULE-CORE-017」，這個假設是錯的。

## 2. 根本原因

`.agents/bin/update_framework.py` 的 `migrate_agents_md()` 只在 `agents_md.is_old_format()` 為真（規則區塊沒有任何 RULE-CORE 編號）時整份重寫 AGENTS.md；AGENTS.md 是專案自己的檔案（不在 framework.lock），新格式的專案沒有任何步驟會把新規則加進去。

## 3. 修正或規避方式

- `.agents/lib/agents_md.py` 新增 `add_missing_core_rules(old, new)`：找出母版會產生、但專案沒有的 `**RULE-CORE-NNN**` 行，依母版順序插在專案最後一條 RULE-CORE 後面；專案已有的規則行一律不改（專案可能改過措辭），找不到任何 RULE-CORE 行時不動。
- `update_framework.py` 新增 `add_core_rules()`，在 `migrate_agents_md()` 之後、sync 之前執行（預覽時說「會補上」），把 render 邏輯抽成共用的 `render_agents_md()`。

## 4. 防回歸

`tests/test_update_all_sync.py`：`AddCoreRulesTest`（只補缺的、位置正確、自訂措辭保留、重跑不變、沒有規則區塊不動），以及 `test_update_regenerates_the_projects_agent_files`（專案拿掉 RULE-CORE-017、改寫 RULE-CORE-002 後跑 update_all → RULE-CORE-017 補在 016 後面且 GEMINI.md 帶到、002 的自訂措辭保留）。
