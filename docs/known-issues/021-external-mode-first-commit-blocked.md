# ISSUE-021：The first commit after switching to external mode was blocked by the gitleaks config and the test-deletion guard

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-018`

## 1. 現象

SPEC-009 S9 的端對端測試：專案切到 `external` 後，第一個 `agentctl commit` 失敗（發版前由測試抓到，沒有影響任何專案）。

- **錯誤訊息**：
  - `gitleaks failed rc=1: ... failed to load extended config, err: open .agents/lib/gitleaks-base.toml: no such file or directory`
  - `❌ [COMMIT BLOCKED] [RULE-TEST-022] 刪除測試檔要在 commit 訊息寫原因與關聯編號： - .agents/bin/test_cmd.py - .agents/lib/test_select.py`
- **重現步驟**：新專案 → `agentctl framework mode external --source <repo> --yes` → `agentctl commit`。
- **影響範圍**：`external` 模式無法提交；切換本身也無法提交。

## 2. 根本原因

兩個地方假設框架一定在專案裡：

1. 新專案的 `.gitleaks.toml`（`packs/security_pack.py` 的 `GITLEAKS_TOML`）用相對路徑 `[extend] path = ".agents/lib/gitleaks-base.toml"`；`.agents/bin/push_scan.py` 的 `gitleaks_config()` 直接把它交給 gitleaks，切到 `external` 後那個檔案不在專案裡。
2. `.agents/bin/check_commit_msg.py` 的 `deleted_tests()` 用檔名判斷測試檔（`test_*.py`），框架自己的 `test_cmd.py`、`test_select.py` 也符合，移除框架被當成刪除測試。

## 3. 修正或規避方式

1. `gitleaks_config()` 在專案沒有 `.agents/lib/gitleaks-base.toml` 時，把專案設定複製到暫存資料夾、延伸路徑改成共用框架的絕對路徑；專案自己的規則照樣生效。
2. `deleted_tests()` 不把 `.agents/bin/`、`.agents/lib/` 底下的檔案當成測試。

## 4. 防回歸

`tests/test_spec009.py` 的 `PhaseTwoTest.test_switch_to_external`（切換後 `agentctl commit` 與 `agentctl check` 都要成功）；還原任一修正，這個測試都會失敗。
