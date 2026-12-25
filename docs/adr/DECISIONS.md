# 架構決策 (Architecture Decision Records)

記錄「為什麼這樣設計」：每個重要的架構取捨一個檔案，之後的人（或 Agent）不用再猜。

- 新增：`python3 scripts/agentctl.py adr new <slug> --title "標題" --agent <名字>`（草稿加 `--status Proposed`）；改狀態：`agentctl adr status ADR-NNN Accepted`。編號在鎖內取得，平行建立不會撞號。
- 格式：[`_TEMPLATE.md`](_TEMPLATE.md)；在相關程式碼註解加 `Refs: ADR-NNN`。
- 決策被推翻時不要刪檔，把狀態改成 `Superseded by ADR-NNN`。

> 命名規則：`_TEMPLATE.md` 是新增紀錄時要照著寫的範本；紀錄檔命名為 `NNN-<slug>.md`。整個專案只有根目錄一份 `README.md`。

## 總表

| ADR | 標題 | 狀態 | 日期 | 相關程式 |
|---|---|---|---|---|
| [ADR-001](001-template-uses-project-layout.md) | 母版本身採用新專案的結構 | Accepted | 2026-10-21 | `.agents/project.toml`、`src/project_template/`、`scripts/` |
| [ADR-002](002-tracked-projects.md) | 所有動作作用在同一組追蹤的專案（資料夾＋登記清單） | Accepted | 2026-10-21 | `services/update_all.py`（`tracked_projects`）、`services/template_service.py`、`entrypoints/{web_routes,template_mcp,update_all_cli,feedback_cli,openwebui_tool}.py` |
| [ADR-003](003-module-logger-required.md) | 每個有函式的程式檔都要建立模組 logger（code-review-guard 強制） | Accepted | 2026-10-22 | `.agents/skills/code-review-guard/scripts/review_guard.py`（`logger_required`）、`.agents/lib/project_config.py`、`packs/stack_config.py`、`packs/*_pack.py` |
| [ADR-004](004-global-dual-scope-skills-symlink.md) | 全域雙軌 Skills 軟連結映射 (Dual-Scope Global Skills Symlinking) | Accepted | 2026-11-01 | `.agents/skills/*`、`~/.gemini/config/skills/`、`~/.claude/skills/`、`scripts/update_all.py` |
| [ADR-005](005-support-global-graphify-and-superpowers.md) | 支援全域 Graphify 代碼圖譜與 Superpowers 開發方法論 | Accepted | 2026-11-02 | `packs/stack_config.py`、`docs/standards/LOCAL_AI_ENVIRONMENT.md`、`.gitignore` |
| [ADR-006](006-project-scale-and-work-scope.md) | 專案規模 scale 與工作規模 scope（feature／module／system） | Accepted | 2026-12-14 | `docs/specs/003-integrate-gemini-feedback.md`、`.agents/project.toml`（`[project] scale`）、`.agents/lib/scale.py`、`.agents/bin/scale_cmd.py` |
| [ADR-007](007-support-claude-code-and-antigravity-only.md) | 只支援 Claude Code 與 Antigravity 兩個 Agent 工具 | Accepted | 2026-12-14 | `.agents/lib/project_config.py`（`[agents] adapters`）、`.agents/bin/sync_agent_adapters.py`、`docs/specs/003-integrate-gemini-feedback.md` R8.27 |
| [ADR-008](008-superpowers-owns-methodology-template-skills-own-project-rules.md) | 方法論交給 superpowers，母版 skill 只寫本專案的做法 | Accepted | 2026-12-15 | `.agents/skills/tdd-bugfix/SKILL.md` |
| [ADR-009](009-hub-docs-page-relaxed-csp.md) | 總控台的 `/docs` 只在這一條路徑放寬 CSP | Accepted | 2026-12-22 | `src/project_template/entrypoints/web_ui.py`、`docs/specs/006-hub-strict-csp.md` |
| [ADR-010](010-changelog-fragments.md) | CHANGELOG 改用每個變更一個片段檔 | Accepted | 2026-12-22 | `.agents/bin/auto_commit.py`、`.agents/bin/finish.py`、`.agents/lib/changelog_fragments.py` |
| [ADR-011](011-framework-as-uv-tool.md) | 框架放在專案外的每版共用快取，不再複製進每個專案 | Accepted | 2026-12-22 | `scripts/agentctl.py`（取得與快取框架版本）、`.agents/bin/framework_cmd.py`、`.agents/hooks/_framework.sh` |
| [ADR-012](012-evaluate-copier-for-template-updates.md) | 框架更新時，專案改過的檔案用三方合併（不改用 copier） | Accepted | 2026-12-22 | `.agents/bin/update_framework.py`（衝突檔的處理） |
| [ADR-013](013-update-removes-retired-files-and-migrates-agents-md.md) | 框架更新會移除退役檔、把舊格式 AGENTS.md 換成新格式 | Accepted | 2026-12-22 | `.agents/bin/update_framework.py`（`retire_files`、`migrate_agents_md`）、`.agents/lib/agents_md.py`、`src/project_template/services/update_all.py` |
| [ADR-014](014-external-mode-by-default.md) | 新專案預設使用 external 框架模式 | Accepted | 2026-12-23 | `src/project_template/services/scaffold.py`（`use_external_framework`、`seed_framework_cache`）、`entrypoints/init_cli.py`（`--framework`）、`.agents/bin/framework_cmd.py`（`framework_references`） |
| [ADR-015](015-agent-deny-list-without-hook.md) | AI 助手的防注入防線用 deny 清單，不加 PreToolUse hook | Accepted | 2026-12-23 | `.agents/lib/agent_permissions.py`、`.agents/bin/sync_agent_adapters.py`（`write_permissions`）、`.agents/bin/doctor.py` |
| [ADR-016](016-pretooluse-bash-guard.md) | 用 PreToolUse hook 解析 Bash 指令，補 deny 清單擋不住的寫法 | Accepted | 2026-12-24 | `.agents/lib/bash_guard.py`、`.agents/bin/guard_bash.py`、`.agents/lib/agent_permissions.py`、`.agents/bin/sync_agent_adapters.py` |
| [ADR-017](017-push-consent-via-hook-ask.md) | 推送與寫入工具的同意改由 Claude Code 跳出確認 | Accepted | 2026-12-24 | `.agents/lib/bash_guard.py`、`.agents/lib/agent_permissions.py`、`.agents/hooks/pre-push` |
| [ADR-018](018-secrets-outside-project.md) | 秘密移出專案資料夾，放 ~/.config/<專案>/ | Accepted | 2026-12-24 | `.agents/bin/doctor.py`、`src/project_template/packs/python_config_templates.py` |
| [ADR-019](019-verify-framework-commit.md) | external 模式取得框架後核對 commit | Accepted | 2026-12-24 | `scripts/agentctl.py`、`.agents/lib/framework_install.py` |
| [ADR-020](020-openwebui-origin-opt-in.md) | Hub 預設不開放 Open WebUI 的跨來源寫入 | Accepted | 2026-12-24 | `src/project_template/entrypoints/web_ui.py` |
| [ADR-021](021-experimental-language-packs.md) | go、rust、gas、mobile 附加模組標為實驗性 | Accepted | 2026-12-24 | `src/project_template/packs/stack_config.py` |
| [ADR-022](022-history-local-only.md) | 對話自動存檔摘要只留本機，不進 git | Accepted | 2026-12-24 | `.agents/bin/sync_agent_adapters.py`、`.gitignore` |
| [ADR-023](023-release-cadence.md) | 發版節奏：安全修正立即發，其餘每週 | Accepted | 2026-12-24 | `.agents/bin/release_tag.py` |
| [ADR-024](024-review-roles-kickoff-and-suggestions.md) | 審查角色：開工用全部角色，之後依情況建議 | Accepted | 2026-12-25 | `.agents/lib/review_roles.py` |
