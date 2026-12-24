# ISSUE-028：Two tests ran uv inside scaffolded projects and passed only where uv's cache already held mypy

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`-`（建立時沒有任務卡；新增此檔的 commit：8035441）

## 1. 現象

CI of v3.12.0 failed: test_verify_requires_full_compliance and test_closeout_blocks_foreign_in_progress_task_unless_scoped_or_forced; uv said 'mypy was not found in the cache … the network was disabled'

- **錯誤訊息**：`error: No solution found when resolving dependencies … Because mypy was not found in the cache … Packages were unavailable because the network was disabled.`
- **重現步驟**：`UV_CACHE_DIR=<空資料夾> python -m unittest tests.test_framework_migration.MigrationTest.test_verify_requires_full_compliance`。
- **影響範圍**：v3.12.0 已推送但 CI 失敗；只在快取有 mypy 的電腦通過，結果依電腦而不同。

## 2. 根本原因

Both tests run the scaffolded project's own commands (uv run python -m unittest, uv run ruff, uv run mypy). With UV_OFFLINE=1 from SPEC-010 R17 uv may only read its cache; the CI runner's cache has no mypy. Before R17 these tests silently downloaded packages on CI, so they were never offline
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

Both tests replace the project's test, lint and typecheck commands with this interpreter's unittest, ruff and mypy and assert no 'uv run' is left; the whole suite was rerun with an empty UV_CACHE_DIR to find any other test that needs uv's cache（相關程式碼註解加 `Refs: ISSUE-028`）

## 4. 防回歸

tests/test_framework_migration.py 的 `MigrationTest.test_verify_requires_full_compliance`、tests/test_tier1_tier2.py 的 `test_closeout_blocks_foreign_in_progress_task_unless_scoped_or_forced`（兩者都斷言沒有 `uv run` 指令）；以空的 `UV_CACHE_DIR` 跑完整測試確認
