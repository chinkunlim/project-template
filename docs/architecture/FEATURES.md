# 功能盤點（自動產生，請勿手改）

> 由 `agentctl inventory` 產生（SPEC-003 R3.5）。發版前逐項確認：還需要嗎？有測試嗎？說明文件寫了嗎？
> 「測試」欄是名稱有沒有出現在 `tests/`，只是提示，不代表行為都測到了。

| 類型 | 名稱 | 位置 | 測試 |
|---|---|---|---|
| CLI | `autostart` | `src/project_template/entrypoints/hub_cli.py` | ✅ |
| CLI | `feedback-add` | `src/project_template/entrypoints/hub_cli.py` | ✅ |
| CLI | `feedback-consolidate` | `src/project_template/entrypoints/hub_cli.py` | ✅ |
| CLI | `feedback_cli` | `src/project_template/entrypoints/feedback_cli.py` | ❌ |
| CLI | `graphify` | `src/project_template/entrypoints/hub_cli.py` | ✅ |
| CLI | `init_cli` | `src/project_template/entrypoints/init_cli.py` | ✅ |
| CLI | `launch` | `src/project_template/entrypoints/hub_cli.py` | ✅ |
| CLI | `migrate_cli` | `src/project_template/entrypoints/migrate_cli.py` | ❌ |
| CLI | `scan` | `src/project_template/entrypoints/hub_cli.py` | ✅ |
| CLI | `skills_sync_cli` | `src/project_template/entrypoints/skills_sync_cli.py` | ❌ |
| CLI | `stop-all` | `src/project_template/entrypoints/hub_cli.py` | ✅ |
| CLI | `stop-project` | `src/project_template/entrypoints/hub_cli.py` | ❌ |
| CLI | `template_mcp` | `src/project_template/entrypoints/template_mcp.py` | ✅ |
| CLI | `update_all_cli` | `src/project_template/entrypoints/update_all_cli.py` | ❌ |
| CLI | `web_ui` | `src/project_template/entrypoints/web_ui.py` | ✅ |
| HTTP | `GET /` | `src/project_template/entrypoints/page_routes.py` | ✅ |
| HTTP | `GET /api/dirs` | `src/project_template/entrypoints/web_routes.py` | ❌ |
| HTTP | `GET /api/feedback` | `src/project_template/entrypoints/web_routes.py` | ✅ |
| HTTP | `GET /api/info` | `src/project_template/entrypoints/web_routes.py` | ✅ |
| HTTP | `GET /api/job` | `src/project_template/entrypoints/web_routes.py` | ✅ |
| HTTP | `GET /api/job/events` | `src/project_template/entrypoints/web_routes.py` | ✅ |
| HTTP | `GET /api/overview` | `src/project_template/entrypoints/web_routes.py` | ✅ |
| HTTP | `GET /api/projects` | `src/project_template/entrypoints/web_routes.py` | ✅ |
| HTTP | `GET /api/web/logs` | `src/project_template/entrypoints/web_launcher_routes.py` | ✅ |
| HTTP | `GET /api/web/services` | `src/project_template/entrypoints/web_launcher_routes.py` | ✅ |
| HTTP | `GET /{name}.css` | `src/project_template/entrypoints/page_routes.py` | ✅ |
| HTTP | `GET /{name}.js` | `src/project_template/entrypoints/page_routes.py` | ✅ |
| HTTP | `POST /api/create` | `src/project_template/entrypoints/web_routes.py` | ✅ |
| HTTP | `POST /api/data-preview` | `src/project_template/entrypoints/web_routes.py` | ✅ |
| HTTP | `POST /api/feedback/add` | `src/project_template/entrypoints/linkage_routes.py` | ✅ |
| HTTP | `POST /api/feedback/status` | `src/project_template/entrypoints/linkage_routes.py` | ✅ |
| HTTP | `POST /api/fetch` | `src/project_template/entrypoints/web_routes.py` | ✅ |
| HTTP | `POST /api/job/cancel` | `src/project_template/entrypoints/web_routes.py` | ❌ |
| HTTP | `POST /api/migrate` | `src/project_template/entrypoints/web_routes.py` | ❌ |
| HTTP | `POST /api/pick-folder` | `src/project_template/entrypoints/web_routes.py` | ❌ |
| HTTP | `POST /api/project-command` | `src/project_template/entrypoints/web_routes.py` | ✅ |
| HTTP | `POST /api/projects/graphify` | `src/project_template/entrypoints/linkage_routes.py` | ✅ |
| HTTP | `POST /api/push` | `src/project_template/entrypoints/web_routes.py` | ❌ |
| HTTP | `POST /api/registry/add` | `src/project_template/entrypoints/web_routes.py` | ✅ |
| HTTP | `POST /api/registry/forget` | `src/project_template/entrypoints/web_routes.py` | ❌ |
| HTTP | `POST /api/reveal` | `src/project_template/entrypoints/web_routes.py` | ❌ |
| HTTP | `POST /api/update/apply` | `src/project_template/entrypoints/web_routes.py` | ❌ |
| HTTP | `POST /api/update/preview` | `src/project_template/entrypoints/web_routes.py` | ❌ |
| HTTP | `POST /api/web/start` | `src/project_template/entrypoints/web_launcher_routes.py` | ✅ |
| HTTP | `POST /api/web/stop` | `src/project_template/entrypoints/web_launcher_routes.py` | ✅ |
| HTTP | `POST /api/web/stop-all` | `src/project_template/entrypoints/web_launcher_routes.py` | ✅ |

共 46 項，14 項在測試中找不到名稱。
