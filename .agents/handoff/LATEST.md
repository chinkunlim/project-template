# 🤝 Agent 狀態看板與交接紀錄 (`LATEST.md`)

> **AI Agent 開工必讀**：進入對話時請先閱讀下方「即時狀態看板」，確認上一位 Agent 的完成進度、待接手任務 (`handed_off`) 與注意事項；詳細過程請看本機的 `.agents/conversations/`。

<!-- LIVE_STATE_START -->
## 📊 即時狀態看板 (Live Snapshot)

> 分支與最新 commit 不寫在這裡（每次 commit 都會變，平行工作會衝突；SPEC-008 R6），請執行 `agentctl status`。

### 🎯 進行中 / 待接手任務 (Active & Handed-Off Tasks)

> 目前無進行中或待接手任務。可執行 `python3 scripts/agentctl.py task create "任務名稱" --agent <name>` 建立任務。

<!-- LIVE_STATE_END -->

## 📜 交接與活動時間軸 (Handoff & Activity Timeline)

### [2026-12-22 08:37 UTC] 完成任務 `TASK-022` — ADR-012 option C: three-way merge framework files the project edited (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: update_framework merges project-edited framework files three-way against the installed template version; *.template only on overlapping edits

### [2026-12-22 08:36 UTC] 建立任務 `TASK-022`: ADR-012 option C: three-way merge framework files the project edited (by `claude-code`)
- **狀態**: `in_progress`
- **相關範圍**: `-`

### [2026-12-22 08:13 UTC] 完成任務 `TASK-021` — SPEC-012: fixes need an ISSUE and decisions an ADR at commit time, with a written reason to skip (by `claude-code`)
- **狀態**: ✅ 已完成 (`done`)
- **完成摘要**: SPEC-012 implemented; every scenario has a test
