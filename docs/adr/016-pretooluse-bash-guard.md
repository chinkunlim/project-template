# ADR-016：用 PreToolUse hook 解析 Bash 指令，補 deny 清單擋不住的寫法

- **狀態**：Accepted <!-- Proposed | Accepted | Superseded by ADR-NNN -->
- **日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：ROADMAP R-29（[ADR-015](015-agent-deny-list-without-hook.md) 的後續；R-28 實測找到繞過寫法）

## 1. 背景與問題

ADR-015 選了「核心規則＋`.claude/settings.json` deny 清單」，把 hook（方案 C）留到「實際遇到繞過再決定」。R-28 在真的 session 實測後，確認 deny 清單擋不住這些寫法（Claude Code 文件也明寫 deny 規則不是安全邊界）：

- `sh -c "$(curl …)"`、`bash -c "$(wget …)"`：`Bash(sh)` 只比對單獨的 `sh`。
- `/usr/bin/curl … | /bin/sh`、`/usr/local/bin/npm i`：完整路徑不比對。
- `git -C . push --force`、`git push origin +main`：前綴比對不到。
- `eval "$(curl …)"`、`env bash`、`FOO=1 command sudo …`：包一層就過。

要決定：要不要加一個 PreToolUse hook，在 Claude Code 執行 Bash 前解析指令，補上這些缺口。

### 查到的事實（2026-12-24，code.claude.com/docs/en/hooks）

- PreToolUse 的 stdin 有 `tool_name`、`tool_input.command`；hook 以 exit 2 擋下（stderr 當理由回給 AI），或回 `permissionDecision: "deny"`。hook 回 `allow` 蓋不過 settings 的 deny，所以 hook 只會加嚴，不會放寬現有清單。
- 符合的 hook 並行執行；command hook 預設逾時 600 秒，逾時預設**不擋**（要擋得設 `onFailure: "block"`）。
- 互動式 session 要先接受資料夾信任對話框，hook 才會執行；`-p`／SDK 模式視為已信任。
- 文件寫明 command hook「用你的完整使用者權限執行 shell 指令」：hook 本身就是要保護的程式碼。

### 實測（本機，2026-12-24）

- 成本：每次 Bash 多跑一個 `python3 -I` 程序，中位數 12 ms（最慢 20 ms）；經過 `agentctl.py` 進入點約 26 ms。對互動使用感受不到。
- 準確度：40 行的原型（`shlex` 切成單一指令、去掉 `env`／`command`／`exec`／環境變數前綴與路徑、掃 `$(…)` 與反引號）對 18 個案例全對：上面 10 種繞過全擋；`git commit -m "fix sh -c"`、`grep 'curl | sh' README.md`、`echo "npm is banned"`、`git push origin main`、`bash scripts/setup.sh`、`uv run pytest`、`&&` 串接、`git log --grep="force push"` 都放行。
- 仍擋不住：直譯器層的寫法，例如 `python3 -m pip install x`、`python3 -c "import os; os.system('…')"`、`perl -e`、寫一個腳本再執行。這類只能靠 RULE-CORE-017 要助手停下來問，hook 一樣不是安全邊界。

## 2. 評估過的方案

| 方案 | 優點 | 缺點 |
|---|---|---|
| A. 維持 ADR-015（只有 deny 清單＋RULE-CORE-017） | 零成本、零誤擋 | R-28 找到的 10 種寫法都擋不住 |
| B. 加 `agentctl guard bash` PreToolUse hook（只看 Bash），規則與 `FRAMEWORK_DENY` 同一份意圖；`sync` 像 deny 清單一樣合併進 `.claude/settings.json` | 補上 R-28 的全部繞過；只加嚴不放寬；每次 12–26 ms | 多一個要維護的解析器；解析失敗時要決定擋或放；互動模式要先信任資料夾；Antigravity 沒有對應機制 |
| C. B＋也看 Read 工具（擋 `.env` 的符號連結、`../` 路徑） | 補 `Read(.env)` 的路徑變形 | 收益小（deny 已任何深度比對）；多一條要維護的規則 |
| D. B＋直譯器偵測（`python -c`、`-m pip` 等） | 再多擋一類 | 誤擋多（`python3 -c` 常用來小算）；仍無法完整 |

## 3. 決策與理由

選 **B**（使用者 2026-12-24 照建議定案）。理由：R-28 已經是 ADR-015 設下的「實際遇到繞過」條件；成本實測可忽略；原型零誤擋。細節建議：

- 指令切不開（引號不成對）時回 `ask`，不直接擋，避免打斷工作。
- `onFailure` 維持預設（逾時或 hook 出錯時放行），hook 壞掉不會讓整個助手不能用；`doctor` 檢查 hook 是否在。
- 擋下時 stderr 寫出比對到的規則與替代做法（例如「用 `uv add`」），讓 AI 自己改寫。
- C、D 不做；直譯器層繼續靠 RULE-CORE-017。

## 4. 影響與代價

- 會改到：`.agents/lib/agent_permissions.py`（意圖清單）、新的 `agentctl guard bash`、`sync_agent_adapters.write_permissions`（合併 hook，不動使用者自己的 hook）、`doctor`、SPEC-019 R3 與 ADR-015 的「之後再評估」段落。
- 工作規模是 `module`：要先寫規格與多角色計畫，再 BDD → TDD，發一個 minor 版，用 update_all 推到各專案。
- 文件與規則仍不能宣稱這是安全邊界。

## 相關文件

- [SPEC-020](../specs/020-prompt-injection-test-corpus.md)
- [SPEC-021](../specs/021-bash-guard-hook.md)
- [ISSUE-056](../known-issues/056-guard-misses-hook-skips-and-ref-deletes.md)
- [ISSUE-061](../known-issues/061-check-misses-adr-todo.md)
- [SPEC-022](../specs/022-structural-hardening.md)
