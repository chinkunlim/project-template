# 名詞表 — project_template

> 專案裡反覆出現的名詞，寫一次定義，文件與程式都用同一個說法（SPEC-003 R4.6）。
> 新名詞出現時補在這裡；改名時保留舊名並寫「已改名為 …」。

| 名詞 | 定義 | 程式中的名稱 | 相關文件 |
|---|---|---|---|
| 母版 | 本 repo：建立、遷移、更新其他專案的來源 | `TEMPLATE_ROOT` | README.md |
| 框架檔案 | 母版同步到每個專案的檔案（`.agents/lib`、`.agents/bin`、`.agents/hooks`、`docs/standards`、skills） | `FRAMEWORK_FOLDERS` | ADR-001 |
| 專案規模 | 整個 repo 是一個功能、一個模組還是完整系統；決定專案的底線 | `[project] scale`（`feature`／`module`／`system`） | ADR-006 |
| 工作規模 | 這次工作（任務卡、規格）是功能、模組還是系統層級；決定流程輕重 | 任務卡 `scope` | ADR-006、`testing/sdd_bdd_tdd.md` |
| 基準 | 採用或升級規模時記下已存在的文件；之前就有的缺漏只列為建議 | `.agents/scale-baseline.json` | SPEC-003 R0.5 |
| 依事實啟用的保護 | 不隨規模關閉的檢查：資安底線、公開 repo、已發布版本、測試只增不減 | `scale.active_facts()` | SPEC-003 R0.6 |
| 完成定義 | `agentctl finish` 依規模逐項檢查的 11 類完成條件 | `.agents/lib/dod.py` | SPEC-003 R3.2 |
| 任務卡 | 一件工作的狀態、範圍與交接紀錄 | `.agents/tasks/TASK-NNN-*.json` | `MULTI_AGENT_COLLABORATION.md` |
| 交接看板 | 開工必讀的即時狀態與最近交接 | `.agents/handoff/LATEST.md` | `MULTI_AGENT_COLLABORATION.md` |
| 規則編號 | 可被檢查與引用的規則，格式 `RULE-<領域>-<NNN>` | `rules.lock.json` | `STANDARDS.md` |
| 檢查名稱 | 規則後的 `[檢查：name]`，對應會擋下違規的程式 | `rule_registry.CHECKS` | SPEC-003 R8.4 |
| DATA_DIR | 專案外的資料資料夾（輸入、輸出、資料庫、log） | `.env` 的 `DATA_DIR` | RULE-CORE-006 |
| ROADMAP 編號 | 需求 `R-NN`、待辦 `#NN`，不重用、不刪除，只改狀態 | `docs/ROADMAP.md` | SPEC-003 R4.3 |
| 收工 | 使用者說「收工」「手工」「結束對話」：更新文件、測試、紀錄、commit，並同意推送 | `agentctl closeout` | RULE-CORE-010 |
