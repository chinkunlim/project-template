# SPEC-018：新專案預設使用 external 框架模式

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-23
- **相關任務 / ADR**：TASK-029 / [ADR-014](../adr/014-external-mode-by-default.md)（修訂 [ADR-011](../adr/011-framework-as-uv-tool.md) 與 SPEC-009 R2.6）
- **工作規模**：system（理由：改新專案的安裝預設；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

SPEC-009 做出了 external 模式（框架放在專案外的每版共用快取），但新專案仍預設 vendored（R2.6），每個新專案都帶著約 2 萬行框架程式。R-14 已在 gemini-notebook-study-studio 驗證 external：本機的 status、check、commit 與 hooks、doctor、全部測試，以及 GitHub CI 都正常。

成功的樣子：用 `init_project.py`、Hub 或 MCP 建立的新專案，預設就是 external；取不到框架時自動退回 vendored，建立專案不會失敗。

## 2. 使用情境

- 使用者在 Hub 或 MCP 建立新專案（兩者都經過 `scripts/init_project.py`）：專案沒有 `.agents/bin`、`.agents/lib`，第一個 commit 就是 external。
- 沒有網路、或母版這個版本還沒推上 GitHub：建立專案照常完成，改用 vendored，並說明原因與之後怎麼切換。
- 有人需要把框架放在專案裡（例如要修改框架）：`--framework vendored`。

## 3. 需求

- **R1**：`init_project.py` 新增 `--framework external|vendored`，預設 `external`。Hub 與 MCP 都經過它，所以預設一起改變。
- **R2**：`ScaffoldOptions.framework_mode` 決定模式。程式直接呼叫 `scaffold_project()` 時預設仍是 `vendored`，既有的呼叫者與遷移（`migrate_project`）不受影響。
- **R3**：external 的切換在第一個 commit 之前完成：專案先照常建好（產生器需要框架），再執行 `agentctl framework mode external --yes`，所以第一個 commit 就沒有 `.agents/bin`、`.agents/lib`。
- **R4**：快取沒有這個版本時，母版的 `.agents/bin`、`.agents/lib` 和 tag `v<版本>` 完全相同（`git diff` 沒有差異、沒有未追蹤檔）才直接複製進快取，不必連網；否則照 SPEC-009 R2.2 從 `source` 取得。
- **R6**：`agentctl framework mode external` 切換前，找出專案自己的檔案（測試、腳本、CI，不含 `.agents/`、`docs/`、Markdown 與 `scripts/agentctl.py`）裡直接指向 `.agents/bin` 或 `.agents/lib` 的地方，列出檔案與行號並提醒改用 `agentctl framework path`；只提醒，不擋下切換（R-14 在 gemini 遇到的問題）。
- **R5**：取不到框架時（離線、tag 還沒推送），專案維持 vendored，印出一行警告：原因，以及之後執行 `agentctl framework mode external --yes` 即可切換；建立專案的結束碼仍是 0。

### 不做 (Out of scope)

- 不把既有專案自動切到 external（各專案自己執行 `framework mode external`）。
- 遷移舊專案（`migrate_project`）維持 vendored。
- 不刪除 vendored 模式，也不改 `agentctl` 的子指令。

## 4. 介面 / API

- `python3 scripts/init_project.py --target <資料夾> [--framework external|vendored]`（預設 `external`）。
- `ScaffoldOptions(framework_mode="external" | "vendored")`（程式呼叫時預設 `vendored`）。
- 退回 vendored 的警告：`⚠️ 取不到框架 v<版本>（<原因>），這個專案先用 vendored；之後可執行 python3 scripts/agentctl.py framework mode external --yes`。

## 5. 驗收標準 (BDD Given / When / Then)

- **S1（預設 external）**：
  - **Given** 不帶 `--framework` 參數
  - **When** 解析 `init_project.py` 的參數
  - **Then** 得到的 `ScaffoldOptions.framework_mode` 是 `external`
- **S2（建立 external 專案）**：
  - **Given** 快取裡已有目前版本的框架
  - **When** 用 `framework_mode="external"` 建立專案並初始化 git
  - **Then** 專案沒有 `.agents/bin`、`.agents/lib`；`[framework] mode = "external"`；`framework.lock` 不記錄 bin/lib；第一個 commit 之後工作區是乾淨的；`agentctl.py status --brief` 能執行
- **S3（取不到框架就退回 vendored）**：
  - **Given** 快取是空的，`source` 也讀不到
  - **When** 用 `framework_mode="external"` 建立專案
  - **Then** 專案建立成功、仍有 `.agents/bin`，`mode` 是 `vendored`，並印出警告
- **S4（母版和 tag 相同才複製）**：
  - **Given** 快取裡沒有這個版本
  - **When** 母版框架和 tag 相同／不同
  - **Then** 相同時複製進快取；不同時不複製（改從 `source` 取得）

- **S5（提醒直接指向框架資料夾的程式）**：
  - **Given** 專案測試寫了 `ROOT / ".agents" / "bin" / "finish.py"`
  - **When** 執行 `agentctl framework mode external`（預覽）
  - **Then** 輸出列出那個檔案和行號，並提到 `agentctl framework path`；結束碼仍是 0

## 6. 未決問題

- 無（使用者 2026-12-23 決定：R-09 改成預設）。
