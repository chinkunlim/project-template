# ADR-011：框架改成 uv tool 安裝的指令，不再複製進每個專案（草稿）

- **狀態**：Proposed <!-- Proposed | Accepted | Superseded by ADR-NNN -->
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

草稿：框架打包成可用 uv tool install 安裝的指令（agentctl），專案只保留 .agents/project.toml、任務卡、交接與 hooks 的薄啟動器；版本由 framework.lock 鎖定。等使用者決定。

## 4. 影響與代價

要改安裝、更新、CI 與 hooks；沒有網路或沒有 uv 的電腦要有備援；既有專案需要遷移步驟。

## 相關文件

- [SPEC-007](../specs/007-rules-by-tools-and-noun-verb-cli.md)
