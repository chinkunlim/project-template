# Changelog

All notable changes to **project_template** are documented here
(format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions: [SemVer](https://semver.org/)).
The template's version is the framework version that projects record in `.agents/framework.lock`.

## [Unreleased]

## [3.26.4] - 2026-12-29

### Fixed
- fix(privacy): mask tracebacks and stack text in log records; bound masking regexes so long lines take linear time; the push scan blocks when git cannot list outgoing commits and scans unpushed work when the remote commit is unknown; guard blocks yarn, bun and corepack and asks before xargs rm, find -delete, dd, truncate and shred; update_all writes the fleet log row; prune needs a positive age; agentctl update replaces unchanged earlier masking copies and redaction adopt --from replaces edited ones after the user confirms (ISSUE-079) (by `@claude-code`)
- fix(security): guard asks before printing or reading login tokens, changing git remotes and rsync --delete, and blocks pnpm -g; key names with long prefixes are masked again; a later update_all batch joins the version's fleet row and update_all commits it locally; CI checkout sets persist-credentials: false in the template, generated projects and project workflows on update, and the hardening check asks for it (ISSUE-080) (by `@claude-code`)
- fix(security): guard asks when git config writes a remote URL with the git 2.46 set/unset form, --file or --edit, blocks git config unset core.hooksPath, and asks before shell commands or edits write .git/config or ~/.gitconfig (ISSUE-081) (by `@claude-code`)

## [3.26.3] - 2026-12-26

### Fixed
- fix(privacy): update places log masking rules in older projects and redaction adopt hooks them up after the user confirms; conversations redact re-masks saved records and prune keeps 90 days with a preview; git and gh calls give up after a time limit; ROADMAP rows from update_all drop record ids the project lacks; RULE-CORE-017 names the Edit guard (ISSUE-078) (by `@claude-code`)

## [3.26.2] - 2026-12-26

### Fixed
- fix(security): guard blocks hooksPath set through git's environment and asks before attached gh api writes, public GitHub posts, wget uploads, Keychain reads, deleting variable folders, editing what hooks run, CI and MCP settings, and throwing away local work (ISSUE-075); one product-side redaction rule file also masks JWT, Stripe, private key bodies, JSON and flag secrets, cookies and Taiwanese phone and ID numbers (ISSUE-076); CI measures coverage once, test --coverage matches CI, releases wait 30 minutes and include unpublished versions in the notes, issue new takes --code, commit takes a plain message (ISSUE-077) (by `@claude-code`)

## [3.26.1] - 2026-12-25

### Fixed
- fix(ci): keep coverage data files from child processes outside the checkout so the clean-tree tests pass under coverage (ISSUE-074) (by `@claude-code`)

### Documentation
- docs(issues): index ISSUE-074 in KNOWN_ISSUES (ISSUE-074) (by `@claude-code`)
- docs(issues): drop the duplicate ISSUE-074 index row left by issue new (ISSUE-074) (by `@claude-code`)

## [3.26.0] - 2026-12-25

### Added
- feat(api): new API projects allow no other web page by default; Open WebUI is added to HTTP_ALLOWED_ORIGINS on purpose (ADR-020) (by `@claude-code`)
- feat(roles): every project starts with a kickoff plan from all 25 review roles; later work gets suggested roles on top of the scope baseline (SPEC-023, ADR-024); bot commits are no longer reported as unattributed (ISSUE-065) (by `@claude-code`)

### Fixed
- fix(secrets): do not count paths to credential files or public front-end variables (VITE_, NEXT_PUBLIC_…) as secrets (ISSUE-064) (by `@claude-code`)
- fix(security): guard blocks turning hooks off for good and asks before changing guard files, reading secrets, uploading files or writing to GitHub; one redaction rule set everywhere; skipped tests and checks are no longer reported as passed (ISSUE-066, ISSUE-067, ISSUE-068); help covers every command (ISSUE-069); registry writes are locked (ISSUE-070); template-only commands stay home (ISSUE-071); spec done ignores plans that only mention the spec (ISSUE-072); CI measures the framework and runs on macOS (ISSUE-073); MIT license (by `@claude-code`)

## [3.25.0] - 2026-12-24

### Security
- Pushes, `ALLOW_PUSH`, `release push|ship --yes`, `commit --push`, `closeout` and MCP calls with `confirm=true` now open a Claude Code confirmation dialog instead of trusting the agent's own flag (ADR-017)
- API keys and tokens move to `~/.config/<project>/secrets.env`; `doctor` warns about secrets in `.env` and `agentctl secrets move` moves them (ADR-018)
- External mode checks the release tag's full commit and refuses a moved tag (ADR-019)
- The hub refuses writes from other web pages by default (ADR-020)
- Framework and product logs mask credentials; conversation records are private to this account (folder 700, files 600); CI scans pushed commits for secrets

### Added
- feat(framework): log framework events to DATA_DIR/logs/agentctl.log with redaction, read DATA_DIR in one place ignoring the inherited variable (ISSUE-062); include the framework in the graphify graph (by `@claude-code`)
- feat(jobs): stop a job step that runs past its time limit and let the hub, HTTP API and MCP cancel the running job; move the job runner into services/jobs.py (by `@claude-code`)
- feat(guard): ask the user in Claude Code's dialog before any push, ALLOW_PUSH or pushing agentctl command, and before MCP calls with confirm=true (ADR-017) (by `@claude-code`)
- feat(secrets): keep API keys and tokens in ~/.config/<project>/secrets.env, read it in the generated config layer, warn in doctor and add agentctl secrets check/move (ADR-018) (by `@claude-code`)
- feat(framework): record the release tag's full commit in framework.lock and refuse an external fetch whose tag was moved (ADR-019) (by `@claude-code`)
- feat(hub): refuse writes from other web pages by default and limit /mcp to the hub's own origin; open Open WebUI with --allow-origin or TEMPLATE_UI_ALLOW_ORIGINS (ADR-020) (by `@claude-code`)
- feat(packs): mark go, rust, gas and mobile as experimental on creation, on the hub page and in describe_options, with one creation test each (ADR-021) (by `@claude-code`)
- feat(records): keep conversation summaries on this computer: ignore docs/history and have sync drop already committed ones from git (ADR-022) (by `@claude-code`)
- feat(records): accept status words in any case and give new ADRs and ISSUEs a real title and code references instead of placeholders (by `@claude-code`)
- feat(update-all): add --revert to undo each project's newest framework update with a new local commit (by `@claude-code`)
- feat(rules): check RULE-CODE-005 with ruff G004 in the template and new projects, and tag RULE-CODE-031 and RULE-SEC-041 with the checks that now enforce them (by `@claude-code`)
- feat(hub): show each project's releases behind, CI result, stuck state and lifecycle in the overview, attention first; list untracked files one by one so autosave-only projects are recognised (SPEC-022 S6, ISSUE-063) (TASK-034) (`TASK-034`, by `@claude-code`)

### Changed
- build(deps): update fastapi, uvicorn, mcp and pydantic, pin ruff, mypy and the CI audit tools, scan pushed commits for secrets in CI and add Dependabot for actions and packages (by `@claude-code`)
- ci: test Python 3.11, 3.12 and 3.13; move fleet update records to FLEET_UPDATE_LOG.md, document platform support, route framework git calls through gitrun, and clear the recorded framework commit on every switch to external mode (by `@claude-code`)
- refactor(update-all): split the revert commit step out to keep revert() shallow (by `@claude-code`)
- refactor(policy): decide confirmation and trusted folders in services/policy.py for every MCP tool and HTTP route (SPEC-022 S2, S3) (TASK-034) (`TASK-034`, by `@claude-code`)
- refactor(adapters): run every external command from services through adapters/process.py (SPEC-022 S4) (TASK-034) (`TASK-034`, by `@claude-code`)
- refactor(framework): split project_config.py into toml_mini, versioning and agent_identity, re-exporting every name (SPEC-022 S5) (TASK-034) (`TASK-034`, by `@claude-code`)

### Fixed
- fix(hub): bring the hub page to its own design and accessibility bar (labels, 8pt spacing, visible focus, reduced motion); read DATA_DIR in doctor's order and never create it for logging (ISSUE-062) (by `@claude-code`)

### Documentation
- docs(architecture): generate MODULES.md, a module map with each module's purpose and the records that name it, refreshed on every commit (by `@claude-code`)

### Testing
- test: split test_framework.py (1,772 lines) into scaffold, workflow, migration, services and integration modules with shared setup in tests/framework_support.py (by `@claude-code`)
- test(packs): check the generated code of every stack and add-on combination with ruff and the injection checks, and fix the two findings in the evals and ollama templates (SPEC-022 S1) (TASK-034) (`TASK-034`, by `@claude-code`)

## [3.24.0] - 2026-12-24

### Changed
- ci: test a release commit once instead of once per branch and tag; require 72% coverage in the template's own CI (by `@claude-code`)

### Fixed
- fix(update-all): commit autosave records before updating instead of skipping the project (ISSUE-059); add --only/--exclude and skip projects whose lifecycle is paused or archived (by `@claude-code`)
- fix(docs): match help phrases one by one and say when nothing matches (ISSUE-060); report untitled index rows and code cells without paths (ISSUE-061) (by `@claude-code`)

## [3.23.0] - 2026-12-24

### Fixed
- fix(mcp): refuse to run a folder's own code from MCP and HTTP tools unless it is a tracked project or the user confirmed (ISSUE-055) (by `@claude-code`)
- fix(guard): block skipped git hooks, remote ref deletes, shells behind find -exec, download-then-run and other installers; ask before wide rm -r (ISSUE-056) (by `@claude-code`)
- fix(commit): list changed files a --task or --paths commit leaves out (ISSUE-057); keep ALLOW_PUSH out of the test environment (ISSUE-058) (by `@claude-code`)

### Testing
- test(security): run the injection checks on code generated by every Python add-on; say that check does not run tests; mark feedback text as data for the MCP agent (by `@claude-code`)

## [3.22.0] - 2026-12-24

### Added
- feat(guard): add a Bash guard PreToolUse hook that blocks shell, install and force-push commands the deny list misses (SPEC-021, ADR-016) (TASK-032) (`TASK-032`, by `@claude-code`)
- feat(security): add a prompt-injection test corpus with four offline assertions, and fence outside text in the ollama pack's prompts (SPEC-020, ISSUE-054) (by `@claude-code`)

## [3.21.3] - 2026-12-24

### Fixed
- fix(update): add core rules the template gained to a project's new-format AGENTS.md during an update, keeping the project's own wording (ISSUE-053) (by `@claude-code`)

## [3.21.2] - 2026-12-23

### Fixed
- fix(update-all): commit the update even when an open task card covers framework files, since only clean projects are updated (ISSUE-052) (by `@claude-code`)
- fix(update): run the project's own agentctl sync after an update so update_all regenerates the project's entry files and deny list, not the template's (ISSUE-051) (by `@claude-code`)

## [3.21.1] - 2026-12-23

### Fixed
- fix(security): replace deny patterns containing pipes, which Claude Code never matches, with Bash(sh)/Bash(bash) and match .env at any depth (ISSUE-050) (by `@claude-code`)

## [3.21.0] - 2026-12-23

### Added
- feat(security): add prompt injection defenses: RULE-CORE-017, a framework deny list in .claude/settings.json, and UntrustedHtml/UnsafeExec/PromptMix review checks (SPEC-019) (TASK-031) (`TASK-031`, by `@claude-code`)
- feat(security): add the deny list module, doctor report, messages, rule lock and the escaping fixes the new checks found (SPEC-019) (by `@claude-code`)

### Documentation
- docs(docs): update docs documentation (ADR-011, ADR-013, ADR-014, ISSUE-048, ISSUE-049, TASK-029, TASK-030) (by `@claude-code`)

## [3.20.1] - 2026-12-23

### Fixed
- fix(status): compare the graphify graph with the latest commit that changed code, so docs-only commits no longer report it stale (ISSUE-049) (by `@claude-code`)

## [3.20.0] - 2026-12-23

### Added
- feat(messages): every framework message now comes from the zh-TW/en catalog; no hard-coded Chinese print is left (R-10 done) (by `@claude-code`)
- feat(review): check localhost URLs, web pages loading assets from a CDN and third-party folders missing from .graphifyignore (R-26) (by `@claude-code`)

## [3.19.0] - 2026-12-23

### Added
- feat(messages): move the docs, finish, doctor, skill and update messages into the zh-TW/en catalog (R-10 batch 5) (by `@claude-code`)
- feat(messages): move the spec trace, setup, resource, conversation and adapter sync messages into the zh-TW/en catalog (R-10 batch 6) (by `@claude-code`)
- feat(review): check web framework imports in services, plain StaticFiles, mutable domain dataclasses and long if/elif dispatch chains (R-25) (by `@claude-code`)

### Fixed
- fix(update): count only conflicts still left as *.template, so an update whose conflicts merged by themselves is committed (ISSUE-048) (by `@claude-code`)

## [3.18.0] - 2026-12-23

### Added
- feat(init): new projects use the external framework mode by default and fall back to vendored when the framework cannot be fetched (SPEC-018) (TASK-029) (`TASK-029`, by `@claude-code`)
- feat(messages): move the framework, release and task card messages into the zh-TW/en catalog (R-10 batch 4) (by `@claude-code`)
- feat(review): check inheritance depth, MCP tools writing stdout, network calls under a lock and ORM imports outside adapters/db (R-24) (by `@claude-code`)

### Changed
- ci: pin GitHub actions to their Node 24 releases (checkout v7, setup-uv v10, pnpm v6, setup-node v7, setup-go v7) (by `@claude-code`)

### Documentation
- docs(roadmap): record the R-14 external mode trial on gemini-notebook-study-studio (by `@claude-code`)
- docs(standards): adopt staging and promote for final outputs, prompt files with output contracts, and browser adapter maintenance notes (FEEDBACK_BACKLOG C2, C4, C5); record why C3 and C6 are not adopted (by `@claude-code`)

## [3.17.4] - 2026-12-23

### Fixed
- fix(commit): leave git-ignored files such as an ignored handoff board out of the staged set (ISSUE-047) (by `@claude-code`)

## [3.17.3] - 2026-12-23

### Fixed
- fix(review): do not flag a unit of work's own commit()/rollback() methods as commits outside session_scope (ISSUE-046) (by `@claude-code`)

## [3.17.2] - 2026-12-23

### Fixed
- fix(records): accept an existing JS/TS test file as an ISSUE's regression test (ISSUE-045) (by `@claude-code`)

## [3.17.1] - 2026-12-23

### Fixed
- fix(records): do not count framework scripts such as .agents/bin/test_cmd.py as project tests (ISSUE-044) (by `@claude-code`)

### Documentation
- docs(roadmap): record the R-13 decisions, open R-24 for the next manual rules and note R-18's verification limit (by `@claude-code`)

## [3.17.0] - 2026-12-23

### Added
- feat(messages): move closeout, commit and scale messages to the zh-TW/en catalog and lower the hard-coded Chinese ceiling to 188 (R-10) (by `@claude-code`)

## [3.16.0] - 2026-12-23

### Added
- feat(review): check HTTP timeouts, network calls in unit tests and missing Raises sections, and register type hints under mypy (R-22) (by `@claude-code`)
- feat(hub): stream the hub's background job over SSE instead of polling /api/job every 0.7s (SPEC-016, R-23) (by `@claude-code`)
- feat(messages): add a zh-TW/en message catalog with [project] language and move the check, commit and dispatch messages to it (SPEC-017, R-10 phase 1) (by `@claude-code`)
- feat(messages): move agentctl's status and pause messages to the zh-TW/en catalog and lower the hard-coded Chinese ceiling to 264 (R-10) (by `@claude-code`)

## [3.15.0] - 2026-12-23

### Added
- feat(task): add agentctl quick, the short flow for small changes without a spec or plan (R-11) (by `@claude-code`)
- feat(tests): default parallel test processes to CPU count minus two with [testing] parallel_jobs, and lock records with msvcrt on Windows (R-19, R-18) (by `@claude-code`)
- feat(records): list fixes without an ISSUE at spec done and closeout, and suggest splitting a fix that names several ISSUEs (R-15) (by `@claude-code`)
- feat(handover): give the autosave summary a goal, today's commits and a next step from task cards and the ROADMAP (R-20) (by `@claude-code`)
- feat(review): check transactions, file routes and logged secrets in code-review-guard instead of by hand (R-16) (by `@claude-code`)
- feat(web): stream run progress over SSE in projects with api and web, and stop treating StreamingResponse as a file route (SPEC-014, R-07) (by `@claude-code`)
- feat(adapter): scaffold a browser login adapter for sites that need a login, and keep generated SSE lines within ruff's limit (SPEC-015, R-06) (by `@claude-code`)

### Fixed
- fix(closeout): count records committed and pushed earlier in the session, and hint agentctl issue/adr new (ISSUE-043, R-21) (by `@claude-code`)

### Testing
- test(types): type check the framework library with mypy in the test suite, starting non-strict (R-17) (by `@claude-code`)

## [3.14.5] - 2026-12-23

### Fixed
- fix(commit): refresh the tree again when the commit creates changelog.d, so the committed tree lists it (ISSUE-042) (by `@claude-code`)

### Documentation
- docs(roadmap): note that four projects are on v3.14.3 in R-13 (by `@claude-code`)

## [3.14.4] - 2026-12-22

### Fixed
- fix(update): reuse the open post-update ROADMAP item instead of adding a duplicate on every update (ISSUE-041) (by `@claude-code`)

## [3.14.3] - 2026-12-22

### Fixed
- fix(tests): use a version no release can reach as the sample in the SPEC-013 ROADMAP title test (ISSUE-040) (by `@claude-code`)

## [3.14.2] - 2026-12-22

### Fixed
- fix(update): show the most severe finding, not code-review-guard's banner, in the ROADMAP item (ISSUE-039) (by `@claude-code`)
- fix(update): escape pipes in the post-update ROADMAP item so a finding cannot split the table row (ISSUE-039) (by `@claude-code`)

### Documentation
- docs(history): add the autosaved record of this session (by `@claude-code`)

## [3.14.1] - 2026-12-22

### Fixed
- fix(update): do not link docs/INTEGRATIONS.md from a migrated AGENTS.md when the project lacks it, and show the line after a reason ending in a colon (ISSUE-038) (by `@claude-code`)

## [3.14.0] - 2026-12-22

### Added
- feat(update): upgrade old projects without failing on retired files, old AGENTS.md or project findings (R-12) (by `@claude-code`)

### Documentation
- docs(docs): update docs documentation (ADR-009, ADR-012, ISSUE-018, ISSUE-020, TASK-013, TASK-014, TASK-021, TASK-022) (by `@claude-code`)

## [3.13.1] - 2026-12-22

### Fixed
- fix(docs): report absolute file:/// links as broken everywhere and make ISSUE-006's links relative (ISSUE-037) (by `@claude-code`)

## [3.13.0] - 2026-12-22

### Added
- feat(agent): block commits of other agents' in-progress files, write records atomically under a lock, renumber duplicates, autosave conversations and WIP snapshots from hooks, keep summaries in docs/history, add handover bundles, lint the framework, run tests in parallel, check FastAPI factories, MCP confirm and committed migrations (SPEC-011, ISSUE-029, TASK-020) (`TASK-020`, by `@claude-code`)
- feat(agent): stop fix commits without an ISSUE and dependency or layer changes without an ADR unless a reason is written, list unrecorded commits before a release, fill the ISSUE index code column, backfill seven missing ISSUEs (SPEC-012, ISSUE-030, ISSUE-031, ISSUE-032, ISSUE-033, ISSUE-034, ISSUE-035, ISSUE-036, TASK-021) (`TASK-021`, by `@claude-code`)
- feat(update): merge framework files the project edited with the new template version three-way, keep *.template only when both changed the same lines (ADR-012, TASK-022) (`TASK-022`, by `@claude-code`)

### Fixed
- fix(records): require resolved ISSUEs to name existing regression tests and ADR code paths to exist in docs check, add the missing ISSUE-005 and ISSUE-012 regression tests, correct stale ADR, SPEC and ISSUE records, point the indexes at agentctl commands (ISSUE-004, ISSUE-005, ISSUE-011, ISSUE-012, ISSUE-014) (by `@claude-code`)

## [3.12.1] - 2026-12-22

### Testing
- test(offline): run the migration and closeout tests with this interpreter's unittest, ruff and mypy so they pass without uv's cache (ISSUE-028) (by `@claude-code`)

## [3.12.0] - 2026-12-22

### Added
- feat(agent): check more rules with ruff, show folder rules at the right moment, auto-fix generated files in check, add spec done and resolved-needs-test, measure and slim MCP context, classify network errors, report release progress (SPEC-010, ISSUE-026, ISSUE-027, TASK-019) (`TASK-019`, by `@claude-code`)

### Fixed
- fix(ci): retry unreadable CI status until the timeout and report it as unknown, not as a failure (ISSUE-025) (by `@claude-code`)

## [3.11.0] - 2026-12-22

### Added
- feat(agent): enforce rules with tools, add noun-verb state commands, release preflight/ship, probe and run-status MCP tools (SPEC-007, TASK-016) (by `@claude-code`)
- feat(agent): write CHANGELOG entries as changelog.d fragments merged at release, keep only the task table on the handoff board, report unattributed commits (SPEC-008, ADR-010, ISSUE-020, TASK-017) (`TASK-017`, by `@claude-code`)
- feat(framework): run the framework from a shared per-version cache outside the project, with framework path/exec/mode, hook and skill support, external-aware update and CI (SPEC-009, ADR-011, ISSUE-021, TASK-018) (`TASK-018`, by `@claude-code`)

### Changed
- perf(agent): fail fast in finish, print a short report, match route parameters in the inventory, add commit --push --wait-ci, slim PROJECT_RULES (TASK-015) (by `@claude-code`)

### Fixed
- fix(release): treat a network timeout in the vulnerability scan as unchecked and keep CHANGELOG fragments out of the project tree (ISSUE-022, ISSUE-023) (by `@claude-code`)

### Testing
- test(closeout): run the graphify closeout test with this interpreter so it never downloads Python (ISSUE-024) (by `@claude-code`)

## [3.10.0] - 2026-12-22

### Added
- feat(hub): serve the template hub under the strict CSP with page modules and an in-page confirm dialog (SPEC-006, R-03, TASK-014) (by `@claude-code`)

### Documentation
- docs(spec): add SPEC-006 draft for a strict CSP on the template hub (R-03, TASK-014) (by `@claude-code`)
- docs(spec): link SPEC-003 to SPEC-006 (by `@claude-code`)
- docs(spec): approve SPEC-006, add ADR-009 for the /docs CSP and the multi-role plan (TASK-014) (by `@claude-code`)
- docs(inventory): list the hub page module routes and name them in the SPEC-006 test (by `@claude-code`)

## [3.9.2] - 2026-12-16

### Fixed
- fix(release): mark a GitHub Release as Latest only when it is the highest version (ISSUE-019) (by `@claude-code`)
- fix(security): scan staged changes with the push-time gitleaks rules at commit (R-08, ISSUE-018) (by `@claude-code`)

## [3.9.1] - 2026-12-16

### Fixed
- fix(security): give new projects a comment-only .gitleaksignore and record the scan mismatch (ISSUE-018) (by `@claude-code`)

## [3.9.0] - 2026-12-16

### Added
- feat(storage): add shared atomic_write, file_lock and RunLock; feedback writes keep permissions under a lock (SPEC-005 step 1) (TASK-012) (`TASK-012`, by `@claude-code`)
- feat(runs): record run progress and heartbeats in SQLite and add agentctl runs with stuck detection (SPEC-005 step 4) (TASK-012) (`TASK-012`, by `@claude-code`)
- feat(scaffold): give new Python projects the storage tools with tests and hint at newer versions on update (SPEC-005 step 2) (TASK-012) (`TASK-012`, by `@claude-code`)
- feat(guard): warn on direct file writes in services, use atomic_write in the template's services, fix ROADMAP row placement (SPEC-005 step 3) (TASK-012) (`TASK-012`, by `@claude-code`)

### Documentation
- docs(plan): add the multi-role plan for SPEC-005 (TASK-012) (`TASK-012`, by `@claude-code`)

## [3.8.1] - 2026-12-15

### Fixed
- fix(update): keep framework.lock unchanged when nothing changed and refresh the board in release commits (by `@claude-code`)

## [3.8.0] - 2026-12-15

### Added
- feat(release): verify versions, test in a clean checkout, scan dependencies and push branch and tag atomically (SPEC-004 phase 1) (TASK-011) (`TASK-011`, by `@claude-code`)
- feat(update): prove writers are idempotent and report cleaned duplicate hooks (SPEC-004 phase 2) (TASK-011) (`TASK-011`, by `@claude-code`)
- feat(test): select related tests with graphify or imports, one-line success output and --json (SPEC-004 phase 3) (TASK-011) (`TASK-011`, by `@claude-code`)
- feat(agents): add doctor --agents, retire compliance-scanner and project-auditor, cap SKILL.md at 60 lines and keep entry files stable (SPEC-004 phase 4) (TASK-011) (`TASK-011`, by `@claude-code`)

### Fixed
- fix(deps): upgrade opentelemetry-api to 1.46.1 for CVE-2026-126360 (TASK-009) (`TASK-009`, by `@claude-code`)
- fix(commit): refresh the handoff board in every agentctl commit (by `@claude-code`)

### Documentation
- docs(skills): let superpowers own the TDD method and keep tdd-bugfix project-specific (ADR-008) (TASK-010) (`TASK-010`, by `@claude-code`)
- docs(spec): add SPEC-004 draft for release safety, idempotent writers, fast feedback and agent efficiency (TASK-010) (`TASK-010`, by `@claude-code`)
- docs(spec): record SPEC-004 decisions (graphify-first test selection) and split shared IO and run status into SPEC-005 (by `@claude-code`)
- docs(plan): add the multi-role plan for SPEC-004 and record SPEC-005 decisions (by `@claude-code`)

## [3.7.1] - 2026-12-15

### Fixed
- fix(release): bump FRAMEWORK_VERSION on release, count only non-ignored tests, stop duplicating the SessionStart hook (TASK-009) (`TASK-009`, by `@claude-code`)

## [3.7.0] - 2026-12-15

### Added
- feat(framework): implement SPEC-003 phase 0 framework fixes (R1.1-R1.11) (by `@claude-code`)
- feat(framework): implement SPEC-003 phase 1 rule slimming and context loading (R8.1-R8.27) (by `@claude-code`)
- feat(security): implement SPEC-003 phase 2 security baseline (R2.1-R2.8) (by `@claude-code`)
- feat(framework): implement SPEC-003 phase 3 project scale, work scope and completion definition (R0.1-R0.7, R3.1-R3.6) (TASK-005) (`TASK-005`, by `@claude-code`)
- feat(framework): implement SPEC-003 phase 4 document linkage, spec tracing, plans and habit consolidation (R4.1-R4.9) (TASK-006) (`TASK-006`, by `@claude-code`)
- feat(packs): implement SPEC-003 phase 5 web and API modules (R5.1-R5.9) (TASK-007) (`TASK-007`, by `@claude-code`)
- feat(standards): implement SPEC-003 phase 6 standards, debt ceilings and optional tests (R6.1-R6.5) (TASK-008) (`TASK-008`, by `@claude-code`)

### Changed
- 補齊 system 級範本檔（update.sh、GLOSSARY、ROADMAP）

### Fixed
- fix(security): align gitleaks email rule with fallback and keep backslashes in tracker records (ISSUE-008) (by `@claude-code`)
- fix(guard): read multi-line TS signatures, apply junior-project-hub feedback and accurate feature inventory (by `@claude-code`)

### Documentation
- docs(spec): mark SPEC-003 implemented after recording all 106 feedback decisions (by `@claude-code`)

## [3.6.0] - 2026-12-14

> 補發版（SPEC-003 R1.7）：3.5.0 與 3.6.0 的版號當時直接在 Unreleased 中修改、沒有經過 `finish --tag`。本段收錄 3.4.0 之後到 2026-12-14 的全部變更（含 3.5.0），並補上 `v3.6.0` 標籤。

### Added
- feat(standards): implement Progressive Disclosure standards modularization into 10 task-focused sub-modules (by `@Antigravity`)
- feat(agents): rewrite AGENTS.md §4 with task-based progressive routing table to prevent token bloat (by `@Antigravity`)
- feat(graphify): add .graphifyignore to template framework files to eliminate 3rd-party noise (by `@Antigravity`)
- feat(frontend): add Step 0 Prerequisite Mockup Gate with audience psychology and Figma thinking (by `@Antigravity`)
- docs(adr): record ADR-005 on supporting global graphify and superpowers methodology (by `@antigravity`)
- feat(skills): add project-auditor skill to audit conversation records, ADRs and known issues completeness before finish (by `@antigravity`)
- feat(closeout): add document completeness and ADR/Known Issues missing guard in session-closeout (--strict-docs) (by `@antigravity`)
- feat(tracker): add fast record extraction options (--cause, --fix, --decision, etc.) in tracker_cli.py (by `@antigravity`)
- feat(doctor): add global symlink integrity diagnostic in doctor.py (by `@antigravity`)
- docs(adr): record ADR-004 on dual-scope global skills symlinks (by `@antigravity`)
- docs(issues): record ISSUE-004 on closeout symlink root detection and ISSUE-005 on secret regex negative lookbehind (by `@antigravity`)
- feat(skills): add project-auditor skill and enhance finish/closeout documentation guards (by `@antigravity`)
- feat(standards): integrate user habits, empirical verification, data mutation guard and closeout habits extraction (by `@Antigravity`)
- feat(standards): modularize standards into task-based sub-modules and bump framework to v3.5.0 (by `@Antigravity`)
- feat(standards): add iron rule 14 for one-click install and seamless lifecycle updates (by `@antigravity`)
- feat(skills): add compliance-scanner skill and agentctl scan command (by `@antigravity`)
- feat(standards): add iron rule 15 for zero-tolerance immediate code review resolution (by `@antigravity`)
- feat(framework): implement tier 1 and tier 2 template upgrades (v3.6.0) (by `@antigravity`)
- feat(standards): add SDD/BDD/TDD tiered workflow (rule 16) and BDD Given/When/Then spec template (by `@antigravity`)
- feat(web): integrate Google Chrome Modern Web Guidance standard and document installed Antigravity plugins (by `@antigravity`)
- feat(registry): exclude projects marked `status = "terminated"` from tracked projects and bulk updates (by `@antigravity`)
- feat(registry): support terminated project status in tracked_projects (by `@antigravity`)
- feat(web): integrate project web launcher hub, MCP/OpenAPI endpoints, and scripts/hub.py single-command CLI (SPEC-001) (by `@antigravity`)
- feat(hub): clear all review warnings and add master-child live linkage (SPEC-002) (by `@antigravity`)

### Fixed
- fix(tests): exclude conversations and graphify-out directories from zsh paste safe doc check (by `@antigravity`)
- fix(framework): backport setup_env import hints check and auto_commit missing file staging (by `@antigravity`)
- fix(skills): remove bash comments in compliance-scanner doc for zsh compatibility (by `@antigravity`)
- fix(closeout): run graphify update synchronously and harden hook detach (ISSUE-006) (by `@antigravity`)
- fix(docs/entrypoints): fix docs/entrypoints logic (ADR-002, ADR-005, ISSUE-006) (by `@antigravity`)

### Documentation
- docs: add superpowers plugin and methodology skills to local AI environment (by `@antigravity`)
- docs: add graphify environment support and gitignore (by `@antigravity`)
- docs(standards): standardize web app and architecture rules for local AI (by `@antigravity`)
- docs(adr/test): update adr/test documentation (ADR-002, ADR-003, ADR-004, ADR-005) (by `@antigravity`)
- docs(standards): eliminate duplicate entry and generalize layout terms (by `@antigravity`)
- docs(docs): update docs documentation (by `@antigravity`)
- docs(spec): add SPEC-003 feedback integration plan and ADR-006 project scale and work scope (by `@claude-code`)
- docs(spec): load task-scoped standards through skills in SPEC-003 phase 1 (by `@claude-code`)
- docs(spec): wrap skills around CLI commands in SPEC-003 phase 1 (by `@claude-code`)
- docs(spec): add token-saving workflow requirements R8.18-R8.26 to SPEC-003 (by `@claude-code`)
- docs(adr): limit supported agents to Claude Code and Antigravity (ADR-007, SPEC-003 R8.27) (by `@claude-code`)
- docs(spec): add habit consolidation at closeout and cross-project feedback merge (SPEC-003 R4.9) (by `@claude-code`)

### Chore
- chore: sync agent adapters and project tree (by `@antigravity`)
- chore(project): update project tooling and config (by `@antigravity`)

## [3.4.0] - 2026-10-22

### Added
- feat(logging): template commands log to DATA_DIR/logs with a run id (by `@claude-code`)
- Module logger required in every program file (ADR-003): code-review-guard reports a CRITICAL
  `[Logging]` finding when a source file in a layer defines functions but creates no module logger
  (Python `logging.getLogger(__name__)`, JS/TS `createLogger(...)`, Go `slog`, Rust `log`).
  Configured with `[quality] require_logger` and `logger_exempt_layers`; on by default in new
  projects, off when the key is missing (existing projects opt in).
  The template turns it on for itself (`config/runtime.py`, `entrypoints/web_routes.py` and
  `entrypoints/openwebui_tool.py` now log too).
- Every stack's starter code logs: Node `src/config/logger.js` (run id, `DATA_DIR/logs/app.log` and
  `errors.log`, `src/entrypoints/cli.js`), Go `internal/config/logging.go` (log/slog, files in
  `DATA_DIR/logs`), Rust `src/logging.rs` + `src/main.rs` (log crate), web `web/logger.js`, GAS
  `src/Log.js`, mobile loggers in every module with `setLogLevel()`; every generated Python module
  (api, db, ollama, evals, alembic) creates a module logger. The adapter and web skeleton generators too.

### Changed
- Session closeout: the agent first updates every Markdown document; `agentctl closeout` lists the project documents this session did not touch, then commits and pushes to the upstream branch (`--no-push` keeps it local).
- Go and Rust starters moved from `packs/other_packs.py` to `packs/go_pack.py` and `packs/rust_pack.py`;
  AGENTS.md rule 12 and CODING_PRINCIPLES §0.4 describe the module logger per language.

## [3.3.0] - 2026-10-21

### Added
- feat(tools): every action tracks registered projects; add existing project and git fetch (by `@claude-code`)
- feat(tools): Open WebUI tool can add existing projects and git fetch (by `@claude-code`)

### Fixed
- fix(migration): quote the Python path in migration --verify (by `@claude-code`)

### Documentation
- docs: ADR-002 tracked projects and ISSUE-001 preview cannot read Desktop (by `@claude-code`)

## [3.2.0] - 2026-10-21
### Changed
- The template uses the layout of the projects it creates (ADR-001): framework files moved to
  `.agents/{bin,hooks,lib,skills}/`, `docs/standards/` and `scripts/agentctl.py`; the template's own code
  moved to `src/project_template/` (entrypoints → services → packs → adapters → config); commands are now
  `python3 scripts/<command>.py`.
- `scripts/update_all.py` runs the template's own updater with `--project`, so v3.1 projects can update.
- The template has its own AGENTS.md, handoff board, ADRs, `pyproject.toml`/`uv.lock`, and passes
  `agentctl check` (comments, layers, ruff, mypy strict).

## [3.1.0] - 2026-10-21
### Added
- Project overview web page with registry, push and one-click actions; JSON API, MCP and Open WebUI tool.
