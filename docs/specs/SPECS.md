# 需求與規格 (Specs)

一個功能一份規格，先寫規格再實作；實作時在任務卡與 commit 中引用規格檔名。

- 新增：`python3 scripts/agentctl.py spec new "標題" --slug <english-slug>`（照 [`_TEMPLATE.md`](_TEMPLATE.md) 建檔並加進下表）；做完：`agentctl spec done SPEC-NNN`（場景都有測試才會改成 Implemented）。

> 命名規則：`_TEMPLATE.md` 是新增紀錄時要照著寫的範本；紀錄檔命名為 `NNN-<slug>.md`。整個專案只有根目錄一份 `README.md`。

## 規格清單

| 規格 | 狀態 | 說明 |
|---|---|---|
| [`001-project-web-launcher.md`](001-project-web-launcher.md) | Implemented | 總控台網頁整合各專案 FastAPI 啟動器、MCP/OpenAPI 三入口與 `scripts/hub.py` 單一指令集 |
| [`002-master-child-linkage.md`](002-master-child-linkage.md) | Implemented | 清除母版全部 Code Review Guard 警告，並實作母版⇄子專案自動發現 Web、更新 Graphify、狀態掃描與回饋雙向連動 |
| [`003-integrate-gemini-feedback.md`](003-integrate-gemini-feedback.md) | Implemented | 整合 gemini-notebook-study-studio 的 106 條母版回饋：專案規模與工作規模、精簡規則與載入方式、資安底線、完成定義、文件聯動、網頁模組與規範文件，分 7 個階段 |
| [`004-release-safety-and-agent-efficiency.md`](004-release-safety-and-agent-efficiency.md) | Implemented | 發版前在乾淨環境做完 CI 的檢查、產生檔案的指令重跑不變、只跑受影響的測試、Agent 環境檢查與減少常駐內容，分 4 個階段（階段 5 移至 SPEC-005） |
| [`005-shared-io-and-run-status.md`](005-shared-io-and-run-status.md) | Implemented | 共用寫檔工具（原子寫入、跨程序鎖、RunLock）與執行狀態工具（心跳、卡住偵測、`agentctl runs`），ROADMAP R-04、R-05 |
| [`006-hub-strict-csp.md`](006-hub-strict-csp.md) | Implemented | 母版總控台套用和 `--with web` 範本相同的嚴格 CSP 與資安標頭：拆出 app.js／app.css、移除內嵌樣式、confirm() 改頁面內對話框，ROADMAP R-03 |
| [`007-rules-by-tools-and-noun-verb-cli.md`](007-rules-by-tools-and-noun-verb-cli.md) | Implemented | 規則由工具執行（相關 ADR 提醒、警告不通過、preflight、自動更新產生的檔案）、名詞＋動詞的 CLI、測試快取與 Agent 模式輸出 |
| [`008-changelog-fragments.md`](008-changelog-fragments.md) | Implemented | Changelog fragments and a quiet handoff board |
| [`009-framework-outside-project.md`](009-framework-outside-project.md) | Implemented | Framework outside the project |
| [`010-rules-at-the-right-moment.md`](010-rules-at-the-right-moment.md) | Implemented | Rules by tools and at the right moment |
| [`011-collaboration-and-records.md`](011-collaboration-and-records.md) | Implemented | Collaboration safety and automatic records |
| [`012-records-required-at-commit.md`](012-records-required-at-commit.md) | Implemented | Records required at commit |
| [`013-upgrade-old-projects.md`](013-upgrade-old-projects.md) | Implemented | Upgrade old projects without failing on retired files, old AGENTS.md or project findings |
| [`014-run-progress-sse.md`](014-run-progress-sse.md) | Implemented | 有網頁的專案用 SSE 推送執行進度 |
| [`015-browser-login-adapter.md`](015-browser-login-adapter.md) | Implemented | api-adapter-scaffold 加上需要登入的網站 |
| [`016-hub-job-events.md`](016-hub-job-events.md) | Implemented | 總控台用 SSE 顯示長工作進度 |
| [`017-framework-messages.md`](017-framework-messages.md) | Implemented | 框架訊息集中管理（中文／英文）第一階段 |
| [`018-external-mode-by-default.md`](018-external-mode-by-default.md) | Implemented | 新專案預設使用 external 框架模式 |
| [`019-prompt-injection-defenses.md`](019-prompt-injection-defenses.md) | Implemented | 防範提示注入：AI 助手防線與程式檢查 |
| [`020-prompt-injection-test-corpus.md`](020-prompt-injection-test-corpus.md) | Implemented | 防提示注入的測試資料集 |
| [`021-bash-guard-hook.md`](021-bash-guard-hook.md) | Implemented | Bash 指令守門 hook |
| [`022-structural-hardening.md`](022-structural-hardening.md) | Implemented | 結構補強：產出全面檢查、動作政策層、I/O 移到 adapters、車隊健康看板 |
| [`023-review-roles.md`](023-review-roles.md) | Implemented | 審查角色：開工用全部角色，之後依情況建議 |
