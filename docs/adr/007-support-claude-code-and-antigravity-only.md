# ADR-007：只支援 Claude Code 與 Antigravity 兩個 Agent 工具

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-14
- **Agent**：`claude-code`
- **任務**：`-`（建立時沒有任務卡；新增此檔的 commit：58329de）
- **相關規格**：[SPEC-003](../specs/003-integrate-gemini-feedback.md) R8.27、S48、S49；相關決策：[ADR-004](004-global-dual-scope-skills-symlink.md)（兩個工具共用 skills 的軟連結）

## 1. 背景與問題

`AGENTS.md` 目前寫明它是 Claude Code、Gemini/Antigravity、Cursor、Windsurf、Copilot、Codex 六種工具的唯一規則來源；`agentctl sync` 預設為 Claude、Gemini、Copilot、Cursor、Windsurf 產生入口檔（`.agents/lib/project_config.py` 的 `[agents] adapters`）。

SPEC-003 階段 1 要加入依資料夾載入規則、開工 hook、skill 自動載入等功能。每多支援一種工具，這些功能都要多一套產生方式與測試，而且各工具的機制不同（有的沒有 skill、有的沒有 hook），規格裡也多出許多「不支援時怎麼辦」的分支。

使用者 2026-12-14 表示實際只使用 Antigravity 與 Claude Code。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A：維持六種工具 | 換工具時不用改母版 | 每個新功能要寫並測試多套產生方式；規格多出不支援時的備用做法；為用不到的工具付出維護成本 |
| **B：只支援 Claude Code 與 Antigravity** | 新功能只做兩套；兩者都能透過 ADR-004 共用同一組 skill；規格與入口檔更精簡 | 日後若改用其他工具，要再加回對應的產生方式 |
| C：保留六種，但新功能只做兩種 | 舊入口檔照常產生 | 其他工具拿到的規則和實際功能不一致，反而容易誤導 |

## 3. 決策與理由

採用**方案 B**。

1. 母版的新功能只針對 Claude Code 與 Antigravity 設計與測試。
2. 預設 `[agents] adapters` 改為 `["claude", "gemini"]`；`gemini` 產生的 `GEMINI.md` 給 Antigravity 讀。
3. 不再預設產生 Copilot、Cursor、Windsurf 的入口檔。已經存在的檔案不自動刪除：由 `agentctl sync --prune --dry-run` 列出，使用者確認後才刪除；`.github/workflows/` 等非入口檔不受影響。
4. 理由：使用者只用這兩個工具；兩者都支援 skill 且已透過 ADR-004 共用；少掉用不到的分支，規格、程式與每次對話載入的內容都更精簡。

## 4. 影響與代價

- **正面**：SPEC-003 R8.8、R8.16、R8.23 不必再為其他工具設計備用做法；`sync` 的產生邏輯與測試變少。
- **代價**：日後若改用 Cursor、Copilot 等工具，要以新 ADR 取代本 ADR，並在 `adapters` 加回對應項目、補上產生方式與測試。
- **要同步修改的地方**（依 SPEC-003 R8.27 實作）：
  - `.agents/lib/project_config.py` 預設 `adapters`
  - `.agents/bin/sync_agent_adapters.py`（新增 `--prune`）
  - `.agents/lib/tree_annotations.py`
  - `AGENTS.md` 開頭的支援工具說明
  - `docs/standards/MULTI_AGENT_COLLABORATION.md`
- **注意**：在 R8.27 實作完成前，`AGENTS.md` 開頭仍寫著六種工具；以本 ADR 為準。

## 相關文件

- [SPEC-009](../specs/009-framework-outside-project.md)
