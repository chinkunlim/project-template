# PLAN-014：SPEC-019 prompt injection defenses

- **工作規模**：module（角色數依規模：feature 不需要、module 3 個、system 11 個）
- **任務 / 規格**：TASK-031 / SPEC-019
- **日期**：2026-12-23
- **狀態**：完成 <!-- 草稿 | 使用者確認 | 實作中 | 完成 -->

## 心智圖

```mermaid
mindmap
  root((SPEC-019 prompt injection defenses))
    PM
      助手不被外部內容誘導
      不打擾使用者既有設定
    QA
      S1到S12都有測試
      誤報場景S6 S8
    資安
      deny清單
      三項guard檢查
      例外要寫理由
```

## 各角色的計畫

> 每個角色寫三件事：**要求**（這個角色在意什麼）、**驗收條件**（怎樣才算做到，能寫成測試的寫成 S 編號）、**不做什麼**。

### PM

- **要求**：各專案的 AI 助手讀外部文獻、網頁時不會被夾帶的指令誘導；更新框架後自動生效，使用者自己的 `.claude/settings.json` 設定不被改動；新檢查不要大量誤報而擋住正常 commit。
- **驗收條件**：S1、S2、S3、S12；母版自己跑 `agentctl check` 不因新檢查失敗（母版現有程式的命中當次修掉或加有理由的例外）。
- **不做什麼**：不為 Antigravity 產生權限設定；不做防注入測試資料集；不加 PreToolUse hook。

### QA

- **要求**：每個場景一個以上測試（docstring 標 `@spec SPEC-019 Sx`）；新檢查同時有「抓到」與「不誤報」的測試；`sync` 重跑兩次結果相同。
- **驗收條件**：S1～S12 全部有測試，`agentctl spec trace` 無缺漏；完整離線測試全綠；`agentctl check` 13 項通過。
- **不做什麼**：不寫需要網路或真的呼叫 LLM 的測試。

### 資安

- **要求**：deny 清單涵蓋憑證讀取（`.env`、`~/.ssh`、`~/.aws`、`~/.config/<專案名>`）、下載後直接執行、違反 RULE-CORE-008 的安裝、強制推送；`[UntrustedHtml]`、`[UnsafeExec]`、`[PromptMix]` 為 IMPORTANT；行內例外沒寫理由時照樣回報。
- **驗收條件**：S4～S11；RULE-SEC-040、042、044 改標 `[檢查：…]` 且 rule_registry 有對應名稱。
- **不做什麼**：不宣稱 deny 清單是完整防線（字串比對可繞過，規則本文要求人工判斷）；不做資料流追蹤。

## 角色衝突（由使用者決定）

| 衝突 | 角色 A 的主張 | 角色 B 的主張 | 使用者的決定 |
|---|---|---|---|
| 新檢查的嚴格程度 | 資安：動態字串一律回報（IMPORTANT） | PM：避免誤報擋 commit | 規格 R9：一律回報，但可用 `# guard: allow[...] <理由>` 例外（規格已定，無待決衝突） |
| 擋讀取 `.env` | 資安：擋 | PM：助手有時要查鍵 | 使用者 2026-12-23 決定：擋（`.env.example` 不擋） |

## 實作步驟

> 每完成一步執行 `agentctl plan done PLAN-NNN <步驟>`；全部完成用 `--all`（狀態一起改成「完成」）。

1. [x] 寫失敗的測試：S1～S12
2. [x] AGENTS.md 加 RULE-CORE-017，sync 後 CLAUDE.md／GEMINI.md 帶到（R1、R5）
3. [x] sync 合併框架 deny 清單、allow 被蓋過的提醒（R2、R3、R11）
4. [x] doctor 回報缺少的 deny 項目（R4）
5. [x] guard：[UntrustedHtml]、[UnsafeExec]、[PromptMix] 與行內例外（R6～R9）
6. [x] 規則文件、rule_registry、rules.lock.json 更新（R10）
7. [x] 修掉母版自己被新檢查抓到的地方；完整測試與 check 通過
