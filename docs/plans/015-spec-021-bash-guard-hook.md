# PLAN-015：SPEC-021 Bash guard hook

- **工作規模**：module（角色數依規模：feature 不需要、module 3 個、system 11 個）
- **任務 / 規格**：TASK-032 / SPEC-021
- **日期**：2026-12-24
- **狀態**：完成 <!-- 草稿 | 使用者確認 | 實作中 | 完成 -->

## 心智圖

```mermaid
mindmap
  root((SPEC-021 Bash guard hook))
    PM
      補上R-28的繞過
      不打斷正常工作
    QA
      S1到S8都有測試
      誤擋案例S4
    資安
      只加嚴不放寬
      壞掉時放行
      不宣稱是安全邊界
```

## 各角色的計畫

> 每個角色寫三件事：**要求**（這個角色在意什麼）、**驗收條件**（怎樣才算做到，能寫成測試的寫成 S 編號）、**不做什麼**。

### PM

- **要求**：R-28 找到的繞過寫法被擋下；正常開發指令（git、uv、agentctl、腳本）照常；使用者不需要多做設定，`sync`／update_all 就會帶到各專案。
- **驗收條件**：S1–S4、S7；各專案更新後 `.claude/settings.json` 有框架 hook。
- **不做什麼**：不改 Antigravity；不擋 Read 工具與直譯器層寫法。

### QA

- **要求**：每個 S 場景都有測試；誤擋案例（引號裡的字、腳本、`&&` 串接）要有反例測試；hook 進入點用真的子程序跑，確認 exit code 與 stdout／stderr。
- **驗收條件**：`tests/test_spec021.py` 涵蓋 S1–S8；完整測試套件通過；R10 的耗時有一個寬鬆上限測試。
- **不做什麼**：不在真的 Claude Code session 自動化測試（手動在 R-29 備註記一次實測）。

### 資安

- **要求**：hook 只能加嚴：判斷結果只有放行（無輸出）、擋下（exit 2）、問（ask），從不回 `allow`；hook 不讀 stdin 以外的輸入、不執行收到的指令、log 不寫完整指令（可能含秘密，只寫比對到的規則）。
- **驗收條件**：S5、S6；程式內沒有 `allow` 輸出；log 只有規則名稱與耗時。
- **不做什麼**：不設 `onFailure: "block"`；不宣稱是安全邊界。

## 角色衝突（由使用者決定）

| 衝突 | 角色 A 的主張 | 角色 B 的主張 | 使用者的決定 |
|---|---|---|---|
| 切不開的指令 | 資安：直接擋 | PM：不要打斷工作 | 回 ask（ADR-016，使用者 2026-12-24 照建議定案） |

## 實作步驟

> 每完成一步執行 `agentctl plan done PLAN-NNN <步驟>`；全部完成用 `--all`（狀態一起改成「完成」）。

1. [x] 寫 S1–S8 測試（RED）
2. [x] `guard_bash.py` 與 `agentctl guard` 子指令
3. [x] `sync` 合併 PreToolUse hook、`doctor` 回報缺少
4. [x] 訊息目錄、文件（SPEC-019 R3、ADR-015、prompt_injection.md、RULE-CORE-017 說明）
5. [x] 完整測試、check、實測一次
