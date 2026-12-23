# ADR-011：框架放在專案外的每版共用快取，不再複製進每個專案

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-016`

## 1. 背景與問題

每個專案都帶著約 1.5 萬行的 .agents/bin 與 .agents/lib，Agent 搜尋時一直搜到框架程式、圖譜被灌水，更新要逐檔比對。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 維持現狀：框架檔案複製進每個專案，`agentctl update` 比對更新 | 離線可用；每個專案自帶 | 每個專案約 1.5 萬行框架程式；搜尋與圖譜被灌水；更新要逐檔比對 |
| B. `uv tool install` 安裝框架指令，專案只留設定與薄啟動器 | 專案乾淨；更新只換版本 | 要改安裝、更新、CI、hooks；需要 uv 與一次網路 |
| C. 框架放在 git submodule | 版本跟著 repo | submodule 對使用者與 Agent 都容易出錯 |

## 3. 決策與理由

選 B 的目標（框架不放進專案、版本由 `framework.lock` 鎖定），發佈方式在 2026-12-22 依使用者決定修訂為「啟動檔＋每個版本一份共用快取」，不用 `uv tool install`：

- `uv tool install` 一台電腦只有一個版本，鎖在不同版本的專案會互相衝突。
- 專案的 `scripts/agentctl.py` 依 `framework.lock` 的版本，從 `[framework] source`（母版 repo 的本機路徑或 GitHub，公開）取出那個 tag 的框架檔案到 `~/.cache/agentctl/<版本>/`；第一次之後離線可用，多個版本並存。框架只用標準函式庫，不需要虛擬環境。這是 Gradle Wrapper、pre-commit 處理同一個問題的做法。
- 新專案預設仍是 `vendored`（複製進專案）；`external` 模式在母版與一個真實專案驗證後，再決定是否改預設。

## 4. 影響與代價

要改啟動檔、hooks、更新流程與 CI；框架腳本改用 `AGENTCTL_PROJECT_ROOT` 決定專案位置。第一次取得某個版本需要能讀到母版 repo；讀不到時清楚說明，或切回 `vendored`。規格見 SPEC-009。

## 相關文件

- [SPEC-007](../specs/007-rules-by-tools-and-noun-verb-cli.md)
- [SPEC-009](../specs/009-framework-outside-project.md)
- [SPEC-010](../specs/010-rules-at-the-right-moment.md)
- [ADR-014](014-external-mode-by-default.md)
- [SPEC-018](../specs/018-external-mode-by-default.md)
