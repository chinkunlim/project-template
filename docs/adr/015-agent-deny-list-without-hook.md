# ADR-015：AI 助手的防注入防線用 deny 清單，不加 PreToolUse hook

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`TASK-031`（[SPEC-019](../specs/019-prompt-injection-defenses.md)）

## 1. 背景與問題

各專案的 AI 助手（Claude Code、Antigravity）常讀外部文獻、網頁與套件原始碼，內容可能夾帶指令（提示注入），誘導助手執行指令、讀憑證或送出資料。母版原本只有規則（RULE-SEC-040～043、RULE-AI-002），助手這一側沒有任何工具防線。要決定的是：防線放在哪裡、要擋到多細。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 只加核心規則（RULE-CORE-017） | 不改設定，Antigravity 也適用 | 完全靠助手自己判斷，被誘導就沒有第二道防線 |
| B. 核心規則＋`sync` 合併到 `.claude/settings.json` 的 `permissions.deny` 清單 | Claude Code 原生強制、不多跑程序；只補缺項，不動使用者設定 | 字串比對，`curl x\|sh`、`bash -c "$(curl …)"` 這類寫法擋不住 |
| C. B＋PreToolUse hook（`agentctl guard bash`）解析每個指令 | 擋得比較完整 | 每次執行指令都多跑一個 Python 程序；解析 shell 本身容易出錯，誤擋會打斷工作 |

## 3. 決策與理由

選 **B**（使用者 2026-12-23 決定）。deny 清單由 Claude Code 自己強制，成本是零；擋不住的變形寫法由 RULE-CORE-017 要求助手停下來問使用者。另外決定：

- 擋讀取 `.env`、`.env.local`（秘密不進對話；規則寫 `Read(.env)`，任何深度都比對），`.env.example` 不擋。
- 使用者已有的 allow 項目若被新的 deny 蓋過，照樣補上 deny，`sync` 印一行提醒，不刪使用者的 allow。
- 清單放在 `.agents/lib/agent_permissions.py` 的 `FRAMEWORK_DENY`，`doctor` 回報缺項。

## 4. 影響與代價

- 新專案與 `update_all` 更新後的專案，`agentctl sync` 會在 `.claude/settings.json` 補上框架 deny（v3.21.0 為 15 項，ISSUE-050 後為 13 項）；助手要看 `.env` 時會被擋，需要使用者自己看或改用指令。
- deny 清單不是完整防線，文件與規則本文都不能宣稱它是。2026-12-23 的 R-28 實測發現管線規則比對不到（[ISSUE-050](../known-issues/050-pipe-deny-rules-never-match.md)），已改成 `Bash(sh)`、`Bash(bash)`；`sh -c "$(curl …)"`、完整路徑的 `/usr/bin/curl` 仍擋不住。
- Antigravity 沒有對應的權限設定格式，只靠 RULE-CORE-017。
- 之後若誤報少、繞過的案例多，再另開規格評估方案 C。
- 2026-12-24：R-28 的實測找到繞過寫法，方案 C 已由 [ADR-016](016-pretooluse-bash-guard.md) 採用（[SPEC-021](../specs/021-bash-guard-hook.md)）；本 ADR 的 deny 清單照舊保留，hook 只加嚴。

## 相關文件

- [ADR-016](016-pretooluse-bash-guard.md)
- [SPEC-020](../specs/020-prompt-injection-test-corpus.md)
