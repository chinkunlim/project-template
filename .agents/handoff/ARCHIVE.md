# 歷史交接歸檔 (Handoff Archive)

### [2026-12-14 08:49 UTC] 建立任務 `TASK-002`: Implement SPEC-003 phase 0 framework fixes (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-11-24 09:23 UTC] Session Closeout (結束對話收尾) (by `antigravity`)
- **檢查結果**: 測試與 Code Review Guard 通過
- **目標**: Integrate Project Web Launcher Hub (SPEC-001), clear all 32 review-guard warnings and build Master-Child Live Linkage (SPEC-002), fix synchronous Graphify refre
- **錯誤與根因**: Fixed *-api CLI script misclassification in web_launcher._parse_pyproject_scripts; unwrapped FastMCP dict|str structured_content result in tests; resolved ISSUE
- **下一步**: Commit or clean untracked docs/superpowers/plans/2026-11-24-study-library-and-learning-record.md in notebooklm-batch-studio then run update_all.py so it pulls t
- **交接備註**: SPEC-001 and SPEC-002 implemented and verified (96 tests OK, 0 review warnings, 100/100 A+ scan); ISSUE-006 fixed and rolled out to literature-parser, ndhu-course-rush, and video-studio; Master Hub running at http://127.0.0.1:8766
- **本機對話紀錄**: `.agents/conversations/2026-11-24-1723-antigravity-summary.md`（只在這台電腦）

### [2026-11-24 07:09 UTC] Session Closeout (結束對話收尾) (by `antigravity`)
- **檢查結果**: 測試與 Code Review Guard 通過
- **目標**: Add SDD/BDD/TDD workflow (Rule 16), Modern Web Guidance, installed plugins registry, bulk-update synced projects, and support terminated project status
- **錯誤與根因**: None
- **下一步**: Resolve *.template conflicts in notebooklm-batch-studio when working on it
- **交接備註**: Template updated, synced to active projects, and literature-fetch/note-studio marked terminated
- **本機對話紀錄**: `.agents/conversations/2026-11-24-1509-antigravity-summary.md`（只在這台電腦）

### [2026-11-24 06:02 UTC] Session Closeout (結束對話收尾) (by `antigravity`)
- **檢查結果**: 測試與 Code Review Guard 通過
- **目標**: Integrate SDD/BDD/TDD tiered workflow (Rule 16), Google Chrome Modern Web Guidance, and document installed Antigravity plugins
- **錯誤與根因**: None
- **下一步**: Continue using SDD/BDD/TDD and Modern Web Guidance + Chrome DevTools plugins in new projects
- **交接備註**: Added Rule 16 (SDD/BDD/TDD), Modern Web Guidance standard, and installed plugins registry
- **本機對話紀錄**: `.agents/conversations/2026-11-24-1402-antigravity-summary.md`（只在這台電腦）

### [2026-11-10 11:12 UTC] Session Closeout (結束對話收尾) (by `antigravity`)
- **檢查結果**: 測試與 Code Review Guard 通過
- **目標**: 全面驗證母版更新無衝突、確立鐵律 14 與 15、建立 compliance-scanner skill 並全專案同步與圖譜分析
- **錯誤與根因**: code-review-guard 巢狀層級誤報：長字串接行縮排被誤計為 nesting，已分析根因；修復 compliance-scanner/SKILL.md bash 註解違反 zsh paste safe 規範
- **下一步**: 母版與各專案皆已升級至 v3.5.0 且全數通過掃描，後續可針對 code-review-guard 縮排計算進行 AST 級解析優化
- **交接備註**: 母版增強、雙鐵律確立、compliance-scanner 上線、全專案同步完畢且測試 100% 通過
- **本機對話紀錄**: `.agents/conversations/2026-11-10-1912-antigravity-summary.md`（只在這台電腦）

### [2026-11-02 05:02 UTC] Session Closeout (結束對話收尾) (by `antigravity`)
- **檢查結果**: 測試與 Code Review Guard 通過
- **目標**: 在 00 init_dev_env 與 01 project_template 依序執行 graphify、project-auditor 與 session-closeout
- **錯誤與根因**: test_docs_are_zsh_paste_safe 誤掃描 conversations 歷史對話轉錄檔的 bash 註解(已排除)
- **下一步**: 母版與環境專案皆已完成代碼圖譜建立、完整性審計與結案收尾
- **交接備註**: 雙專案三階段流程全數完成，母版測試 100% 綠燈通過並已推送至 GitHub
- **本機對話紀錄**: `.agents/conversations/2026-11-02-1302-antigravity-summary.md`（只在這台電腦）

### [2026-11-02 04:51 UTC] 支援全域 Graphify 與 Superpowers AI 開發方法論 (by `antigravity`)
- **檢查結果**: 環境稽核與規格更新通過
- **目標**: 支援主機全域 Graphify 代碼圖譜與 Superpowers (15 Skills) 外掛，更新新專案生成規則與本機 AI 環境清單
- **錯誤與根因**: 無
- **下一步**: 後續由母版建立的新專案自動包含 graphify-out/ 排除與 Superpowers 技能支援
- **交接備註**: 00 與 01 專案雙向文檔與配置同步完畢

### [2026-11-01 15:50 UTC] Session Closeout (結束對話收尾) (by `antigravity`)
- **檢查結果**: 測試與 Code Review Guard 通過
- **目標**: 強化文檔守護門禁、新增專案結案審計Skill、修復各子專案CI失敗並全專案推送到GitHub
- **錯誤與根因**: video-studio缺少ffmpeg與中文字型(已修復)；literature-parser缺少系統字典與Playwright瀏覽器(已修復)
- **下一步**: 全專案已處於最優狀態且CI全綠；後續可直接使用新技能進行功能開發
- **交接備註**: 全專案架構防護與CI修復完成，8大Skills與6大專案全綠
- **本機對話紀錄**: `.agents/conversations/2026-11-01-2350-antigravity-summary.md`（只在這台電腦）

### [2026-11-01 15:31 UTC] Session Closeout (結束對話收尾) (by `antigravity`)
- **檢查結果**: 測試與 Code Review Guard 通過
- **目標**: 制定 Web App 與本地 AI 統一架構規範，並批次推廣同步至所有子專案
- **錯誤與根因**: 無
- **下一步**: 依序前往 literature-parser 與 literature-fetch 開新 session，參照任務卡執行 Web App 重構
- **交接備註**: Web App 與 Local AI 架構規範已完成母版更新並同步至全子專案
- **本機對話紀錄**: `.agents/conversations/2026-11-01-2331-antigravity-summary.md`（只在這台電腦）

### [2026-11-01 15:29 UTC] 完成任務 `TASK-001` — 增強文件守護、新增結案全對話審計Skill並批次同步子專案 (by `antigravity`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: (無)

### [2026-11-01 15:16 UTC] 認領任務 `TASK-001` (增強文件守護、新增結案全對話審計Skill並批次同步子專案) (by `antigravity`)
- **相關範圍**: `-`
- **接棒自**: `antigravity`

### [2026-11-01 15:14 UTC] 建立任務 `TASK-001`: 增強文件守護、新增結案全對話審計Skill並批次同步子專案 (by `antigravity`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-11-01 14:26 UTC] 全域 Skills 雙軌映射就緒、母版多項 Bug 修復並批次升級所有子專案至 Framework v3.4.0 (by `antigravity`)
- **狀態**: 7 大 Skills（session-closeout、frontend-design、code-review-guard、tdd-bugfix、adr-issue-tracker、api-adapter-scaffold、legacy-migration）已全域軟連結至 `~/.gemini/config/skills/` 與 `~/.claude/skills/`；修復 closeout_runner.py 之 find_root() 與 project_config.py 秘密檢測正則；透過 update_all.py 將所有 5 個子專案推進至 Framework v3.4.0 並完成 agentctl sync 目錄樹與入口檔同步。
- **未完成 / 待決定**: 無。所有專案 Git 狀態均為 Clean，母版與環境專案已同步推送至 GitHub。
- **下一步**: 可直接在任何專案隨處調用全域技能或進行後續功能開發。

### [2026-10-21 15:10 UTC] 所有動作追蹤同一組專案、加入既有專案、git fetch (by `claude-code`)
- **狀態**: 專案清單、改進建議、框架更新（網頁、API、MCP、Open WebUI 工具檔、`update_all.py` / `collect_feedback.py`）都改用 `tracked_projects()`（資料夾＋登記清單，ADR-002）；新增「加入既有專案」與「git fetch」。完整測試、`TEMPLATE_UV_TESTS=1` 的整合測試與 `agentctl check` 通過，網頁已在瀏覽器預覽實際操作過。
- **未完成 / 待決定**:
  - 已發布 v3.3.0（tag `v3.3.0`，照 ISSUE-003 的步驟）；接著用 `python3 scripts/update_all.py` 預覽並更新各專案。
  - `src/project_template/services/template_service.py` 有 624 行（建議 ≤ 500）：可把登記清單與 git fetch 相關函式拆成獨立模組（只是警告）。
  - 手機（Expo）整合測試 `MobileIntegrationTest` 未執行（需 `TEMPLATE_MOBILE_TESTS=1`、pnpm、約 300 MB 下載；這次修改與手機無關）。
  - `docs/adr/DECISIONS.md` 中 ADR-001 的「相關程式」欄仍是 TODO（上一個 session 留下）。
  - 瀏覽器預覽無法啟動 `~/Desktop` 內的伺服器（ISSUE-001，macOS 隱私限制），驗證網頁時照該檔的規避方式做。
- **下一步**: 用 `update_all.py` 把各專案更新到 v3.3.0；之後處理上面的拆檔與 ADR-001 TODO。

### [2026-10-21 14:30 UTC] 母版改用新專案的結構 (by `claude-code`)
- **狀態**: 框架 v3.2.0。母版本身就是一個用自己產生的專案（ADR-001）；`agentctl check` 與全部測試通過。
- **下一步**: 用 `python3 scripts/update_all.py` 預覽，再把 literature-fetch、literature-parser 更新到 v3.2.0。

### [2026-12-14 08:56 UTC] 完成任務 `TASK-002` — Implement SPEC-003 phase 0 framework fixes (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: SPEC-003 phase 0 done: R1.1-R1.11 implemented; 15 new acceptance tests, full suite 111 OK

### [2026-12-14 09:00 UTC] 建立任務 `TASK-003`: Implement SPEC-003 phase 1 rule slimming and context loading (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-14 14:01 UTC] 完成任務 `TASK-003` — Implement SPEC-003 phase 1 rule slimming and context loading (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: SPEC-003 phase 1: rule IDs, slim AGENTS.md, docs lint/show/stats, context report, check runner, Claude+Antigravity only

### [2026-12-14 14:22 UTC] 建立任務 `TASK-004`: SPEC-003 phase 2: security baseline (R2.1-R2.8) (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `.agents/bin/push_scan.py, .agents/bin/security_check.py, .agents/lib/secret_rules.py, src/project_template/packs/security_pack.py`

### [2026-12-14 14:22 UTC] 完成任務 `TASK-004` — SPEC-003 phase 2: security baseline (R2.1-R2.8) (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: Pre-push gitleaks scan with fallback, credential/config/except guard rules, security gate, test isolation guard, hardened CI, SECURITY.md and visibility

### [2026-12-15 00:09 UTC] 專案規模 system → system (by `claude-code`)
- **原因**: 升級

### [2026-12-15 00:36 UTC] 建立任務 `TASK-005`: SPEC-003 phase 3: project scale, work scope, completion definition, CI and release tools (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-15 00:36 UTC] 完成任務 `TASK-005` — SPEC-003 phase 3: project scale, work scope, completion definition, CI and release tools (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: R0.1-R0.7, R3.1-R3.6 implemented; S1-S3, S10, S17, S19, S22-S27 covered by tests/test_spec003_phase3.py; ISSUE-007 fixed

### [2026-12-15 01:06 UTC] 建立任務 `TASK-006`: SPEC-003 phase 4: document linkage, spec tracing, plans and habit consolidation (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-15 01:06 UTC] 完成任務 `TASK-006` — SPEC-003 phase 4: document linkage, spec tracing, plans and habit consolidation (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: R4.1-R4.9 implemented; S11-S13, S17 (docs), S42, S50-S53 covered by tests/test_spec003_phase4.py; S41 moved to phase 5

### [2026-12-15 05:14 UTC] 建立任務 `TASK-007`: SPEC-003 phase 5: web and API modules (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-15 05:14 UTC] 完成任務 `TASK-007` — SPEC-003 phase 5: web and API modules (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: R5.1-R5.9 implemented; S14, S21, S41 covered by tests/test_spec003_phase5.py; generated api/web/db projects verified with uv, ruff, mypy, tests, check and a real browser

### [2026-12-15 05:22 UTC] 建立任務 `TASK-008`: SPEC-003 phase 6: standards, debt ceilings and optional tests (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-15 05:22 UTC] 完成任務 `TASK-008` — SPEC-003 phase 6: standards, debt ceilings and optional tests (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: R6.1-R6.5 implemented; S15, S16 (template side) covered by tests/test_spec003_phase6.py; source feedback statuses wait for the user's consent

### [2026-12-15 06:19 UTC] 建立任務 `TASK-009`: Release v3.7.0 (SPEC-003 complete) (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-15 06:19 UTC] 完成任務 `TASK-009` — Release v3.7.0 (SPEC-003 complete) (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: v3.7.0 tagged: SPEC-003 phases 0-6 and junior-project-hub feedback; all 111 template feedback items decided

### [2026-12-15 07:02 UTC] 建立任務 `TASK-010`: v3.7.1 CI fixes and superpowers skill split (ADR-008) (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-15 07:02 UTC] 完成任務 `TASK-010` — v3.7.1 CI fixes and superpowers skill split (ADR-008) (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: v3.7.1 released (FRAMEWORK_VERSION, README count, SessionStart hook); opentelemetry-api CVE fixed; tdd-bugfix keeps only project-specific parts (ADR-008)

### [2026-12-15 13:06 UTC] 建立任務 `TASK-011`: Implement SPEC-004 release safety and agent efficiency (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-15 13:37 UTC] 完成任務 `TASK-011` — Implement SPEC-004 release safety and agent efficiency (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: SPEC-004 implemented: safe release (clean checkout, version check, vulnerability scan, release push), idempotency tests, test --changed with graphify, doctor --agents, two skills retired, SKILL.md <= 60 lines

### [2026-12-15 14:17 UTC] 建立任務 `TASK-012`: Implement SPEC-005 shared IO and run status (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-15 17:52 UTC] 完成任務 `TASK-012` — Implement SPEC-005 shared IO and run status (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: SPEC-005 implemented: atomic_write/file_lock/RunLock, run_status with stuck detection, agentctl runs, scaffold copies with update hints, guard warning; ISSUE-015..017 fixed

### [2026-12-16 02:24 UTC] 建立任務 `TASK-013`: R-08: scan staged changes with gitleaks at commit time (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `.agents/hooks/pre-commit, .agents/bin/push_scan.py`

### [2026-12-16 02:31 UTC] 完成任務 `TASK-013` — R-08: scan staged changes with gitleaks at commit time (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: (無)

### [2026-12-21 16:28 UTC] 建立任務 `TASK-014`: R-03: strict CSP for the template hub page (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `src/project_template/entrypoints/web, src/project_template/entrypoints/web_ui.py`

### [2026-12-21 16:36 UTC] 完成任務 `TASK-014` — R-03: strict CSP for the template hub page (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: (無)

### [2026-12-21 17:32 UTC] 建立任務 `TASK-015`: Agent efficiency: fail fast in finish, concise output, route-aware inventory, push --wait-ci, slimmer PROJECT_RULES (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `.agents/bin/finish.py, .agents/bin/feature_inventory.py, .agents/bin/auto_commit.py, docs/standards/PROJECT_RULES.md`

### [2026-12-21 17:39 UTC] 完成任務 `TASK-015` — Agent efficiency: fail fast in finish, concise output, route-aware inventory, push --wait-ci, slimmer PROJECT_RULES (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: (無)

### [2026-12-21 17:51 UTC] 建立任務 `TASK-016`: SPEC-007: rules enforced by tools, noun-verb CLI, fewer reruns and shorter output (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-21 18:35 UTC] 完成任務 `TASK-016` — SPEC-007: rules enforced by tools, noun-verb CLI, fewer reruns and shorter output (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: (無)

### [2026-12-22 01:39 UTC] 建立任務 `TASK-017`: SPEC-008: changelog fragments and a handoff board without per-commit churn (ADR-010) (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-22 01:49 UTC] 建立任務 `TASK-018`: SPEC-009: run the framework from a shared per-version store instead of copying it into every project (ADR-011) (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-22 02:01 UTC] 完成任務 `TASK-017` — SPEC-008: changelog fragments and a handoff board without per-commit churn (ADR-010) (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: Commits write changelog.d fragments, finish --tag merges them, the board keeps only the task table, unattributed commits are reported; 14 SPEC-008 tests

### [2026-12-22 02:22 UTC] 完成任務 `TASK-018` — SPEC-009: run the framework from a shared per-version store instead of copying it into every project (ADR-011) (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: Framework scripts take the project root from AGENTCTL_PROJECT_ROOT when outside a project; framework path/exec/mode; hooks and skills work without .agents/bin; per-version cache fetched from [framework] source; update and CI aware; 15 SPEC-009 tests

### [2026-12-22 03:38 UTC] 建立任務 `TASK-019`: SPEC-010: more rules checked by tools, rules at the right moment, fewer manual steps, smaller MCP context, honest network errors (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-22 06:09 UTC] 完成任務 `TASK-019` — SPEC-010: more rules checked by tools, rules at the right moment, fewer manual steps, smaller MCP context, honest network errors (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: SPEC-010 implemented; every scenario has a test

### [2026-12-22 07:01 UTC] 建立任務 `TASK-020`: SPEC-011: collaboration safety, automatic records and handover, framework quality gates, faster tests (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-22 07:32 UTC] 完成任務 `TASK-020` — SPEC-011: collaboration safety, automatic records and handover, framework quality gates, faster tests (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: SPEC-011 implemented; every scenario has a test

### [2026-12-22 07:54 UTC] 建立任務 `TASK-021`: SPEC-012: fixes need an ISSUE and decisions an ADR at commit time, with a written reason to skip (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-22 08:13 UTC] 完成任務 `TASK-021` — SPEC-012: fixes need an ISSUE and decisions an ADR at commit time, with a written reason to skip (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: SPEC-012 implemented; every scenario has a test

### [2026-12-22 08:36 UTC] 建立任務 `TASK-022`: ADR-012 option C: three-way merge framework files the project edited (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-22 08:37 UTC] 完成任務 `TASK-022` — ADR-012 option C: three-way merge framework files the project edited (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: update_framework merges project-edited framework files three-way against the installed template version; *.template only on overlapping edits

### [2026-12-22 09:10 UTC] Session Closeout (結束對話收尾) (by `claude-code`)
- **檢查結果**: 測試與 Code Review Guard 通過
- **目標**: 依使用者的優化關鍵（規則不靠記憶、內容少而準、不浪費不重複、能寫成工具的都寫、專業）持續改進母版，並完成深度掃描列出的所有問題
- **錯誤與根因**: ISSUE-020～037：surgical 誤報、external 首次 commit 被擋、網路錯誤誤判（漏洞掃描、CI 狀態）、片段讓目錄樹過時、測試依賴網路與 uv 快取、雜湊被當手機號碼、docs_check 把新 ISSUE 當已根治、自動修正漏判已修改檔、autosave 讀 stdin 卡住、本機絕對連
- **下一步**: 照 ROADMAP 進行：R-12（v3.6→v3.13 升級轉移，試套用 5 個專案被 check 擋下已還原）→ R-13（更新各專案）→ R-14（Gemini 專案試 external，需先 commit 59 個檔案）→ R-11、R-07、R-06、R-10；R-15～R-20 是已知限制的修法
- **交接備註**: 下一位 Agent 請先閱讀上方看板。
- **本機對話紀錄**: `.agents/conversations/2026-12-22-1710-claude-code-summary.md`（只在這台電腦）

### [2026-12-22 09:49 UTC] 建立任務 `TASK-023`: R-12: upgrade projects from v3.6 without failing on retired files, old AGENTS.md or project findings (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `.agents/bin/update_framework.py, .agents/lib/agents_md.py, .agents/lib/framework_install.py, src/project_template/services/update_all.py, src/project_template/packs/project_docs.py, tests`

### [2026-12-22 09:59 UTC] 完成任務 `TASK-023` — R-12: upgrade projects from v3.6 without failing on retired files, old AGENTS.md or project findings (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: SPEC-013 implemented; every scenario has a test

### [2026-12-22 15:49 UTC] 建立任務 `TASK-024`: update_all adds a duplicate ROADMAP item on every update (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-22 15:50 UTC] 完成任務 `TASK-024` — update_all adds a duplicate ROADMAP item on every update (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: (無)

### [2026-12-22 17:16 UTC] 建立任務 `TASK-025`: Run progress over SSE for projects with a web page (R-07) (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `src/project_template/packs`

### [2026-12-22 17:19 UTC] 完成任務 `TASK-025` — Run progress over SSE for projects with a web page (R-07) (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: SPEC-014 implemented; every scenario has a test

### [2026-12-22 17:20 UTC] 建立任務 `TASK-026`: Browser adapter for sites that need a login (R-06) (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `.agents/skills/api-adapter-scaffold`

### [2026-12-22 17:28 UTC] 完成任務 `TASK-026` — Browser adapter for sites that need a login (R-06) (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: SPEC-015 implemented; every scenario has a test

### [2026-12-22 18:04 UTC] 建立任務 `TASK-027`: Hub shows long job progress over SSE (R-23) (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `src/project_template`

### [2026-12-22 18:09 UTC] 完成任務 `TASK-027` — Hub shows long job progress over SSE (R-23) (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: SPEC-016 implemented; every scenario has a test

### [2026-12-22 18:09 UTC] 建立任務 `TASK-028`: Framework messages in one catalog with zh-TW and en (R-10 phase 1) (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `.agents/lib, .agents/bin`

### [2026-12-22 18:14 UTC] 完成任務 `TASK-028` — Framework messages in one catalog with zh-TW and en (R-10 phase 1) (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: SPEC-017 implemented; every scenario has a test

### [2026-12-23 02:41 UTC] 建立任務 `TASK-029`: New projects use the external framework mode by default (R-09) (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-23 02:55 UTC] 完成任務 `TASK-029` — New projects use the external framework mode by default (R-09) (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: SPEC-018 implemented; every scenario has a test

### [2026-12-23 03:58 UTC] 建立任務 `TASK-030`: Framework update refreshes the GitHub action pins in project workflows (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-23 03:59 UTC] 完成任務 `TASK-030` — Framework update refreshes the GitHub action pins in project workflows (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: (無)

### [2026-12-23 05:59 UTC] Session Closeout (結束對話收尾) (by `claude-code`)
- **檢查結果**: 測試與 Code Review Guard 通過
- **目標**: 推進 ROADMAP：R-09（external 改成新專案預設）、R-10（框架訊息中英文）、R-13（更新各專案）、R-14（gemini 試用 external）、R-24～R-26（人工規則改工具檢查）、FEEDBACK_BACKLOG C2–C6，並發版、推送、更新各專案
- **錯誤與根因**: ISSUE-048：update_all 用預覽的衝突清單決定 commit，沒看自動合併後實際剩下的 *.template → 只算仍有 .template 的衝突；ISSUE-049：graphify 過期提醒拿圖譜時間比最新 commit，只改文件的 commit 也會誤報 → 只和最近一次改到程式的 commi
- **下一步**: 母版 ROADMAP 只剩 R-13（每次發版後用 update_all 更新各專案）。各專案 CI 紅燈是專案自己的程式：video R-01、junior R-02（含 Google Fonts 走 CDN）、wk13 R-04、gemini R-16（使用者在 gemini 的對話處理，已給 prompt）。可選
- **交接備註**: 母版 v3.20.1 已推送、CI 通過、Release Latest；ROADMAP 只剩 R-13
- **本機對話紀錄**: `.agents/conversations/2026-12-23-1359-claude-code-summary.md`（只在這台電腦）

### [2026-12-23 09:41 UTC] 建立任務 `TASK-031`: Prompt injection defenses: agent-side guardrails and review-guard checks (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `AGENTS.md, .agents/bin/sync_agent_adapters.py, .agents/skills/code-review-guard, docs/standards/security/prompt_injection.md`

### [2026-12-23 10:11 UTC] 完成任務 `TASK-031` — Prompt injection defenses: agent-side guardrails and review-guard checks (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: SPEC-019 implemented; every scenario has a test

### [2026-12-24 05:28 UTC] 建立任務 `TASK-032`: SPEC-021 Bash guard hook (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `.agents/bin/guard_bash.py, .agents/lib/agent_permissions.py, .agents/bin/sync_agent_adapters.py, .agents/bin/doctor.py, .agents/lib/agent_env.py, .agents/lib/messages.py, .agents/bin/agentctl.py, tests/test_spec021.py`

### [2026-12-24 05:38 UTC] 完成任務 `TASK-032` — SPEC-021 Bash guard hook (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: (無)

### [2026-12-24 05:40 UTC] 建立任務 `TASK-033`: SPEC-020 prompt injection test corpus (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `.agents/lib/injection_corpus, .agents/lib/injection_corpus.py, src/project_template/packs/ollama_pack.py, tests/test_spec020.py, docs/standards/security/prompt_injection.md, .agents/skills/tdd-bugfix`

### [2026-12-24 05:46 UTC] 完成任務 `TASK-033` — SPEC-020 prompt injection test corpus (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: (無)

### [2026-12-24 13:19 UTC] 建立任務 `TASK-034`: SPEC-022 structural hardening (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `src, tests, .agents/lib, docs/specs/022-structural-hardening.md`
