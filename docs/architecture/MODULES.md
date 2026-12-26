# 模組地圖（自動產生，請勿手改）

> 由 `agentctl modules` 產生：每個 Python 模組的用途（docstring 第一行）與提到它的設計紀錄（SPEC／ADR／ISSUE），以及 import 或執行它的測試檔（測試依規格命名，用這一欄找某個模組的測試）。「⚠️ 沒有紀錄」的模組，下次有相關決策或修正時在紀錄裡寫上它的路徑。

| 模組 | 用途 | 相關紀錄 | 測試 |
|---|---|---|---|
| `.agents/bin/agent_task.py` | Task cards and the handoff board for agents that take turns on one project. | SPEC-003、ISSUE-011 | test_framework_migration、test_framework_workflow、test_spec003_phase0 |
| `.agents/bin/agentctl.py` | agentctl — the single entry point for every framework command. | SPEC-009、SPEC-018、SPEC-021、ADR-016、ISSUE-030、ISSUE-073 | test_agent_efficiency、test_framework、test_framework_integration、test_framework_migration… |
| `.agents/bin/audit_project_integrity.py` | Project integrity auditor: verify conversations, ADRs, known issues and docs before closeout. | ⚠️ 沒有紀錄 | test_spec004 |
| `.agents/bin/audit_trail.py` | Agent audit trail: who changed what, in which task, in which commit. | ⚠️ 沒有紀錄 | test_framework_workflow |
| `.agents/bin/auto_commit.py` | Local git commit tool with agent attribution, changelog entries and secret scanning. | ISSUE-011、ISSUE-023、ISSUE-027、ISSUE-042、ISSUE-047、ISSUE-052、ISSUE-057、ISSUE-073 | test_agent_efficiency、test_framework_workflow、test_issue077、test_spec007… |
| `.agents/bin/build_graph.py` | Dependency graph and layer audit for agents (build_graph.py). | ISSUE-006 | - |
| `.agents/bin/check_commit_msg.py` | commit-msg check: deleting a test file needs a reason and a reference (SPEC-003 R0.6, S23). | SPEC-021、ISSUE-021 | test_issue075 |
| `.agents/bin/check_runner.py` | Run the quality gates for `agentctl check` with compact output (SPEC-003 R8.12, R8.17, R8.18, R8.25). | ISSUE-013、ISSUE-068 | test_spec003_phase1、test_spec007、test_spec023 |
| `.agents/bin/check_staged.py` | Pre-commit data guard: keep data files and very large files out of git. | SPEC-009、SPEC-021 | test_framework、test_issue075、test_spec009 |
| `.agents/bin/ci_status.py` | `agentctl ci` — show (or wait for) the GitHub Actions result of the current commit (SPEC-003 R3.4, F3). | ISSUE-025 | test_agent_efficiency、test_spec009、test_spec010 |
| `.agents/bin/conversations.py` | Local conversation records: one transcript + one summary per conversation (never in git). | ISSUE-059 | test_framework、test_issue078、test_issue079、test_spec012 |
| `.agents/bin/coverage_gate.py` | Coverage gate: overall minimum plus per-module minimums (SPEC-003 R3.4, feedback F4). | ⚠️ 沒有紀錄 | test_spec003_phase3 |
| `.agents/bin/docs_check.py` | Document linkage check: links, back-links, orphans, numbering and status (SPEC-003 R4.4, S11, S12). | ISSUE-026、ISSUE-037 | test_records_audit、test_spec007、test_spec010 |
| `.agents/bin/docs_lint.py` | Deterministic and semantic checks of the rule documents (SPEC-003 R8.1–R8.4, R8.14, R8.16, R8.26). | ⚠️ 沒有紀錄 | test_spec003_phase4、test_spec004 |
| `.agents/bin/docs_tool.py` | Read documents by ID, count rule hits, measure what every conversation loads, map user words to commands. | ISSUE-060、ISSUE-069 | test_issue069、test_spec010、test_spec013 |
| `.agents/bin/doctor.py` | Environment doctor: verify (and repair) everything a cloned project needs on this computer. | ⚠️ 沒有紀錄 | test_framework、test_framework_integration、test_framework_services、test_framework_workflow… |
| `.agents/bin/feature_inventory.py` | Feature inventory: list what the program offers and whether a test mentions it (SPEC-003 R3.5, B11). | SPEC-003 | test_agent_efficiency、test_spec003_phase3 |
| `.agents/bin/finish.py` | Project completion check ("專案完成了"): verify the project is ready to hand over or archive. | SPEC-018、ISSUE-003、ISSUE-014 | test_framework_workflow、test_spec003_phase0、test_spec007、test_spec008… |
| `.agents/bin/framework_cmd.py` | `agentctl framework`: where the framework is, run one of its scripts, switch modes (SPEC-009, ADR-011). | ⚠️ 沒有紀錄 | test_spec009 |
| `.agents/bin/guard_bash.py` | `agentctl guard bash\|mcp\|edit` — Claude Code PreToolUse hooks that block or ask about risky tool calls (SPEC-021, ADR-016, ISSUE-066). | ⚠️ 沒有紀錄 | test_issue066 |
| `.agents/bin/handover.py` | Automatic conversation records, work-in-progress snapshots and the end-of-project handover (SPEC-011). | ISSUE-035、ISSUE-036 | test_spec011 |
| `.agents/bin/module_map.py` | Module map: every Python module, what it is for, and which design records mention it. | ⚠️ 沒有紀錄 | test_module_map |
| `.agents/bin/parallel_tests.py` | Run a unittest suite class by class in parallel and report like one run (SPEC-011 R16). | ⚠️ 沒有紀錄 | test_issue077、test_spec003_phase0、test_spec011 |
| `.agents/bin/probe_cmd.py` | Scaffold a throwaway project to see what the template generates (SPEC-007 R3.3; template only). | ISSUE-071 | test_issue071 |
| `.agents/bin/push_scan.py` | Pre-push scan of every commit about to leave this computer (SPEC-003 R2.1, R2.8). | SPEC-021、ISSUE-008、ISSUE-018、ISSUE-021 | test_issue075、test_issue079、test_spec003_phase2 |
| `.agents/bin/readme_facts.py` | README numbers that cannot drift: compare `<!-- fact:name -->value<!-- /fact -->` with reality (SPEC-003 R3.4, F8). | ISSUE-009 | test_release_fixes、test_spec003_phase3、test_spec004 |
| `.agents/bin/records_cmd.py` | `agentctl records`: find and fix duplicate record numbers after parallel work (SPEC-011 R9). | ⚠️ 沒有紀錄 | - |
| `.agents/bin/redaction_cmd.py` | `agentctl redaction` — check and turn on log masking in a project's own logging setup (ISSUE-078). | ⚠️ 沒有紀錄 | - |
| `.agents/bin/release_tag.py` | GitHub Release from the CHANGELOG section of a version (SPEC-003 R3.5, B13). | SPEC-003、SPEC-008、ISSUE-019、ISSUE-025 | test_adr023、test_issue077、test_release_fixes、test_spec003_phase3 |
| `.agents/bin/resource_new.py` | `agentctl resource new <name>` — scaffold one resource through every layer at once (SPEC-003 R8.19, S41). | ⚠️ 沒有紀錄 | - |
| `.agents/bin/roles_cmd.py` | `agentctl roles` — the review roles a plan or review looks from (SPEC-023, ADR-024). | ⚠️ 沒有紀錄 | test_issue071 |
| `.agents/bin/runs_cmd.py` | `agentctl runs`: progress and stuck jobs from `DATA_DIR/runs/runs.db` (SPEC-005 R2.2). | ⚠️ 沒有紀錄 | test_spec005 |
| `.agents/bin/scale_cmd.py` | `agentctl scale show\|set` — view and change the project scale (SPEC-003 R0.2, R0.5, R0.6; ADR-006). | ⚠️ 沒有紀錄 | - |
| `.agents/bin/scan_compliance.py` | Comprehensive project architecture & template compliance scanner. | ISSUE-065 | test_framework_workflow、test_issue065、test_spec003_phase0、test_spec003_phase6… |
| `.agents/bin/secrets_cmd.py` | `agentctl secrets` — keep API keys and tokens out of the project folder (ADR-018, RULE-CORE-005). | ⚠️ 沒有紀錄 | test_adr018 |
| `.agents/bin/security_check.py` | Repository-level security baseline checks (SPEC-003 R2.3, R2.4, R2.7, R2.8). | ⚠️ 沒有紀錄 | test_issue080、test_spec003_phase2、test_spec003_phase3 |
| `.agents/bin/setup_env.py` | One-click, isolated environment setup and dependency check. | ⚠️ 沒有紀錄 | test_framework、test_framework_integration、test_tier1_tier2 |
| `.agents/bin/skill_cmd.py` | `agentctl skill list\|promote` — turn a closeout skill draft into a real skill (SPEC-003 R4.9, S51, S52). | ⚠️ 沒有紀錄 | - |
| `.agents/bin/spec_trace.py` | Spec tracing: every acceptance scenario of a finished spec has a test (SPEC-003 R4.1, S13). | SPEC-003、SPEC-007、ISSUE-012 | test_records_audit、test_spec003_phase4 |
| `.agents/bin/state_cmd.py` | Write project state with commands instead of hand edits (SPEC-007 R2.2–R2.5). | ⚠️ 沒有紀錄 | test_issue077、test_status_words |
| `.agents/bin/state_flow.py` | Multi-step record flows behind `agentctl spec done` and `agentctl issue status … resolved` (SPEC-010 R10, R12). | ISSUE-072 | test_issue072、test_spec012 |
| `.agents/bin/sync_agent_adapters.py` | Generate every AI tool's entry file from `AGENTS.md` + `.agents/project.toml`. | SPEC-003、SPEC-019、ADR-007、ISSUE-010、ISSUE-051 | test_adr022、test_issue066、test_release_fixes、test_spec004… |
| `.agents/bin/test_cmd.py` | `agentctl test`: run the project's tests, or only those related to the current changes (SPEC-004 R3). | ISSUE-013、ISSUE-021、ISSUE-034、ISSUE-044、ISSUE-068 | test_issue077、test_spec011、test_spec012 |
| `.agents/bin/update_framework.py` | Update an existing project's framework files from the template, safely. | ADR-001、ADR-012、ADR-013、ISSUE-014、ISSUE-038、ISSUE-051、ISSUE-053 | test_spec003_phase3、test_spec005、test_spec007、test_spec009… |
| `.agents/bin/update_tree.py` | Directory tree generator for agent-readable project maps. | ISSUE-023、ISSUE-051 | test_framework、test_framework_migration、test_spec008 |
| `.agents/lib/action_pins.py` | Move the template's GitHub actions in a project's workflows to the versions the template pins (TASK-030). | ⚠️ 沒有紀錄 | test_action_pins、test_issue080 |
| `.agents/lib/adr_links.py` | Accepted ADRs related to the files being changed (SPEC-007 R1.1, RULE-CORE-003). | ⚠️ 沒有紀錄 | test_spec007 |
| `.agents/lib/agent_env.py` | What the AI agents load on this computer, for `agentctl doctor --agents` and `context report` (SPEC-004 R4.1, R4.5). | ⚠️ 沒有紀錄 | test_issue066、test_spec004、test_spec019、test_spec021 |
| `.agents/lib/agent_identity.py` | Which AI agent is running (split out of project_config.py, SPEC-022 R4). | SPEC-022 | - |
| `.agents/lib/agent_permissions.py` | The framework's deny list for Claude Code's project settings (SPEC-019 R2, R3, R11). | SPEC-019、ADR-015、ADR-016、ISSUE-050 | test_adr018、test_issue066、test_spec019、test_spec021 |
| `.agents/lib/agents_md.py` | Render a project's root `AGENTS.md` (the rules every agent reads first), shared by new projects and updates. | SPEC-013、ADR-013、ISSUE-053 | test_spec013、test_spec019、test_update_all_sync |
| `.agents/lib/bash_guard.py` | Decide whether a Bash command should be blocked before Claude Code runs it (SPEC-021, ADR-016). | ISSUE-056、ISSUE-057、ISSUE-066、ISSUE-073 | test_issue066、test_issue075、test_issue078、test_issue079… |
| `.agents/lib/changelog_fragments.py` | CHANGELOG fragments: one small file per change, merged at release (SPEC-008, ADR-010). | SPEC-008 | test_spec008 |
| `.agents/lib/collab.py` | Who owns which uncommitted file when several agents share one working tree (SPEC-011 R6). | SPEC-011 | test_framework_workflow |
| `.agents/lib/debt.py` | Technical-debt ceilings that only go down (SPEC-003 R6.3, RULE-CODE-037). | ⚠️ 沒有紀錄 | test_spec003_phase6 |
| `.agents/lib/dod.py` | Completion definition (DoD) by project scale, used by `agentctl finish` (SPEC-003 R3.2, S10, S24). | SPEC-003 | test_spec003_phase3 |
| `.agents/lib/framework_install.py` | Shared install logic for the template's `scripts/init_project.py` and `.agents/bin/update_framework.py`. | ISSUE-014、ISSUE-071 | test_issue071、test_spec004、test_spec013、test_tier1_tier2 |
| `.agents/lib/fw_log.py` | Framework logging and DATA_DIR in one place (RULE-CORE-012 for the framework itself). | ISSUE-062、ISSUE-067、ISSUE-073 | test_fw_log、test_issue067、test_issue076 |
| `.agents/lib/fw_run.py` | Run one framework script with framework logging set up first (used by `agentctl`). | ISSUE-062 | - |
| `.agents/lib/gitrun.py` | One way for framework scripts to run git and read its output (replaces seven private copies). | ⚠️ 沒有紀錄 | test_issue078 |
| `.agents/lib/guard_paths.py` | What the guard protects beyond single commands: its own files, secret files, uploads and GitHub writes. | ISSUE-066 | - |
| `.agents/lib/habits.py` | Closeout habit consolidation: file each user habit where it belongs (SPEC-003 R4.6, R4.9, S50, S51). | ⚠️ 沒有紀錄 | test_spec003_phase4 |
| `.agents/lib/injection_corpus.py` | Prompt-injection test corpus and assertions for offline tests (SPEC-020, RULE-SEC-040–045). | SPEC-020 | test_spec020 |
| `.agents/lib/log_redaction.py` | Bring log masking to projects made before it existed (ISSUE-078). | ⚠️ 沒有紀錄 | test_issue078、test_issue079 |
| `.agents/lib/messages.py` | Framework messages in one catalog, in Traditional Chinese or English (SPEC-017, ROADMAP R-10). | SPEC-017 | test_issue077、test_spec017 |
| `.agents/lib/netcheck.py` | Tell a network failure from a real result (SPEC-010 R15). | SPEC-010 | test_issue078、test_spec010 |
| `.agents/lib/optional_tests.py` | Optional, slower tests switched on in `[testing.optional]` and run by `agentctl check --extra` (SPEC-003 R6.4, S15). | ⚠️ 沒有紀錄 | test_spec003_phase6 |
| `.agents/lib/path_rules.py` | Manual rules that apply to the files being changed (SPEC-010 R5–R7). | ⚠️ 沒有紀錄 | test_spec010 |
| `.agents/lib/peers.py` | Resources this project must not share with other registered projects (SPEC-003 R3.6, RULE-COLLAB-016). | ⚠️ 沒有紀錄 | - |
| `.agents/lib/project_config.py` | Project configuration loader and shared helpers for every framework script. | SPEC-003、SPEC-004、SPEC-022、ADR-007、ISSUE-003、ISSUE-005 | test_framework、test_issue073、test_records_audit、test_release_fixes… |
| `.agents/lib/record_gate.py` | A fix needs an ISSUE and a decision needs an ADR, checked at commit and before a release (SPEC-012). | SPEC-012、ISSUE-044 | test_spec007、test_spec012 |
| `.agents/lib/records_audit.py` | Records that claim more than the repository holds (SPEC-011 follow-up, RULE-DOCS-010). | ISSUE-045、ISSUE-061 | test_issue061、test_records_audit |
| `.agents/lib/records_io.py` | Safe writes for the shared records: task cards, the handoff board, indexes (SPEC-011 R7, R8). | SPEC-011 | test_spec011 |
| `.agents/lib/redaction.py` | One way to mask secrets and personal data in text that is logged or saved (ISSUE-067, ISSUE-076). | ISSUE-067、ISSUE-079 | test_issue067、test_issue075、test_issue076、test_issue079… |
| `.agents/lib/release_tools.py` | Release safety helpers for `agentctl finish --tag` and `agentctl release push` (SPEC-004 phase 1). | ISSUE-022 | test_spec004、test_spec010 |
| `.agents/lib/review_roles.py` | Review roles: the professional angles a plan or a review looks from (SPEC-023, ADR-024). | SPEC-023、ADR-024 | test_spec023 |
| `.agents/lib/roadmap.py` | Read and append `docs/ROADMAP.md` items (`R-NN`), shared by `agentctl scale` and `finish`. | ISSUE-017 | test_release_fixes |
| `.agents/lib/rule_registry.py` | Registry of automated checks and the rule IDs they enforce (SPEC-003 R8.4, R8.17, R8.26). | ISSUE-057、ISSUE-062 | test_spec010、test_spec019 |
| `.agents/lib/scale.py` | Project scale (`[project] scale`) and its facts, files, baseline and history (SPEC-003 3.0, ADR-006). | ⚠️ 沒有紀錄 | test_spec003_phase3、test_spec003_phase6 |
| `.agents/lib/secret_env.py` | Secrets live in `~/.config/<project>/secrets.env`, not in the project's `.env` (ADR-018, RULE-CORE-005). | ISSUE-064 | test_adr018 |
| `.agents/lib/secret_rules.py` | Shared detection rules for secrets, personal data and hard-coded credentials (SPEC-003 phase 2). | ISSUE-007、ISSUE-018、ISSUE-029 | test_feedback_junior_hub、test_records_audit、test_spec003_phase2、test_spec011 |
| `.agents/lib/skill_support.py` | Helpers every skill script needs: find the framework library and print a framework message. | ⚠️ 沒有紀錄 | - |
| `.agents/lib/test_select.py` | Pick the tests related to the changed files, for `agentctl test --changed` (SPEC-004 R3.1). | ISSUE-013、ISSUE-021 | test_spec004 |
| `.agents/lib/toml_mini.py` | A small TOML reader for framework scripts (split out of project_config.py, SPEC-022 R4). | SPEC-022 | - |
| `.agents/lib/transcripts.py` | Read agent transcripts and mask secrets in them (shared by `conversations.py` and `handover.py`). | ISSUE-067 | test_issue067、test_issue076 |
| `.agents/lib/tree_annotations.py` | Default directory-tree annotations used by `.agents/bin/update_tree.py`. | SPEC-003、ADR-007 | test_spec011 |
| `.agents/lib/versioning.py` | Project version files and the CHANGELOG (split out of project_config.py, SPEC-022 R4). | SPEC-022 | - |
| `.agents/lib/work_scope.py` | Work scope (`scope` on task cards and specs): judge what a change really touches (SPEC-003 R0.7). | ⚠️ 沒有紀錄 | test_spec003_phase3 |
| `.agents/skills/adr-issue-tracker/scripts/tracker_cli.py` | ADR and known-issue tracker: numbered decision and bug records with index tables. | SPEC-007、ADR-004、ISSUE-043 | test_framework、test_spec003_phase3、test_spec003_phase4 |
| `.agents/skills/api-adapter-scaffold/scripts/browser_templates.py` | Templates of the browser login adapter made by `scaffold_adapter.py --with browser` (SPEC-015). | ⚠️ 沒有紀錄 | - |
| `.agents/skills/api-adapter-scaffold/scripts/scaffold_adapter.py` | API adapter scaffold: create an anti-corruption-layer adapter plus an offline test. | SPEC-015 | test_framework_workflow、test_spec015 |
| `.agents/skills/code-review-guard/scripts/guard_design.py` | Design rules for code-review-guard that used to be checked by hand (ROADMAP R-24). | ⚠️ 沒有紀錄 | test_spec011 |
| `.agents/skills/code-review-guard/scripts/guard_injection.py` | Prompt injection checks for code-review-guard (SPEC-019 R6–R9). | ⚠️ 沒有紀錄 | test_spec019、test_spec020、test_spec022 |
| `.agents/skills/code-review-guard/scripts/guard_project.py` | Project-wide rules for code-review-guard that used to be checked by hand (ROADMAP R-26). | ⚠️ 沒有紀錄 | test_spec011 |
| `.agents/skills/code-review-guard/scripts/guard_rules.py` | Code rules for code-review-guard that used to be checked by hand (ROADMAP R-22). | ⚠️ 沒有紀錄 | test_spec011 |
| `.agents/skills/code-review-guard/scripts/guard_security.py` | Security checks for code-review-guard (SPEC-003 R2.2, R2.5, R2.6). | ⚠️ 沒有紀錄 | test_spec003_phase2、test_spec011 |
| `.agents/skills/code-review-guard/scripts/guard_structure.py` | Structure rules for code-review-guard that used to be checked by hand (ROADMAP R-25). | ⚠️ 沒有紀錄 | test_spec011 |
| `.agents/skills/code-review-guard/scripts/guard_web.py` | Web / MCP / migration checks for code-review-guard (SPEC-011 R17). | ⚠️ 沒有紀錄 | test_spec011 |
| `.agents/skills/code-review-guard/scripts/review_guard.py` | Code Review Guard: static checks for comments, layering, secrets and function size. | SPEC-002、SPEC-009、SPEC-021、ISSUE-005、ISSUE-020、ISSUE-032 | test_feedback_junior_hub、test_framework、test_framework_migration、test_framework_workflow… |
| `.agents/skills/frontend-design/scripts/frontend_tool.py` | Frontend design tool: generate a web app skeleton and check HTML against web guidelines. | ⚠️ 沒有紀錄 | test_spec003_phase5 |
| `.agents/skills/frontend-design/scripts/taste_auditor.py` | Taste Skill — Anti-Slop 前端設計基因產生器與 UI 品味審查工具 (taste_auditor.py) | SPEC-003 | test_spec003_phase5 |
| `.agents/skills/legacy-migration/scripts/migration_status.py` | Migration progress and final acceptance check for projects moved in with the template's `scripts/migrate_project.py`. | ISSUE-002 | - |
| `.agents/skills/multi-role-plan/scripts/new_plan.py` | Create a multi-role plan `docs/plans/NNN-<slug>.md` for a module- or system-scope task (SPEC-003 R4.7). | ⚠️ 沒有紀錄 | - |
| `.agents/skills/session-closeout/scripts/closeout_runner.py` | End-of-session closeout: verify, check the docs, record what happened, commit and push. | ADR-004、ISSUE-004、ISSUE-006、ISSUE-033、ISSUE-043 | test_spec011、test_spec012 |
| `.agents/skills/tdd-bugfix/scripts/tdd_runner.py` | TDD helper: create a failing test (RED) with a fixture, then run the project's tests. | ADR-008 | test_framework_workflow、test_spec003_phase0 |
| `src/project_template/adapters/github_ci.py` | The latest GitHub Actions result of a project, read with the `gh` CLI (SPEC-022 R5). | ⚠️ 沒有紀錄 | test_spec022 |
| `src/project_template/adapters/process.py` | Running external commands (git, uv, agentctl, project servers) for the services layer (SPEC-022 R3). | ⚠️ 沒有紀錄 | - |
| `src/project_template/adapters/project_registry.py` | Registry of the projects created or migrated with this template (template-only, standard library). | ISSUE-070 | test_framework_services、test_issue070 |
| `src/project_template/adapters/storage/fileio.py` | Safe file writes shared by every layer that writes files (SPEC-005 R1, RULE-CODE-035, RULE-SEC-027). | SPEC-005、ISSUE-016 | test_spec005 |
| `src/project_template/adapters/storage/run_status.py` | Progress, heartbeat and stuck detection for long jobs (SPEC-005 R2, RULE-CODE-070, RULE-CODE-072). | SPEC-005、ISSUE-067 | test_issue067、test_issue076、test_spec005、test_spec007 |
| `src/project_template/config/framework.py` | The framework library (`.agents/lib`) as seen by the template's own code. | ⚠️ 沒有紀錄 | test_spec005、test_spec013 |
| `src/project_template/config/logging_setup.py` | Logging for the template's own commands (CLIs, web page, MCP server), traced by run id. | ISSUE-067、ISSUE-078 | test_framework、test_issue067、test_issue076、test_issue078… |
| `src/project_template/config/redaction.py` | Mask secrets and personal data in text before it is logged or stored (ISSUE-067, ISSUE-076). | ISSUE-079 | test_issue067、test_issue075、test_issue076、test_issue079… |
| `src/project_template/config/runtime.py` | Run the web page and the MCP server inside a uv-managed environment when their packages are missing. | ⚠️ 沒有紀錄 | - |
| `src/project_template/config/settings.py` | Template paths and environment settings (the only module that reads environment variables). | ⚠️ 沒有紀錄 | test_adr018、test_framework、test_framework_services、test_framework_workflow… |
| `src/project_template/entrypoints/feedback_cli.py` | Command line for collecting template-improvement suggestions (`python3 scripts/collect_feedback.py`). | ⚠️ 沒有紀錄 | - |
| `src/project_template/entrypoints/hub_cli.py` | Zero-lookup single CLI for managing the Hub server and Master-Child linkage actions. | ⚠️ 沒有紀錄 | test_master_linkage |
| `src/project_template/entrypoints/init_cli.py` | Command line for creating a new project (`python3 scripts/init_project.py`). | ⚠️ 沒有紀錄 | test_spec018 |
| `src/project_template/entrypoints/linkage_routes.py` | HTTP routes for Master-Child live linkage (`/api/projects/graphify`, `/api/feedback/*`). | ⚠️ 沒有紀錄 | - |
| `src/project_template/entrypoints/migrate_cli.py` | Command line for moving an old project into the template structure (`python3 scripts/migrate_project.py`). | ⚠️ 沒有紀錄 | - |
| `src/project_template/entrypoints/openwebui_tool.py` | title: 專案母版（Project template） | ADR-002 | test_spec022 |
| `src/project_template/entrypoints/page_routes.py` | Routes that serve the hub page itself: index.html, its ES modules and stylesheets (SPEC-006 R2). | ⚠️ 沒有紀錄 | test_spec006 |
| `src/project_template/entrypoints/skills_sync_cli.py` | Fetch pinned upstream skill sources into a local, git-ignored cache (optional). | ⚠️ 沒有紀錄 | - |
| `src/project_template/entrypoints/template_mcp.py` | MCP server for the project template, so AI agents can create, migrate and maintain projects. | ADR-001、ADR-002、ISSUE-055 | test_framework_integration、test_issue055、test_master_linkage、test_spec020… |
| `src/project_template/entrypoints/template_mcp_hub.py` | MCP tools for Master Hub web launcher, project Graphify refresh, and feedback editing. | ⚠️ 沒有紀錄 | - |
| `src/project_template/entrypoints/update_all_cli.py` | Command line for updating every project's framework at once (`python3 scripts/update_all.py`). | ⚠️ 沒有紀錄 | - |
| `src/project_template/entrypoints/web_launcher_routes.py` | HTTP routes for the integrated project Web Launcher Hub (`/api/web/*`). | ⚠️ 沒有紀錄 | - |
| `src/project_template/entrypoints/web_routes.py` | Routes of the template's local web page and JSON API (registered by `web_ui.create_app()`). | SPEC-002、ADR-002 | - |
| `src/project_template/entrypoints/web_ui.py` | Local web page, JSON API and MCP server for the template (FastAPI; template-only tool). | ADR-001、ADR-009、ADR-020 | test_adr020、test_framework_integration、test_master_linkage、test_spec006… |
| `src/project_template/packs/api_extras_pack.py` | Tier 1 & Tier 2 starter templates for HTTP safety, port preflight, DB protocols and web contracts. | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/api_http_templates.py` | Templates for the HTTP error format and security middleware of `--with api` projects (SPEC-003 R5.1, R5.4, R5.6). | ⚠️ 沒有紀錄 | test_spec006 |
| `src/project_template/packs/api_pack.py` | HTTP API add-on (`--with api`): FastAPI app factory, schemas, server entrypoint and tests. | ⚠️ 沒有紀錄 | test_spec007 |
| `src/project_template/packs/api_platform_pack.py` | API platform for `--with api` projects: errors, security, composition, resources (SPEC-003 R5.1, R5.6, R5.8). | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/api_platform_templates.py` | Templates for the API platform modules of `--with api` projects (SPEC-003 R5.1). | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/api_runs_templates.py` | Template text of the read-only run-status MCP tools for new projects (SPEC-007 R3.4). | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/api_templates.py` | Text templates used by `packs/api_pack.py` when scaffolding `--with api`. | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/ci_files.py` | CI files of a new project: `.github/workflows/ci.yml` and `.github/dependabot.yml` (SPEC-003 R2.7, R3.4). | ⚠️ 沒有紀錄 | test_issue080、test_spec003_phase2、test_spec003_phase3 |
| `src/project_template/packs/common.py` | Helpers shared by every starter pack: file writing, names, and `package.json`. | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/context_paths.py` | Default `[context.paths]` of a new project: the manual rules shown per folder (SPEC-010 R5). | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/db_pack.py` | Database add-on (`--with db`): SQLAlchemy 2.0 + Alembic + SQLite. | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/db_platform_pack.py` | Data platform for `--with db` projects: platform tables, backups, export, jobs, scheduler (SPEC-003 R5.2, R5.3). | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/db_platform_templates.py` | Templates for the data platform tables and job queue of `--with db` projects (SPEC-003 R5.2, R5.3). | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/db_runtime_templates.py` | Templates for the HTTP data pieces, the scheduler and the data CLI of `--with db` projects (SPEC-003 R5.2, R5.3). | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/db_storage_templates.py` | Templates for backups, export/import and preferences of `--with db` projects (SPEC-003 R5.2). | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/docs_templates.py` | Standard `docs/` skeleton: one index file and one template per folder. | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/dx_pack.py` | Developer-experience files: `.editorconfig`, VS Code workspace settings, optional LICENSE. | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/evals_pack.py` | Output-quality evaluation add-on (`--with evals`): rule-based checks with a score threshold. | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/gas_pack.py` | Google Apps Script (GAS) starter: source, Node test harness, bundler and clasp deployment. | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/go_pack.py` | Go starter pack: layered `internal/` packages, `cmd/app` and `log/slog` logging. | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/integrations_pack.py` | AI-tool integrations for web projects (written together with `--with api`). | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/language_packs.py` | Starter-file generation entry point used by `services/scaffold.py`. | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/migration_plan.py` | Migration planner: inventory an old project in `legacy/` and write `docs/migration/MIGRATION.md`. | ⚠️ 沒有紀錄 | test_framework_migration |
| `src/project_template/packs/migration_render.py` | Render `docs/migration/MIGRATION.md` from planned legacy-project entries. | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/mobile_pack.py` | Mobile app add-on (`--with mobile`): Expo (React Native + TypeScript) for Android and iOS. | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/ollama_pack.py` | Local LLM add-on (`--with ollama`): Ollama client, hardware guard, prompt registry, quarantine. | ISSUE-054 | test_spec020 |
| `src/project_template/packs/other_packs.py` | Starter packs for Node.js and language-agnostic (generic) projects (Go: `go_pack.py`, Rust: `rust_pack.py`). | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/project_docs.py` | Project documents every new project starts with: README.md, CHANGELOG.md, the handoff board. | ADR-013 | test_spec008、test_spec013 |
| `src/project_template/packs/pyproject_template.py` | `pyproject.toml` of a new Python project, with the tool-checked ruff rules (SPEC-010 R1). | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/python_config_templates.py` | Starter Python configuration and logging text templates. | ISSUE-067 | test_spec003_phase2 |
| `src/project_template/packs/python_pack.py` | Python starter: uv-managed Python 3.11, project-local `.venv`, ruff, layered package. | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/run_events_templates.py` | Template text of the run-progress stream for projects with both `api` and `web` (SPEC-014, ROADMAP R-07). | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/rust_pack.py` | Rust starter pack: layered crate modules, a CLI and `log` crate logging. | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/security_pack.py` | Security baseline files every new project starts with (SPEC-003 phase 2). | ISSUE-018 | - |
| `src/project_template/packs/settings_extras.py` | Extra `AppConfig` fields that add-ons put into the generated `config/settings.py`. | SPEC-003 | - |
| `src/project_template/packs/stack_config.py` | Stack and add-on resolution plus re-exported per-project file builders. | ADR-005 | test_experimental_packs、test_framework_services、test_spec003_phase0、test_spec003_phase3 |
| `src/project_template/packs/stack_files.py` | Render per-project configuration files derived from `packs/stack_config.py`. | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/storage_pack.py` | Storage starter for Python projects: safe file writes and run status (SPEC-005 R1.3). | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/web_api_pack.py` | Tools for projects with both `api` and `web`: acceptance server, browser E2E, snapshots, API types (SPEC-003 R5.5, R5.7). | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/web_pack.py` | Plain web add-on (`--with web`): HTML + CSS + JavaScript without a build step. | ⚠️ 沒有紀錄 | test_spec007 |
| `src/project_template/packs/web_platform_pack.py` | Strict-CSP front end for `--with web` projects, and the static tests that keep it that way (SPEC-003 R5.4–R5.7). | ⚠️ 沒有紀錄 | - |
| `src/project_template/packs/web_platform_templates.py` | Front-end templates that work under a strict Content-Security-Policy (SPEC-003 R5.4, R5.5, R5.7). | ⚠️ 沒有紀錄 | - |
| `src/project_template/services/feedback.py` | Collect and maintain template-improvement suggestions across every project (template-only tool). | ISSUE-016 | test_master_linkage、test_spec003_phase0 |
| `src/project_template/services/feedback_consolidate.py` | Merge duplicate open feedback from every tracked project into one list (SPEC-003 R4.9 step 5, S53). | ⚠️ 沒有紀錄 | test_spec003_phase4 |
| `src/project_template/services/fleet_health.py` | Fleet health for the hub: how far behind, CI colour, stuck, lifecycle (SPEC-022 R5). | ⚠️ 沒有紀錄 | test_spec022 |
| `src/project_template/services/fleet_log.py` | Write one row per release into the template's fleet update log (ISSUE-079). | ⚠️ 沒有紀錄 | test_issue079、test_issue080 |
| `src/project_template/services/fleet_rollback.py` | Undo the last framework update of a project (`update_all --revert`; third review, operations). | ⚠️ 沒有紀錄 | - |
| `src/project_template/services/fleet_select.py` | Which projects update_all touches: autosave-only changes, project lifecycle, --only / --exclude. | ISSUE-063 | - |
| `src/project_template/services/hub_manager.py` | Manage the template Hub background daemon and macOS LaunchAgent autostart. | ⚠️ 沒有紀錄 | test_web_launcher |
| `src/project_template/services/job_events.py` | Server-sent events for the hub's background job (SPEC-016, ROADMAP R-23). | ⚠️ 沒有紀錄 | test_spec016 |
| `src/project_template/services/jobs.py` | Background jobs for the hub, HTTP API and MCP: one at a time, each step time-limited, cancellable. | ⚠️ 沒有紀錄 | test_spec003_phase5 |
| `src/project_template/services/migration.py` | Move an existing project into a new folder built from this template, keeping git history. | ⚠️ 沒有紀錄 | - |
| `src/project_template/services/policy.py` | The one place that decides whether an action may run: confirmation and trusted folders (SPEC-022 R2). | ⚠️ 沒有紀錄 | test_issue055、test_spec022 |
| `src/project_template/services/project_inspector.py` | Inspection, overview, git remote sync, and Graphify actions across tracked projects. | ⚠️ 沒有紀錄 | - |
| `src/project_template/services/roadmap_refs.py` | Keep ROADMAP rows written by update_all free of record ids the project does not have (ISSUE-078). | ⚠️ 沒有紀錄 | - |
| `src/project_template/services/scaffold.py` | New-project bootstrapper: one command creates the standard structure for any project. | ADR-012 | test_adr018、test_adr020、test_agent_efficiency、test_experimental_packs… |
| `src/project_template/services/template_service.py` | Template actions shared by the web page, the JSON API and the MCP server (standard library only). | ⚠️ 沒有紀錄 | test_experimental_packs、test_framework_services、test_job_control、test_master_linkage… |
| `src/project_template/services/update_all.py` | Update the framework of every project from this template in one go (template-only tool). | SPEC-007、ADR-001、ADR-002、ADR-013、ISSUE-002、ISSUE-003、ISSUE-039、ISSUE-041… | test_framework_services、test_issue060、test_issue078、test_issue079… |
| `src/project_template/services/web_launcher.py` | Discover, start, stop, and monitor FastAPI web servers of tracked projects. | ⚠️ 沒有紀錄 | test_master_linkage、test_web_launcher |
| `src/project_template/services/web_process.py` | Shared OS process, TCP port, PID, and log-tail helpers for Hub and child web servers. | ⚠️ 沒有紀錄 | - |

共 189 個模組，108 個還沒有任何紀錄提到。
