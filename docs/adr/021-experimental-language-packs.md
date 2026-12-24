# ADR-021：go、rust、gas、mobile 附加模組標為實驗性

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：2026-12-24 第三次深度檢查

## 1. 背景與問題

2026-12-24 盤點各專案的 `[project] stack／addons`：api、web、db、ollama、evals 有專案在用；go、rust、gas（Google Apps Script）、mobile 沒有任何專案使用，卻和其他模組一樣要維護、要跑測試。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 移除 | 維護量最少 | 以後要用得從 git 歷史拿回 |
| B. 保留，標為實驗性 | 需要時還能用；維護預期清楚 | 程式仍在 |
| C. 全部保留 | 不用改 | 成本與價值不對等 |

## 3. 決策與理由

選 **B**（使用者 2026-12-24 決定）。`stack_config.EXPERIMENTAL` 列出這四個；建立專案時印警告、`describe_options` 標示「實驗性、未維護」；各自只保留一個產生測試（能建立、能通過自己的 check），不再做逐項功能測試。

## 4. 影響與代價

- 實驗性模組出問題時不擋發版，修不修看需要。
- 若之後一年仍沒人用，再考慮方案 A。

## 相關文件

- [SPEC-022](../specs/022-structural-hardening.md)
