# ROADMAP — project_template

> 編號固定不重用：需求 `R-NN`、待辦 `#NN`。項目不刪除，只改狀態；放棄或被取代要寫原因。
> 狀態：`待辦`／`進行中`／`待你測試`／`完成`／`放棄`／`被取代`（放棄與被取代要在備註寫原因或取代它的編號）。
> Agent 每完成一步就更新狀態；`agentctl status --brief` 開工時會顯示進行中與待你測試的項目。
> 類別「核心」的項目沒有結束前，`agentctl finish` 列為未完成。

| 編號 | 類別 | 項目 | 狀態 | 來源 | 備註 |
|---|---|---|---|---|---|
| R-01 | 核心 | 檢查並填寫 docs/architecture/GLOSSARY.md（名詞表） | 完成 | scale set system 2026-12-15 | 已填入母版的 14 個名詞 |
| R-02 | 核心 | 檢查並填寫 update.sh（一鍵更新（可重跑、先備份、依版本標籤）） | 完成 | scale set system 2026-12-15 | 母版是開發中的 repo，用 `./update.sh --branch`；已用 --dry-run 驗證 |
| R-03 | 資安 | 母版總控台網頁套用嚴格 CSP（同 --with web 範本；事件不改寫成 data-on-*，見 SPEC-006 D1） | 完成 | SPEC-003 階段 6 2026-12-15 | [SPEC-006](specs/006-hub-strict-csp.md)、TASK-014：拆出 app.js／app.css、資安標頭、頁面內確認框；/docs 依 ADR-009 放寬 |
| R-04 | 改進 | 共用寫檔工具 atomic_write、file_lock、RunLock 與兩程序同寫測試範本（回饋 C11） | 完成 | SPEC-003 階段 6 2026-12-15 | [SPEC-005](specs/005-shared-io-and-run-status.md)；SPEC-005：adapters/storage/fileio.py（atomic_write、file_lock、RunLock）＋新專案的兩程序測試範本 |
| R-05 | 改進 | 執行狀態工具：activity 資料表、看門狗、SSE 與 logs 查詢指令（回饋 C17） | 完成 | SPEC-003 階段 6 2026-12-15 | [SPEC-005](specs/005-shared-io-and-run-status.md)；SPEC-005：run_status.py（SQLite、心跳、卡住偵測）與 agentctl runs；SSE 另列 R-07 |
| R-06 | 改進 | api-adapter-scaffold 加「需要登入的網站」選項：Chrome 工作階段、驗證後才取代登入狀態（回饋 E5、E13） | 待辦 | SPEC-003 階段 6 2026-12-15 | |
| R-07 | 改進 | 有網頁的專案用 SSE 推送執行進度（只綁 127.0.0.1）；母版總控台是否也接 | 待辦 | SPEC-005 R2.3 2026-12-15 | [SPEC-005](specs/005-shared-io-and-run-status.md) |
| R-08 | 資安 | commit 時的秘密掃描在有 gitleaks 時也用 gitleaks（和推送時同一套規則，ISSUE-018） | 完成 | v3.9.0 推送 2026-12-16 | TASK-013：pre-commit 執行 `push_scan.py --staged`；ISSUE-018 已根治 |
| R-09 | 改進 | external 模式（SPEC-009）改成新專案預設：先由使用者指定一個真實專案試用 | 待辦 | SPEC-011 R21 | |
| R-10 | 改進 | 框架訊息集中管理（中文／英文），方便給其他團隊使用 | 待辦 | SPEC-011 R21 | |
| R-11 | 改進 | feature 級的最短流程：小工具不需要 SPEC 與計畫時的一頁指引與指令 | 待辦 | SPEC-011 R21 | |

## 待辦（#NN）

> 比需求小的工作項目。完成後改狀態，不刪除。

| 編號 | 項目 | 狀態 | 關聯 | 備註 |
|---|---|---|---|---|

## 待你測試

（需要使用者親自驗收的項目列在這裡，驗收後把上表狀態改成 `完成`。）
