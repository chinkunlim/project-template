# SPEC-009：框架不再複製進每個專案

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-22
- **相關任務 / ADR**：TASK-018 / [ADR-011](../adr/011-framework-as-uv-tool.md)（Accepted）
- **工作規模**：system（理由：改安裝、更新、hooks 與 CI；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

每個專案都帶著約 1.6 萬行的 `.agents/bin` 與 `.agents/lib`：Agent 搜尋時一直搜到框架程式，graphify 圖譜被灌水，更新要逐檔比對。

成功的樣子：專案只留自己的程式、設定（`.agents/project.toml`）、任務卡、交接、hooks、skills 與規範文件；框架程式放在專案外、版本由 `.agents/framework.lock` 鎖定；指令與今天完全相同（`python3 scripts/agentctl.py …`）。

## 2. 使用情境

- 新專案：`scripts/agentctl.py` 是幾十行的啟動檔，讀 `framework.lock` 的版本，執行專案外那個版本的框架。
- 兩個專案鎖在不同版本：各自執行各自的版本，互不影響。
- 沒有網路：已經取得過的版本照常執行；從沒取得過的版本，清楚說明怎麼取得，或切回「複製進專案」模式。
- CI：GitHub Actions 依 `framework.lock` 取得同一個版本（母版 repo 是公開的）。

## 3. 需求

### 階段 1：框架程式不依賴自己放在哪裡（兩種發佈方式都需要）

- **R1.1**：`.agents/bin` 的程式在框架資料夾旁有 `project.toml`（框架就在專案裡）時，專案根目錄就是那個專案，維持現在的行為；否則用環境變數 `AGENTCTL_PROJECT_ROOT`。找框架自己的 `lib`、其他 `bin` 腳本一律相對於腳本本身。
- **R1.2**：`agentctl framework path` 印出框架所在資料夾；`agentctl framework exec <腳本> [參數]` 在目前專案執行框架裡的某個腳本。
- **R1.3**：hooks 在專案沒有 `.agents/bin` 時改經 `scripts/agentctl.py framework exec` 執行；秘密掃描在找不到框架時擋下（fail closed），不靜默略過。
- **R1.4**：skills 的腳本找 `lib` 的順序：專案自己的 `.agents/lib` → `AGENTCTL_FRAMEWORK_DIR/lib` → 腳本相對位置（專案自己的副本優先，殘留的環境變數不會讓它用錯框架）。
- **R1.5**：現有的專案與母版本身行為不變（全部測試通過，不需遷移）。

### 階段 2：框架放在專案外的每版共用快取（2026-12-22 使用者決定，ADR-011 已修訂）

- **R2.1**：`.agents/project.toml` 的 `[framework] mode = "vendored" | "external"` 與 `source = "<母版 repo 的 URL 或本機路徑>"`；沒有設定時是 `vendored`（現在的做法）。
- **R2.2**：專案沒有 `.agents/bin` 時，`scripts/agentctl.py` 依 `framework.lock` 的版本使用 `~/.cache/agentctl/<版本>/`（`AGENTCTL_CACHE` 可改位置）；沒有時從 `source` 取出 tag `v<版本>` 的 `.agents/bin`、`.agents/lib`，確認裡面的 `FRAMEWORK_VERSION` 等於鎖定版本、而且是支援放在專案外的版本（有 `bin/framework_cmd.py`）才放進快取（寫到暫存資料夾再改名，不會留下半份）。取得失敗時結束碼 3，說明原因與兩個做法（改 `source`、切回 `vendored`），不改用別的版本。啟動檔只用標準函式庫。
- **R2.3**：`agentctl framework mode external|vendored`：預設只預覽，`--yes` 才執行。切到 `external`：先確定快取可用，再確認 `.agents/bin`、`.agents/lib` 和 `framework.lock` 記錄的雜湊相同（有本機修改的檔案列出並停下），然後從 git 移除這兩個資料夾、寫入 `[framework]`；`source` 是本機路徑時提醒 CI 讀不到。切回 `vendored`：從快取複製回來。母版本身拒絕切換。
- **R2.4**：`agentctl update` 在 `external` 模式不寫 `.agents/bin`、`.agents/lib`，只更新版本鎖、hooks、skills 與規範文件；新版本的快取在下次執行時自動取得。
- **R2.5**：新專案的 CI 不直接呼叫 `.agents/bin/…`，一律經 `scripts/agentctl.py`；`external` 模式下由啟動檔從 `source`（GitHub）取得鎖定版本。
- **R2.6**：新專案預設仍是 `vendored`（2026-12-22 使用者決定），等 `external` 在母版與一個真實專案驗證後再決定是否改預設。[Superseded by ADR-014]：2026-12-23 起新專案預設 external（SPEC-018）。

### 不做 (Out of scope)

- skills 與 `docs/standards/` 仍放在專案內（Claude Code 與 Antigravity 從專案載入 skills，ADR-007；規範文件是 Agent 要讀的內容）。
- 不改 `agentctl` 的任何子指令與參數。
- 不刪除 `vendored` 模式。

## 4. 介面 / API

- 環境變數：`AGENTCTL_PROJECT_ROOT`（專案根目錄）、`AGENTCTL_FRAMEWORK_DIR`（框架的 `.agents` 層資料夾，內含 `bin/`、`lib/`）。
- `agentctl framework path`：一行路徑。
- `agentctl framework exec <腳本名稱> [參數…]`：結束碼與該腳本相同；腳本不存在時結束碼 2。

## 5. 驗收標準 (BDD Given / When / Then)

- **S1（另一個位置的框架）**：
  - **Given** 一個新專案，與一份放在專案外的框架副本
  - **When** 設定 `AGENTCTL_PROJECT_ROOT` 為專案、用那份副本執行 `agentctl.py status --brief`
  - **Then** 顯示的是該專案的名稱與狀態
- **S2（framework path／exec）**：
  - **Given** 一個新專案
  - **When** `agentctl framework path` 與 `agentctl framework exec check_staged.py`
  - **Then** 路徑是框架資料夾；exec 的結束碼與直接執行該腳本相同；不存在的腳本結束碼 2
- **S3（hooks 改經啟動檔）**：
  - **Given** 一個沒有 `.agents/bin` 的專案，`AGENTCTL_FRAMEWORK_DIR` 指向框架副本
  - **When** commit 一個含 token 的檔案
  - **Then** pre-commit 擋下
- **S4（找不到框架時 fail closed）**：
  - **Given** 一個沒有 `.agents/bin`、也找不到框架的專案
  - **When** `git commit`
  - **Then** pre-commit 擋下並說明原因
- **S5（skills 腳本找得到 lib）**：
  - **Given** 一個沒有 `.agents/lib` 的專案，`AGENTCTL_FRAMEWORK_DIR` 指向框架副本
  - **When** 執行 code-review-guard 的 `review_guard.py`
  - **Then** 正常完成審查

- **S6（取得並快取版本）**：
  - **Given** 一個 `external` 模式、沒有 `.agents/bin` 的專案，`source` 是一個有 tag `v<版本>` 的本機 git repo，快取是空的
  - **When** `python3 scripts/agentctl.py status --brief`
  - **Then** 快取出現 `<版本>/bin/agentctl.py`，輸出是該專案的狀態；第二次執行不再取得
- **S7（版本不存在）**：
  - **Given** 同上，但 `source` 沒有那個 tag
  - **When** 執行任何指令
  - **Then** 結束碼 3，訊息含 `source` 與 `framework mode vendored`，快取裡沒有半份資料夾
- **S8（tag 內容與版本不符）**：
  - **Given** tag 裡的 `FRAMEWORK_VERSION` 和鎖定版本不同
  - **When** 取得
  - **Then** 拒絕放進快取，結束碼 3；SPEC-009 之前、還不支援放在專案外的版本也一樣拒絕，並說明先在 vendored 模式 `agentctl update`
- **S9（切到 external）**：
  - **Given** 一個 `vendored` 新專案與可用的 `source`
  - **When** `agentctl framework mode external`（預覽）與加上 `--yes`
  - **Then** 預覽不改任何檔案；`--yes` 後 `.agents/bin`、`.agents/lib` 不在 git 裡，`project.toml` 有 `mode = "external"`，`agentctl check` 仍可執行
- **S10（有本機修改時停下）**：
  - **Given** 改過 `.agents/bin` 的某個檔案
  - **When** `framework mode external --yes`
  - **Then** 列出該檔案、結束碼 1、沒有移除任何檔案
- **S11（切回 vendored）**：
  - **Given** 已切到 `external` 的專案
  - **When** `framework mode vendored --yes`
  - **Then** `.agents/bin`、`.agents/lib` 回來，`mode = "vendored"`
- **S12（update 不寫 bin/lib）**：
  - **Given** `external` 模式的專案
  - **When** 計算要更新的框架檔案
  - **Then** 不含 `.agents/bin/`、`.agents/lib/`
- **S13（CI 經啟動檔）**：
  - **Given** 新專案的 CI workflow
  - **When** 查看所有 `run:`
  - **Then** 沒有直接呼叫 `.agents/bin/`
- **S14（母版拒絕切換）**：
  - **Given** 母版本身
  - **When** `framework mode external --yes`
  - **Then** 結束碼 2，沒有改任何檔案


## 6. 未決問題

- 已決定（2026-12-22）：發佈方式用每版共用快取；新專案預設 `vendored`。

## 相關文件

- [ISSUE-021](../known-issues/021-external-mode-first-commit-blocked.md)
- [ADR-012](../adr/012-evaluate-copier-for-template-updates.md)
- [SPEC-007](007-rules-by-tools-and-noun-verb-cli.md)
- [ADR-019](../adr/019-verify-framework-commit.md)
