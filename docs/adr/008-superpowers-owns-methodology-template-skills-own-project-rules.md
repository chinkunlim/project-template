# ADR-008：方法論交給 superpowers，母版 skill 只寫本專案的做法

- **狀態**：Accepted
- **日期**：2026-12-15
- **Agent**：`claude-code`
- **任務**：`TASK-009`

## 1. 背景與問題

ADR-005 讓 superpowers 成為全域外掛（Claude Code 與 Antigravity 都有）。母版 skill 與它有 4 組看似重疊：`tdd-bugfix`↔`test-driven-development`、`multi-role-plan`↔`writing-plans`、`session-closeout`↔`finishing-a-development-branch`、`code-review-guard`↔`requesting-code-review`。重疊的描述每次對話都常駐，觸發條件相同時 Agent 可能兩套流程都跑。使用者決定：superpowers 完全涵蓋的就用 superpowers。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 刪掉 4 個母版 skill | 描述最少 | 失去 superpowers 沒有的功能（見下） |
| B. 逐組比對，只刪完全被涵蓋的部分 | 不重複也不遺漏 | 要維持「母版 skill 不寫方法論」的分工 |
| C. 維持現狀 | 不用改 | 重複描述、可能跑兩套流程 |

逐組比對（2026-12-15）：

| 母版 skill | superpowers | 涵蓋？ | superpowers 沒有的 |
|---|---|---|---|
| `tdd-bugfix` | `test-driven-development` | 方法完全涵蓋（更完整） | `tdd_runner.py` 離線樣本、載入 7 份測試與資料規範 |
| `multi-role-plan` | `writing-plans` | 否（互補） | 依 scope 的多角色要求與衝突交使用者決定、`agentctl plan`、規格 S 編號；writing-plans 是實作步驟 |
| `session-closeout` | `finishing-a-development-branch` | 否（不同事） | 文件更新、對話紀錄、交接看板、收工推送；後者只處理分支合併／PR |
| `code-review-guard` | `requesting-code-review` | 否（互補） | 確定性檢查（註解、分層、秘密、函式大小），`check` 與 pre-commit 依賴它；後者是派子 Agent 做語意審查 |

## 3. 決策與理由

採方案 B。

- `tdd-bugfix` 刪掉 TDD 方法（鐵律、循環），改寫成「本專案的測試做法」：樣本工具與規範載入；描述改成和 `superpowers:test-driven-development` 一起用，不再搶同一個觸發。
- 其他 3 個保留，因為 superpowers 沒有涵蓋。
- 分工原則：**方法論（怎麼做 TDD、怎麼除錯、怎麼寫計畫）由 superpowers 負責；母版 skill 只寫本專案的工具、路徑與規範**。之後新增或修改母版 skill 時照這個原則。
- superpowers 的 using-superpowers 已寫明使用者指示（AGENTS.md）優先於 skill，兩者沒有優先順序衝突。

## 4. 影響與代價

- `tdd-bugfix` 從 56 行縮到 37 行。
- 沒有安裝 superpowers 的電腦，`tdd-bugfix` 保留一句 TDD 鐵律作為底線。
- 同步修改：`.agents/skills/tdd-bugfix/SKILL.md`。

- 後續：[SPEC-004](../specs/004-release-safety-and-agent-efficiency.md) 階段 4 依這個分工檢查重疊的 skill。
- 後續（2026-12-15）：SPEC-004 R4.2 移除 `compliance-scanner` 與 `project-auditor`（功能已由 `agentctl check`／`scan`／`finish` 涵蓋，程式移到 `.agents/bin/`）；`agentctl update` 移除專案中未修改的檔案、修改過的封存到 `.agents/retired/`。
