# ISSUE-018：commit 時與推送時的秘密掃描規則不同，假值到推送才被擋

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-16
- **Agent**：`claude-code`
- **任務**：`TASK-012`

## 1. 現象

v3.9.0 推送時，pre-push 的 gitleaks 擋下 `tests/test_spec005.py` 第 198 行的假 token 字面值（`generic-api-key`）。這是測試遮蔽秘密用的假值，但 commit 時的檢查沒有發現，到推送才被擋，前面 8 個 commit 都要處理。修正後又因為 `.gitleaksignore` 只在母版、新專案沒有，CI 的版面一致性測試失敗（v3.9.0 tag 已公開，以 v3.9.1 往前修）。

## 2. 根本原因

- pre-commit 只用內建的備用規則（`secret_rules.py`），pre-push 在有 gitleaks 時用 gitleaks；兩套規則不同，`token=<值>` 這種寫法只有 gitleaks 會擋。
- 處理誤判後，Agent 只跑了部分測試就手動移動本機 tag，沒有重跑 `finish --tag`，跳過了乾淨環境的完整測試，所以版面測試的失敗到 CI 才出現。

## 3. 修正或規避方式

- 測試改成在執行時組出假值，不再以字面值出現；`69a2073` 那一行登記在 `.gitleaksignore`（只針對該 commit、檔案、規則與行號，寫明原因）。
- 新專案也產生 `.gitleaksignore`（只有說明、沒有任何例外），母版與新專案的版面一致。
- 規避：發版後的任何修改一律重跑 `finish --tag`，不手動移動 tag。
- 根治（ROADMAP R-08，TASK-013）：pre-commit 在有 gitleaks 時執行 `push_scan.py --staged`，用和推送前同一份設定（`.gitleaks.toml`、`.gitleaksignore`）掃暫存區；email 一樣只在公開 repo 擋下。沒有 gitleaks 時維持內建規則。

## 4. 防回歸

- **測試**：`tests/test_release_fixes.py::GitleaksIgnoreTest`、`tests/test_framework.py::TemplateLayoutTest`、`tests/test_spec003_phase2.py::StagedScanTest`
- **檔案**：`.agents/hooks/pre-commit`、`.agents/bin/push_scan.py`、`.gitleaksignore`、`src/project_template/packs/security_pack.py`、`tests/test_spec005.py`
- 規格：[SPEC-005](../specs/005-shared-io-and-run-status.md)
