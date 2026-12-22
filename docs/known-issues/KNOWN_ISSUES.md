# 已知問題 (Known Issues)

記錄「踩過的坑」：值得記住的 bug、外部服務的怪行為、環境問題，以及它們的根本原因與修正方式。
除錯時先查這裡：`grep -rn "關鍵字" docs/known-issues .agents/conversations`（後者只在本機）。

- 新增：`python3 scripts/agentctl.py issue new <slug> --title "標題" --symptom "現象" --cause "根因" --fix "修正" --test tests/test_x.py::test_y --agent <名字>`；修好後 `agentctl issue status ISSUE-NNN resolved`（防回歸寫的測試必須存在，`agentctl check` 也會檢查）。
- 格式：[`_TEMPLATE.md`](_TEMPLATE.md)；在修正的程式碼註解加 `Refs: ISSUE-NNN`，並寫防回歸測試。
- 狀態：🔴 未解決 (open) → 🟡 已規避 (mitigated) → 🟢 已根治 (resolved)

> 命名規則：`_TEMPLATE.md` 是新增紀錄時要照著寫的範本；紀錄檔命名為 `NNN-<slug>.md`。整個專案只有根目錄一份 `README.md`。

## 總表

| ISSUE | 狀態 | 標題 | 現象 | 程式與測試 |
|---|---|---|---|---|
| [ISSUE-001](001-preview-desktop-tcc.md) | 🟡 已規避 (Mitigated) | Claude 瀏覽器預覽無法啟動 ~/Desktop 裡的網頁伺服器 | preview_start 啟動 template-web-ui 失敗：can't open file 'scripts/web_ui.py': [Errno 1] Operation not permitted | 無程式修改（macOS TCC）；規避方式見檔案；`WebUiIntegrationTest` 不受影響 |
| [ISSUE-002](002-unquoted-python-path.md) | 🟢 已根治 (Resolved) | Python 路徑有空格時，migration --verify 的 check 失敗 | /bin/sh: /Users/limchinkun/Desktop/projects/01: No such file or directory | `.agents/skills/legacy-migration/scripts/migration_status.py`；`tests/test_framework.py`（`PY_CMD`、`MigrationTest`） |
| [ISSUE-003](003-template-release-version.md) | 🟢 已根治 (Resolved) | 母版 finish --tag 只更新 pyproject.toml，不更新 FRAMEWORK_VERSION 與 uv.lock | 發版後 pyproject 與 FRAMEWORK_VERSION 不一致，專案仍記錄舊框架版本，CI uv sync --locked 失敗 | .agents/lib/project_config.py、.agents/project.toml；`tests/test_release_fixes.py` |
| [ISSUE-004](004-closeout-symlink-root-detection.md) | 🟢 已根治 (Resolved) | 全域軟連結調用時 closeout_runner 專案根目錄誤判 | 子專案收尾時執行母版測試並報告母版狀態 | `.agents/skills/session-closeout/scripts/closeout_runner.py`（`find_root` 改優先 `Path.cwd()`） |
| [ISSUE-005](005-secret-regex-lookbehind-false-positive.md) | 🟢 已根治 (Resolved) | API Key 正則檢測在單字後綴為 sk- 時產生偽陽性 | 包含 Risk-Task 等單字的檔案被誤判為 API Key | `.agents/lib/project_config.py`、`review_guard.py`、`pre-commit`（加入負向零寬斷言） |
| [ISSUE-006](006-graphify-closeout-and-hook-detach.md) | 🟢 已根治 (Resolved) | session-closeout 未同步更新 Graphify，且 hook 背景子行程易被終端結束中斷 | `.hook.lock` 與空 `.hook.log` 殘留且 `graph.json` 未隨 commit 更新 | `.agents/skills/session-closeout/scripts/closeout_runner.py`、`.agents/hooks/graphify-refresh.sh`；`tests/test_tier1_tier2.py` |
| [ISSUE-007](007-gitleaks-lockfile-hash-false-positive.md) | 🟢 已根治 (Resolved) | gitleaks 把 framework.lock 的雜湊誤判成金鑰，新專案第一次推送被擋下 | 安裝 gitleaks 後，任何新專案第一次 git push 都被 pre-push 擋下：.agents/framework.lock 中 secret_rules.py、fastapi_mcp.md 等行被回報為 generic-api-key。沒裝 gitleaks 時（備用規則）不會發生，所以階段 2 的測試沒有發現。 | .agents/lib/gitleaks-base.toml |
| [ISSUE-008](008-gitleaks-email-rule-escaped-newline.md) | 🟢 已根治 (Resolved) | gitleaks 的 email 規則把程式字串裡的換行跳脫字元後的 @ 當成 email | 安裝 gitleaks 後，推送掃描把 `tests/test_spec003_phase3.py` 中 `'pass\n\n@mcp.tool()'` 這種字串回報為 pii-email（把跳脫字元的 `n` 和後面的 `@mcp.tool` 連成一個 email）。內建備用規則不會誤判，兩套掃描結果不一致。 | .agents/lib/gitleaks-base.toml |
| [ISSUE-009](009-readme-facts-counts-ignored-files.md) | 🟢 已根治 (Resolved) | README 測試數量把 git 忽略的檔案也算進去 | 本機數 230、CI 數 229，CI 的 check 失敗 | .agents/bin/readme_facts.py |
| [ISSUE-010](010-session-hook-duplicated-on-sync.md) | 🟢 已根治 (Resolved) | agentctl sync 每次都再加一份 SessionStart hook | 累積 13 份 hook，每次開對話執行 13 次 status --brief，浪費 token | .agents/bin/sync_agent_adapters.py |
| [ISSUE-011](011-commit-does-not-refresh-handoff-board.md) | 🟢 已根治 (Resolved) | agentctl commit 不更新交接看板 | 任務完成後的每個 commit 都被警告沒有更新看板 | .agents/bin/auto_commit.py、.agents/bin/agent_task.py |
| [ISSUE-012](012-spec-trace-fixture-and-moved-scenarios.md) | 🟢 已根治 (Resolved) | 規格追蹤把測試樣本字串當成真的標註，且不認得移到別份規格的場景 | SPEC-005 顯示 1/8 有測試；已移走的場景仍列為缺測試 | .agents/bin/spec_trace.py |
| [ISSUE-013](013-changed-tests-silently-passed.md) | 🟢 已根治 (Resolved) | check --changed 找不到相關測試時直接算通過 | 改到的程式沒有測試提到檔名時一個測試都沒跑就通過 | .agents/lib/test_select.py |
| [ISSUE-014](014-framework-lock-timestamp-not-idempotent.md) | 🟢 已根治 (Resolved) | framework.lock 每次都寫入新時間，update 不冪等；發版 commit 不更新交接看板 | v3.8.0 tag 的 CI 失敗（第二次 update 改了 lock）；發版後提示沒有更新看板 | .agents/lib/framework_install.py、.agents/bin/finish.py |
| [ISSUE-015](015-graphify-hook-test-race.md) | 🟢 已根治 (Resolved) | graphify hook 測試的「遺留鎖」步驟和背景更新競速 | 測試時好時壞：找不到 removed a stale lock | tests/test_tier1_tier2.py |
| [ISSUE-016](016-feedback-write-made-files-private.md) | 🟢 已根治 (Resolved) | 改進建議寫入後檔案權限變成 600，且同時寫入會互相覆蓋 | TEMPLATE_FEEDBACK.md 變成 600；同時更新會遺失修改 | src/project_template/services/feedback.py |
| [ISSUE-017](017-roadmap-rows-in-wrong-table.md) | 🟢 已根治 (Resolved) | ROADMAP 新增的需求列放進了「待辦（#NN）」表 | R-03～R-06 出現在 5 欄的表格裡、欄位錯位 | .agents/lib/roadmap.py |
| [ISSUE-018](018-commit-and-push-secret-scans-differ.md) | 🟢 已根治 (Resolved) | commit 時與推送時的秘密掃描規則不同，假值到推送才被擋 | v3.9.0 推送被 gitleaks 擋；修正後 CI 版面測試失敗 | .agents/hooks/pre-commit、.agents/bin/push_scan.py、.gitleaksignore、src/project_template/packs/security_pack.py |
| [ISSUE-019](019-release-latest-label-on-older-version.md) | 🟢 已根治 (Resolved) | 補建舊版本的 GitHub Release 會搶走 Latest 標記 | v3.9.0 補建後被標成 Latest，v3.9.1 反而不是 | .agents/bin/release_tag.py |
| [ISSUE-020](020-surgical-counts-deleted-functions.md) | 🟢 已根治 (Resolved) | Surgical comment check counts the docstring of a function deleted as a whole | SPEC-008 刪除了兩個已經沒有用的函式（`agent_task._git_info`、`scan_compliance.board_freshness_issues`），母版… | `.agents/skills/code-review-guard/scripts/review_guard.py` |
| [ISSUE-021](021-external-mode-first-commit-blocked.md) | 🟢 已根治 (Resolved) | The first commit after switching to external mode was blocked by the gitleaks config and the test-deletion guard | SPEC-009 S9 的端對端測試：專案切到 `external` 後，第一個 `agentctl commit` 失敗（發版前由測試抓到，沒有影響任何專案）。 | `.agents/lib/gitleaks-base.toml`、`.agents/bin/push_scan.py`、`.agents/bin/check_commit_msg.py` |
| [ISSUE-022](022-vuln-scan-network-error-reported-as-vulnerability.md) | 🟢 已根治 (Resolved) | A network timeout during the vulnerability scan was reported as a known vulnerability | 發 v3.11.0 時 `agentctl release prepare` 停在「依賴有已知漏洞」，實際上 pip-audit 是連 pypi.org 逾時。 | `.agents/lib/release_tools.py` |
| [ISSUE-023](023-tree-lists-changelog-fragments.md) | 🟢 已根治 (Resolved) | The project tree listed CHANGELOG fragments and went stale after every commit | 發 v3.11.0 時 `release prepare` 停在「所有變更都已 commit」：`docs/architecture/PROJECT_TREE.md` 少列了上一個… | `.agents/bin/update_tree.py` |
| [ISSUE-024](024-closeout-test-downloads-python.md) | 🟢 已根治 (Resolved) | The closeout graphify test emptied HOME, so uv run tried to download Python and the test needed the network | 發 v3.11.0 時 `release prepare` 在乾淨 checkout 跑完整測試，只有這個測試失敗；之前幾次完整測試都通過。 | `tests/test_tier1_tier2.py` |
| [ISSUE-025](025-ci-status-unreadable-reported-as-failure.md) | 🟢 已根治 (Resolved) | An unreadable CI status (network timeout) was reported as a CI failure | 推送 v3.11.0 後，`release push --yes` 印出「❌ CI 沒有通過」，並建議發 v3.11.1 修正；實際上 CI 兩個 run 都還在執行，之後都成功。 | `.agents/bin/ci_status.py`、`.agents/bin/release_tag.py` |
| [ISSUE-026](026-new-issue-read-as-resolved.md) | 🟢 已根治 (Resolved) | docs_check read every new ISSUE as resolved because the template hint text says 已根治 | check failed on a brand-new ISSUE: 狀態矛盾 標「已根治」但「防回歸」沒有寫測試, while its status line said 🔴 未解決 (Open) | `.agents/bin/docs_check.py` |
| [ISSUE-027](027-generated-fix-to-dirty-file-missed.md) | 🟢 已根治 (Resolved) | A generated fix to an already modified or untracked file was not reported | check printed no auto-update line although docs_check --fix had added a back-link to a new, untracked SPEC | `.agents/bin/auto_commit.py` |
| [ISSUE-028](028-tests-need-uv-cache.md) | 🟢 已根治 (Resolved) | Two tests ran uv inside scaffolded projects and passed only where uv's cache already held mypy | CI of v3.12.0 failed: test_verify_requires_full_compliance and test_closeout_blocks_foreign_in_progress_task_unless_scoped_or_forced; uv said 'mypy was not found in the cache … the network was disabled' | -（環境或流程問題，沒有對應程式） |
| [ISSUE-029](029-hash-read-as-phone-number.md) | 🟢 已根治 (Resolved) | The built-in push scan read a SHA-256 in framework.lock as a Taiwan mobile number | Pushes from new projects were blocked: '.agents/framework.lock:48 phone 09***' once the file hashes happened to contain 09 followed by eight digits | `.agents/lib/secret_rules.py` |
| [ISSUE-030](030-status-unclosed-warning-after-commit.md) | 🟢 已根治 (Resolved) | status kept warning about an unclosed session after its files were committed | 修正 commit：a696d0c。手動保存 WIP 快照後把檔案都 commit 了，`status --brief` 仍顯示「上一次對話沒有收尾」 | `.agents/bin/agentctl.py` |
| [ISSUE-031](031-opentelemetry-cve-2026-126360.md) | 🟢 已根治 (Resolved) | opentelemetry-api 1.45.1 had a known vulnerability (CVE-2026-126360) | 修正 commit：d8ebe11（TASK-009）。發版前的漏洞掃描（pip-audit）回報 opentelemetry-api 1.45.1 有 CVE-2026-126360 | -（環境或流程問題，沒有對應程式） |
| [ISSUE-032](032-ts-multiline-signature-missed.md) | 🟢 已根治 (Resolved) | code-review-guard missed undocumented TypeScript exports with multi-line signatures | 修正 commit：1b9419a（junior-project-hub 回饋）。多行參數的 TS 函式沒有 JSDoc 也沒被抓到；一行的箭頭函式大小算錯 | `.agents/skills/code-review-guard/scripts/review_guard.py` |
| [ISSUE-033](033-closeout-skips-commit-in-external-mode.md) | 🟢 已根治 (Resolved) | closeout silently skipped the commit in external mode | 修正 commit：8a0f0b8（SPEC-011 實作時發現）。專案切到 external 模式後執行收尾，回報成功卻沒有 commit | `.agents/skills/session-closeout/scripts/closeout_runner.py` |
| [ISSUE-034](034-parallel-tests-used-system-python.md) | 🟢 已根治 (Resolved) | agentctl test --parallel ran the tests with the system python3 | 修正 commit：8a0f0b8（SPEC-011 實作時發現）。`agentctl test --parallel` 有 8 個測試類別因 No module named fastapi／mcp 失敗 | `.agents/bin/test_cmd.py` |
| [ISSUE-035](035-wip-snapshot-cut-first-path.md) | 🟢 已根治 (Resolved) | the WIP snapshot cut the leading dot off the first changed file | 修正 commit：8a0f0b8（SPEC-011 實作時發現）。docs/history 摘要的第一個檔名是 agents/bin/agent_task.py（少了開頭的 .） | `.agents/bin/handover.py` |
| [ISSUE-036](036-autosave-waits-on-open-stdin.md) | 🟢 已根治 (Resolved) | conversations autosave waited forever when stdin was open but silent | SPEC-012 實作時發現：測試裡執行 `conversations autosave`（沒有 hook 資料）卡住超過 5 分鐘 | `.agents/bin/handover.py` |
