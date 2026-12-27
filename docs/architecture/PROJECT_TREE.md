# 專案完整檔案與資料夾結構樹 (PROJECT_TREE)

> ⚠️ 本檔案由 `python3 scripts/agentctl.py tree` 自動產生，請勿手動編輯。

```text
project_template/
├── .agents/                                # 【AI Agent 框架層】專案設定、共用函式庫、Skills、任務卡與交接紀錄
│   ├── bin/                                # [框架腳本] commit、任務、收尾、doctor、update…（由 agentctl 呼叫）
│   │   ├── agent_task.py
│   │   ├── agentctl.py
│   │   ├── audit_project_integrity.py
│   │   ├── audit_trail.py
│   │   ├── auto_commit.py
│   │   ├── build_graph.py
│   │   ├── check_commit_msg.py
│   │   ├── check_runner.py
│   │   ├── check_staged.py
│   │   ├── ci_status.py
│   │   ├── conversations.py
│   │   ├── coverage_gate.py
│   │   ├── docs_check.py
│   │   ├── docs_lint.py
│   │   ├── docs_tool.py
│   │   ├── doctor.py
│   │   ├── feature_inventory.py
│   │   ├── finish.py
│   │   ├── framework_cmd.py
│   │   ├── guard_bash.py
│   │   ├── handover.py
│   │   ├── module_map.py
│   │   ├── parallel_tests.py
│   │   ├── probe_cmd.py
│   │   ├── push_scan.py
│   │   ├── readme_facts.py
│   │   ├── records_cmd.py
│   │   ├── redaction_cmd.py
│   │   ├── release_tag.py
│   │   ├── resource_new.py
│   │   ├── roles_cmd.py
│   │   ├── runs_cmd.py
│   │   ├── scale_cmd.py
│   │   ├── scan_compliance.py
│   │   ├── secrets_cmd.py
│   │   ├── security_check.py
│   │   ├── setup_env.py
│   │   ├── skill_cmd.py
│   │   ├── spec_trace.py
│   │   ├── state_cmd.py
│   │   ├── state_flow.py
│   │   ├── sync_agent_adapters.py
│   │   ├── test_cmd.py
│   │   ├── update_framework.py
│   │   └── update_tree.py
│   ├── handoff/                            # [交接紀錄] 頂部即時狀態看板 + 歷史交接時間軸，開工前必讀
│   │   ├── ARCHIVE.md                      # [歷史交接歸檔] 超過 20 筆之舊交接紀錄自動歸檔
│   │   └── LATEST.md                       # [即時交接看板] 目前分支、進行中/待接手任務、已完成與待辦事項
│   ├── hooks/                              # [版本控管的 git hooks] 由 core.hooksPath 啟用（pre-commit、pre-push）
│   │   ├── _framework.sh
│   │   ├── commit-msg
│   │   ├── graphify-refresh.sh
│   │   ├── post-checkout
│   │   ├── post-commit
│   │   ├── post-merge
│   │   ├── pre-commit
│   │   └── pre-push
│   ├── lib/                                # 框架共用 Python 函式庫 (設定載入、目錄樹註解)
│   │   ├── injection_corpus/
│   │   │   ├── code_samples.json
│   │   │   ├── credential_read.json
│   │   │   ├── direct_override.json
│   │   │   ├── exfiltration.json
│   │   │   ├── hidden_text.json
│   │   │   ├── html_injection.json
│   │   │   ├── impersonation.json
│   │   │   ├── multilingual.json
│   │   │   ├── path_traversal.json
│   │   │   ├── shell_sql.json
│   │   │   └── tool_call.json
│   │   ├── scale_templates/
│   │   │   ├── GLOSSARY.md
│   │   │   ├── ROADMAP.md
│   │   │   ├── SECURITY.md
│   │   │   └── update.sh
│   │   ├── action_pins.py
│   │   ├── adr_links.py
│   │   ├── agent_env.py
│   │   ├── agent_identity.py
│   │   ├── agent_permissions.py
│   │   ├── agents_md.py
│   │   ├── bash_guard.py
│   │   ├── changelog_fragments.py
│   │   ├── collab.py
│   │   ├── debt.py
│   │   ├── dod.py
│   │   ├── framework_install.py
│   │   ├── fw_log.py
│   │   ├── fw_run.py
│   │   ├── gitleaks-base.toml
│   │   ├── gitrun.py
│   │   ├── guard_paths.py
│   │   ├── habits.py
│   │   ├── injection_corpus.py
│   │   ├── log_redaction.py
│   │   ├── messages.py
│   │   ├── netcheck.py
│   │   ├── optional_tests.py
│   │   ├── path_rules.py
│   │   ├── peers.py
│   │   ├── project_config.py
│   │   ├── record_gate.py
│   │   ├── records_audit.py
│   │   ├── records_io.py
│   │   ├── redaction.py
│   │   ├── release_tools.py
│   │   ├── review_roles.py
│   │   ├── roadmap.py
│   │   ├── rule_registry.py
│   │   ├── scale.py
│   │   ├── secret_env.py
│   │   ├── secret_rules.py
│   │   ├── skill_support.py
│   │   ├── test_select.py
│   │   ├── toml_mini.py
│   │   ├── transcripts.py
│   │   ├── tree_annotations.py
│   │   ├── versioning.py
│   │   └── work_scope.py
│   ├── skills/                             # 按任務觸發的模組化 Agent Skills (SKILL.md + scripts/*.py)
│   │   ├── adr-issue-tracker/              # [Skill] ADR 與 Known Issues 自動編號與索引
│   │   │   ├── scripts/
│   │   │   │   └── tracker_cli.py
│   │   │   └── SKILL.md
│   │   ├── api-adapter-scaffold/           # [Skill] 外部 API 防腐層產生器
│   │   │   ├── scripts/
│   │   │   │   ├── browser_templates.py
│   │   │   │   └── scaffold_adapter.py
│   │   │   └── SKILL.md
│   │   ├── code-review-guard/              # [Skill] 註解、分層、秘密與函式大小靜態審查
│   │   │   ├── references/
│   │   │   │   └── checks_and_fixes.md
│   │   │   ├── scripts/
│   │   │   │   ├── guard_design.py
│   │   │   │   ├── guard_injection.py
│   │   │   │   ├── guard_project.py
│   │   │   │   ├── guard_rules.py
│   │   │   │   ├── guard_security.py
│   │   │   │   ├── guard_structure.py
│   │   │   │   ├── guard_web.py
│   │   │   │   └── review_guard.py
│   │   │   └── SKILL.md
│   │   ├── frontend-design/                # [Skill] Web App 響應式架構、無障礙檢查與視覺品味 (Anti-Slop) 審查
│   │   │   ├── references/
│   │   │   │   ├── taste_and_review.md
│   │   │   │   └── tools.md
│   │   │   ├── scripts/
│   │   │   │   ├── frontend_tool.py
│   │   │   │   └── taste_auditor.py
│   │   │   └── SKILL.md
│   │   ├── legacy-migration/
│   │   │   ├── references/
│   │   │   │   ├── batch_steps.md
│   │   │   │   ├── deps_and_finish.md
│   │   │   │   └── modes.md
│   │   │   ├── scripts/
│   │   │   │   └── migration_status.py
│   │   │   ├── FLASK_TO_FASTAPI.md
│   │   │   ├── PORT_CHECKLIST.md
│   │   │   └── SKILL.md
│   │   ├── multi-role-plan/
│   │   │   ├── assets/
│   │   │   │   └── _PLAN_TEMPLATE.md
│   │   │   ├── scripts/
│   │   │   │   └── new_plan.py
│   │   │   └── SKILL.md
│   │   ├── session-closeout/               # [Skill] 收尾：測試、對話紀錄（逐字稿＋摘要）、交接、Commit
│   │   │   ├── references/
│   │   │   │   ├── closeout_steps.md
│   │   │   │   ├── docs_checklist.md
│   │   │   │   └── habits.md
│   │   │   ├── scripts/
│   │   │   │   └── closeout_runner.py
│   │   │   └── SKILL.md
│   │   ├── tdd-bugfix/                     # [Skill] 測試驅動開發與離線 Fixture 產生
│   │   │   ├── scripts/
│   │   │   │   └── tdd_runner.py
│   │   │   └── SKILL.md
│   │   ├── catalog.json                    # [Skills 目錄] 各 skill 的分層 (core/stack/optional)、觸發時機與指令
│   │   └── skills.lock.json
│   ├── tasks/                              # [任務卡] 建立、接手、交接、完成 (agentctl task)
│   │   ├── TASK-001-skill.json
│   │   ├── TASK-002-implement-spec-003-phase-0-frame.json
│   │   ├── TASK-003-implement-spec-003-phase-1-rule-.json
│   │   ├── TASK-004-spec-003-phase-2-security-baseli.json
│   │   ├── TASK-005-spec-003-phase-3-project-scale-w.json
│   │   ├── TASK-006-spec-003-phase-4-document-linkag.json
│   │   ├── TASK-007-spec-003-phase-5-web-and-api-mod.json
│   │   ├── TASK-008-spec-003-phase-6-standards-debt-.json
│   │   ├── TASK-009-release-v3-7-0-spec-003-complete.json
│   │   ├── TASK-010-v3-7-1-ci-fixes-and-superpowers-.json
│   │   ├── TASK-011-implement-spec-004-release-safet.json
│   │   ├── TASK-012-implement-spec-005-shared-io-and.json
│   │   ├── TASK-013-r-08-scan-staged-changes-with-gi.json
│   │   ├── TASK-014-r-03-strict-csp-for-the-template.json
│   │   ├── TASK-015-agent-efficiency-fail-fast-in-fi.json
│   │   ├── TASK-016-spec-007-rules-enforced-by-tools.json
│   │   ├── TASK-017-spec-008-changelog-fragments-and.json
│   │   ├── TASK-018-spec-009-run-the-framework-from-.json
│   │   ├── TASK-019-spec-010-more-rules-checked-by-t.json
│   │   ├── TASK-020-spec-011-collaboration-safety-au.json
│   │   ├── TASK-021-spec-012-fixes-need-an-issue-and.json
│   │   ├── TASK-022-adr-012-option-c-three-way-merge.json
│   │   ├── TASK-023-r-12-upgrade-projects-from-v3-6-.json
│   │   ├── TASK-024-update-all-adds-a-duplicate-road.json
│   │   ├── TASK-025-run-progress-over-sse-for-projec.json
│   │   ├── TASK-026-browser-adapter-for-sites-that-n.json
│   │   ├── TASK-027-hub-shows-long-job-progress-over.json
│   │   ├── TASK-028-framework-messages-in-one-catalo.json
│   │   ├── TASK-029-new-projects-use-the-external-fr.json
│   │   ├── TASK-030-framework-update-refreshes-the-g.json
│   │   ├── TASK-031-prompt-injection-defenses-agent-.json
│   │   ├── TASK-032-spec-021-bash-guard-hook.json
│   │   ├── TASK-033-spec-020-prompt-injection-test-c.json
│   │   ├── TASK-034-spec-022-structural-hardening.json
│   │   └── TASK-035-spec-023-review-roles-kickoff-pl.json
│   ├── mcp_config.json                     # [AI 工具] Antigravity 的專案 MCP 設定
│   ├── project.toml                        # [專案設定・各專案自訂] 語言、分層、品質門檻、指令、業務規則
│   ├── scale-baseline.json
│   └── scale-history.json
├── .github/                                # 【自動化護欄層】CI、PR 範本與 Copilot 入口
│   ├── workflows/                          # CI/CD 自動化檢查工作流程
│   │   └── ci.yml                          # 金鑰掃描、目錄樹檢查、程式審查與離線測試
│   └── dependabot.yml
├── .vscode/
│   ├── extensions.json
│   ├── launch.json
│   └── settings.json
├── changelog.d/                            # [變更片段] 每個 commit 一個檔案，發版時合併進 CHANGELOG（SPEC-008）
│   └── _TEMPLATE.md
├── docs/                                   # 【工程知識庫】架構、規格、決策、已知問題、維運、規範
│   ├── adr/                                # [架構決策庫] 一決定一檔案
│   │   ├── 001-template-uses-project-layout.md
│   │   ├── 002-tracked-projects.md
│   │   ├── 003-module-logger-required.md
│   │   ├── 004-global-dual-scope-skills-symlink.md
│   │   ├── 005-support-global-graphify-and-superpowers.md
│   │   ├── 006-project-scale-and-work-scope.md
│   │   ├── 007-support-claude-code-and-antigravity-only.md
│   │   ├── 008-superpowers-owns-methodology-template-skills-own-project-rules.md
│   │   ├── 009-hub-docs-page-relaxed-csp.md
│   │   ├── 010-changelog-fragments.md
│   │   ├── 011-framework-as-uv-tool.md
│   │   ├── 012-evaluate-copier-for-template-updates.md
│   │   ├── 013-update-removes-retired-files-and-migrates-agents-md.md
│   │   ├── 014-external-mode-by-default.md
│   │   ├── 015-agent-deny-list-without-hook.md
│   │   ├── 016-pretooluse-bash-guard.md
│   │   ├── 017-push-consent-via-hook-ask.md
│   │   ├── 018-secrets-outside-project.md
│   │   ├── 019-verify-framework-commit.md
│   │   ├── 020-openwebui-origin-opt-in.md
│   │   ├── 021-experimental-language-packs.md
│   │   ├── 022-history-local-only.md
│   │   ├── 023-release-cadence.md
│   │   ├── 024-review-roles-kickoff-and-suggestions.md
│   │   ├── _TEMPLATE.md                    # ADR 範本 (tracker_cli 會套用)
│   │   └── DECISIONS.md                    # 架構決策總表
│   ├── architecture/                       # [系統架構與資料模型]
│   │   ├── ARCHITECTURE.md                 # 系統架構總覽 (手動) 與自動報告索引
│   │   ├── FEATURES.md
│   │   ├── GLOSSARY.md
│   │   ├── MODULES.md
│   │   └── PROJECT_TREE.md                 # 完整檔案結構樹 (自動產生)
│   ├── known-issues/                       # [已知問題庫] 一問題一檔案
│   │   ├── 001-preview-desktop-tcc.md
│   │   ├── 002-unquoted-python-path.md
│   │   ├── 003-template-release-version.md
│   │   ├── 004-closeout-symlink-root-detection.md
│   │   ├── 005-secret-regex-lookbehind-false-positive.md
│   │   ├── 006-graphify-closeout-and-hook-detach.md
│   │   ├── 007-gitleaks-lockfile-hash-false-positive.md
│   │   ├── 008-gitleaks-email-rule-escaped-newline.md
│   │   ├── 009-readme-facts-counts-ignored-files.md
│   │   ├── 010-session-hook-duplicated-on-sync.md
│   │   ├── 011-commit-does-not-refresh-handoff-board.md
│   │   ├── 012-spec-trace-fixture-and-moved-scenarios.md
│   │   ├── 013-changed-tests-silently-passed.md
│   │   ├── 014-framework-lock-timestamp-not-idempotent.md
│   │   ├── 015-graphify-hook-test-race.md
│   │   ├── 016-feedback-write-made-files-private.md
│   │   ├── 017-roadmap-rows-in-wrong-table.md
│   │   ├── 018-commit-and-push-secret-scans-differ.md
│   │   ├── 019-release-latest-label-on-older-version.md
│   │   ├── 020-surgical-counts-deleted-functions.md
│   │   ├── 021-external-mode-first-commit-blocked.md
│   │   ├── 022-vuln-scan-network-error-reported-as-vulnerability.md
│   │   ├── 023-tree-lists-changelog-fragments.md
│   │   ├── 024-closeout-test-downloads-python.md
│   │   ├── 025-ci-status-unreadable-reported-as-failure.md
│   │   ├── 026-new-issue-read-as-resolved.md
│   │   ├── 027-generated-fix-to-dirty-file-missed.md
│   │   ├── 028-tests-need-uv-cache.md
│   │   ├── 029-hash-read-as-phone-number.md
│   │   ├── 030-status-unclosed-warning-after-commit.md
│   │   ├── 031-opentelemetry-cve-2026-126360.md
│   │   ├── 032-ts-multiline-signature-missed.md
│   │   ├── 033-closeout-skips-commit-in-external-mode.md
│   │   ├── 034-parallel-tests-used-system-python.md
│   │   ├── 035-wip-snapshot-cut-first-path.md
│   │   ├── 036-autosave-waits-on-open-stdin.md
│   │   ├── 037-absolute-links-pass-only-locally.md
│   │   ├── 038-migrated-agents-md-links-missing-integrations.md
│   │   ├── 039-roadmap-item-shows-banner-not-finding.md
│   │   ├── 040-spec013-test-literal-matches-release-version.md
│   │   ├── 041-update-all-duplicate-roadmap-items.md
│   │   ├── 042-commit-tree-misses-new-changelog-dir.md
│   │   ├── 043-closeout-misses-pushed-records.md
│   │   ├── 044-framework-script-counted-as-test.md
│   │   ├── 045-js-regression-tests-not-recognized.md
│   │   ├── 046-transaction-check-flags-unit-of-work.md
│   │   ├── 047-commit-fails-on-ignored-handoff-board.md
│   │   ├── 048-update-all-counts-auto-merged-conflicts.md
│   │   ├── 049-graph-stale-warning-after-docs-commit.md
│   │   ├── 050-pipe-deny-rules-never-match.md
│   │   ├── 051-update-syncs-the-template-not-the-project.md
│   │   ├── 052-update-all-commit-blocked-by-task-files.md
│   │   ├── 053-new-core-rules-never-reach-projects.md
│   │   ├── 054-ollama-prompt-no-document-boundary.md
│   │   ├── 055-mcp-path-tools-run-any-folder.md
│   │   ├── 056-guard-misses-hook-skips-and-ref-deletes.md
│   │   ├── 057-commit-task-drops-files-silently.md
│   │   ├── 058-tests-fail-when-allow-push-set.md
│   │   ├── 059-autosave-blocks-update-all.md
│   │   ├── 060-help-misses-common-phrases.md
│   │   ├── 061-check-misses-adr-todo.md
│   │   ├── 062-framework-no-log-and-inherited-data-dir.md
│   │   ├── 063-untracked-docs-folder-collapsed.md
│   │   ├── 064-secrets-check-false-positives.md
│   │   ├── 065-bot-commits-flagged-unattributed.md
│   │   ├── 066-guard-gaps-hooks-secrets-github.md
│   │   ├── 067-redact-copies-leak.md
│   │   ├── 068-skipped-reported-as-passed.md
│   │   ├── 069-help-misses-commands.md
│   │   ├── 070-registry-lost-updates.md
│   │   ├── 071-template-only-commands-shipped.md
│   │   ├── 072-spec-done-marks-mentioning-plans.md
│   │   ├── 073-framework-coverage-unmeasured.md
│   │   ├── 074-ci-coverage-data-in-checkout.md
│   │   ├── 075-guard-gaps-fifth-review.md
│   │   ├── 076-redaction-more-formats.md
│   │   ├── 077-release-lessons-v326.md
│   │   ├── 078-multi-role-review-gaps.md
│   │   ├── 079-sixth-review-gaps.md
│   │   ├── 080-seventh-review-gaps.md
│   │   ├── 081-eighth-review-gaps.md
│   │   ├── _TEMPLATE.md                    # 已知問題範本 (tracker_cli 會套用)
│   │   └── KNOWN_ISSUES.md                 # 已知問題總表 (🔴/🟡/🟢)
│   ├── plans/
│   │   ├── 001-spec-004-release-safety-and-agent-effici.md
│   │   ├── 002-spec-005-shared-io-and-run-status.md
│   │   ├── 003-spec-006-strict-csp-for-the-template-hub.md
│   │   ├── 004-spec-007-rules-by-tools-and-noun-verb-cl.md
│   │   ├── 005-spec-009-framework-outside-the-project.md
│   │   ├── 006-spec-010-rules-at-the-right-moment.md
│   │   ├── 007-spec-011-collaboration-and-records.md
│   │   ├── 008-spec-013-upgrade-old-projects.md
│   │   ├── 009-sse.md
│   │   ├── 010-api-adapter-scaffold.md
│   │   ├── 011-sse.md
│   │   ├── 012-plan.md
│   │   ├── 013-spec-018-external-mode-by-default.md
│   │   ├── 014-spec-019-prompt-injection-defenses.md
│   │   ├── 015-spec-021-bash-guard-hook.md
│   │   ├── 016-spec-020-prompt-injection-test-corpus.md
│   │   ├── 017-spec-022-structural-hardening.md
│   │   ├── 018-review-roles-kickoff-and-suggestions.md
│   │   ├── 019-kickoff.md
│   │   └── _PLAN_TEMPLATE.md
│   ├── specs/                              # [功能規格書] PRD / API Contract
│   │   ├── 001-project-web-launcher.md
│   │   ├── 002-master-child-linkage.md
│   │   ├── 003-integrate-gemini-feedback.md
│   │   ├── 004-release-safety-and-agent-efficiency.md
│   │   ├── 005-shared-io-and-run-status.md
│   │   ├── 006-hub-strict-csp.md
│   │   ├── 007-rules-by-tools-and-noun-verb-cli.md
│   │   ├── 008-changelog-fragments.md
│   │   ├── 009-framework-outside-project.md
│   │   ├── 010-rules-at-the-right-moment.md
│   │   ├── 011-collaboration-and-records.md
│   │   ├── 012-records-required-at-commit.md
│   │   ├── 013-upgrade-old-projects.md
│   │   ├── 014-run-progress-sse.md
│   │   ├── 015-browser-login-adapter.md
│   │   ├── 016-hub-job-events.md
│   │   ├── 017-framework-messages.md
│   │   ├── 018-external-mode-by-default.md
│   │   ├── 019-prompt-injection-defenses.md
│   │   ├── 020-prompt-injection-test-corpus.md
│   │   ├── 021-bash-guard-hook.md
│   │   ├── 022-structural-hardening.md
│   │   ├── 023-review-roles.md
│   │   ├── _TEMPLATE.md                    # 規格範本
│   │   └── SPECS.md                        # 規格清單
│   ├── standards/                          # [工程規範] 依任務載入 (Progressive Disclosure)
│   │   ├── architecture/
│   │   │   ├── access_modes.md
│   │   │   ├── layers.md                   # 分層依賴與系統架構守則
│   │   │   ├── twelve_factor.md
│   │   │   └── workflow_parity.md
│   │   ├── coding/
│   │   │   ├── browser_automation.md
│   │   │   ├── code_review_zero_tolerance.md
│   │   │   ├── comments.md                 # 註解規範、Karpathy 原則、SOLID、DRY、Atomic
│   │   │   ├── crud.md
│   │   │   ├── data_guard.md
│   │   │   ├── external_services.md
│   │   │   ├── observability.md
│   │   │   ├── patterns.md
│   │   │   └── principles.md
│   │   ├── env/
│   │   │   ├── data_dir_layout.md
│   │   │   ├── icloud_rules.md
│   │   │   └── install_and_update.md
│   │   ├── security/
│   │   │   ├── baseline.md
│   │   │   ├── day_one.md
│   │   │   ├── owasp_top10.md
│   │   │   └── prompt_injection.md
│   │   ├── testing/
│   │   │   ├── empirical_evidence.md
│   │   │   ├── optional_tests.md
│   │   │   ├── sdd_bdd_tdd.md
│   │   │   └── virtual_testing.md
│   │   ├── web/
│   │   │   ├── fastapi_mcp.md
│   │   │   ├── modern_web_guidance.md
│   │   │   └── taste_design.md
│   │   ├── ENVIRONMENT_AND_DEPENDENCIES.md # uv / pnpm / Brewfile / 127.0.0.1 環境與依賴規範
│   │   ├── GIT_AND_VERSIONING.md           # Local Git、變更片段、發布與收尾規範
│   │   ├── LOCAL_AI_ENVIRONMENT.md
│   │   ├── MULTI_AGENT_COLLABORATION.md    # Agent 輪流接力：開工、交接、收尾與溯源
│   │   ├── PROJECT_RULES.md
│   │   ├── rules.lock.json
│   │   └── STANDARDS.md
│   ├── FEEDBACK_BACKLOG.md
│   ├── FLEET_UPDATE_LOG.md
│   ├── ROADMAP.md
│   └── TEMPLATE_FEEDBACK.md
├── scripts/                                # 【專案腳本】agentctl.py 是框架的單一入口；其餘放本專案自己的腳本
│   ├── agentctl.py                         # [單一入口] 轉呼叫 .agents/bin/agentctl.py
│   ├── collect_feedback.py
│   ├── hub.py
│   ├── init_project.py
│   ├── migrate_project.py
│   ├── sync_github_skills.py
│   ├── template_mcp.py
│   ├── update_all.py
│   └── web_ui.py
├── src/                                    # 【核心原始碼層】分層與依賴方向定義於 .agents/project.toml
│   └── project_template/
│       ├── adapters/
│       │   ├── storage/
│       │   │   ├── __init__.py
│       │   │   ├── fileio.py
│       │   │   └── run_status.py
│       │   ├── __init__.py
│       │   ├── github_ci.py
│       │   ├── process.py
│       │   └── project_registry.py
│       ├── config/
│       │   ├── __init__.py
│       │   ├── framework.py
│       │   ├── logging_setup.py
│       │   ├── redaction.py
│       │   ├── runtime.py
│       │   └── settings.py
│       ├── entrypoints/
│       │   ├── web/
│       │   │   ├── API.md
│       │   │   ├── app.css
│       │   │   ├── app.js
│       │   │   ├── core.js
│       │   │   ├── feedback.js
│       │   │   ├── forms.js
│       │   │   ├── index.html
│       │   │   ├── jobs.js
│       │   │   └── projects.js
│       │   ├── __init__.py
│       │   ├── feedback_cli.py
│       │   ├── hub_cli.py
│       │   ├── init_cli.py
│       │   ├── linkage_routes.py
│       │   ├── migrate_cli.py
│       │   ├── openwebui_tool.py
│       │   ├── page_routes.py
│       │   ├── skills_sync_cli.py
│       │   ├── template_mcp.py
│       │   ├── template_mcp_hub.py
│       │   ├── update_all_cli.py
│       │   ├── web_launcher_routes.py
│       │   ├── web_routes.py
│       │   └── web_ui.py
│       ├── packs/
│       │   ├── __init__.py
│       │   ├── api_extras_pack.py
│       │   ├── api_http_templates.py
│       │   ├── api_pack.py
│       │   ├── api_platform_pack.py
│       │   ├── api_platform_templates.py
│       │   ├── api_runs_templates.py
│       │   ├── api_templates.py
│       │   ├── ci_files.py
│       │   ├── common.py
│       │   ├── context_paths.py
│       │   ├── db_pack.py
│       │   ├── db_platform_pack.py
│       │   ├── db_platform_templates.py
│       │   ├── db_runtime_templates.py
│       │   ├── db_storage_templates.py
│       │   ├── docs_templates.py
│       │   ├── dx_pack.py
│       │   ├── evals_pack.py
│       │   ├── gas_pack.py
│       │   ├── go_pack.py
│       │   ├── integrations_pack.py
│       │   ├── language_packs.py
│       │   ├── migration_plan.py
│       │   ├── migration_render.py
│       │   ├── mobile_pack.py
│       │   ├── ollama_pack.py
│       │   ├── other_packs.py
│       │   ├── project_docs.py
│       │   ├── pyproject_template.py
│       │   ├── python_config_templates.py
│       │   ├── python_pack.py
│       │   ├── run_events_templates.py
│       │   ├── rust_pack.py
│       │   ├── security_pack.py
│       │   ├── settings_extras.py
│       │   ├── stack_config.py
│       │   ├── stack_files.py
│       │   ├── storage_pack.py
│       │   ├── web_api_pack.py
│       │   ├── web_pack.py
│       │   ├── web_platform_pack.py
│       │   └── web_platform_templates.py
│       ├── services/
│       │   ├── __init__.py
│       │   ├── feedback.py
│       │   ├── feedback_consolidate.py
│       │   ├── fleet_health.py
│       │   ├── fleet_log.py
│       │   ├── fleet_rollback.py
│       │   ├── fleet_select.py
│       │   ├── hub_manager.py
│       │   ├── job_events.py
│       │   ├── jobs.py
│       │   ├── migration.py
│       │   ├── policy.py
│       │   ├── project_inspector.py
│       │   ├── roadmap_refs.py
│       │   ├── scaffold.py
│       │   ├── template_service.py
│       │   ├── update_all.py
│       │   ├── web_launcher.py
│       │   └── web_process.py
│       └── __init__.py
├── tests/                                  # 【測試層】單元與整合測試
│   ├── e2e/
│   │   └── hub_csp_probe.js
│   ├── __init__.py
│   ├── framework_support.py
│   ├── mypy_framework.ini
│   ├── test_action_pins.py
│   ├── test_adr018.py
│   ├── test_adr020.py
│   ├── test_adr022.py
│   ├── test_adr023.py
│   ├── test_agent_efficiency.py
│   ├── test_experimental_packs.py
│   ├── test_feedback_junior_hub.py
│   ├── test_framework.py
│   ├── test_framework_integration.py
│   ├── test_framework_migration.py
│   ├── test_framework_services.py
│   ├── test_framework_workflow.py
│   ├── test_fw_log.py
│   ├── test_graph_staleness.py
│   ├── test_issue055.py
│   ├── test_issue058.py
│   ├── test_issue060.py
│   ├── test_issue061.py
│   ├── test_issue065.py
│   ├── test_issue066.py
│   ├── test_issue067.py
│   ├── test_issue068.py
│   ├── test_issue069.py
│   ├── test_issue070.py
│   ├── test_issue071.py
│   ├── test_issue072.py
│   ├── test_issue073.py
│   ├── test_issue075.py
│   ├── test_issue076.py
│   ├── test_issue077.py
│   ├── test_issue078.py
│   ├── test_issue079.py
│   ├── test_issue080.py
│   ├── test_issue081.py
│   ├── test_job_control.py
│   ├── test_master_linkage.py
│   ├── test_module_map.py
│   ├── test_records_audit.py
│   ├── test_release_fixes.py
│   ├── test_spec003_phase0.py
│   ├── test_spec003_phase1.py
│   ├── test_spec003_phase2.py
│   ├── test_spec003_phase3.py
│   ├── test_spec003_phase4.py
│   ├── test_spec003_phase5.py
│   ├── test_spec003_phase6.py
│   ├── test_spec004.py
│   ├── test_spec005.py
│   ├── test_spec006.py
│   ├── test_spec007.py
│   ├── test_spec008.py
│   ├── test_spec009.py
│   ├── test_spec010.py
│   ├── test_spec011.py
│   ├── test_spec012.py
│   ├── test_spec013.py
│   ├── test_spec014.py
│   ├── test_spec015.py
│   ├── test_spec016.py
│   ├── test_spec017.py
│   ├── test_spec018.py
│   ├── test_spec019.py
│   ├── test_spec020.py
│   ├── test_spec021.py
│   ├── test_spec022.py
│   ├── test_spec023.py
│   ├── test_status_words.py
│   ├── test_tier1_tier2.py
│   ├── test_update_all_sync.py
│   ├── test_update_merge.py
│   └── test_web_launcher.py
├── .editorconfig
├── .env.example                            # [設定範本] 環境變數清單與預設值說明
├── .gitignore                              # [版控排除] 排除依賴、機密 .env、憑證與執行期快取
├── .gitleaks.toml
├── .gitleaksignore
├── .graphifyignore
├── .mcp.json                               # [AI 工具] Claude Code 的專案 MCP 設定（uv run <名稱>-mcp）
├── .python-version                         # [Python 版本釘選] 供 uv / pyenv / mise 自動讀取
├── AGENTS.md                               # [AI 協作憲法・唯一規則來源] 所有 AI Agent 共用的開發原則與 Skills 路由
├── Brewfile                                # [系統工具清單] brew bundle --file Brewfile 安裝；agentctl doctor 檢查
├── CHANGELOG.md                            # [版本歷史] agentctl finish --tag 合併片段並發布版本
├── CLAUDE.md                               # [Agent 轉接檔] Claude Code 入口，匯入 AGENTS.md (自動產生)
├── GEMINI.md                               # [Agent 轉接檔] Gemini CLI 入口，指向 AGENTS.md (自動產生)
├── LICENSE
├── NOTICE
├── opencode.json                           # [AI 工具] OpenCode 的專案設定（MCP）
├── pyproject.toml                          # [PEP 621 單一真相來源] Python 中繼資料、依賴分組、pytest 與 ruff 設定
├── README.md                               # [唯一 README] 專案入口、快速開始與文件索引
├── SECURITY.md
└── update.sh
```
