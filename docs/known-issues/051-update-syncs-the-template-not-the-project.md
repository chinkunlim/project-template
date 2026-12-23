# ISSUE-051：update_all 的 sync 跑在母版上，專案的入口檔與 deny 清單從沒更新

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`R-13`（v3.21.1 更新各專案時發現）

## 1. 現象

update_all 更新專案後，專案的 `CLAUDE.md`、`GEMINI.md`、`.claude/settings.json` 沒有重新產生。

- **錯誤訊息**：沒有；update_all 回報「已更新並 commit」。
- **重現步驟**：v3.21.0／v3.21.1 用 update_all 更新 6 個專案 → 沒有一個專案的 `.claude/settings.json` 有框架 deny 清單（video、junior、wk13 連檔案都沒有），`GEMINI.md` 也沒有 RULE-CORE-017；在專案裡手動執行 `agentctl sync` 才補上。
- **影響範圍**：所有用 update_all（含總控台與 MCP 的更新）更新的專案，從有這段 sync 起，入口檔、deny 清單、hooks、目錄樹都停在建立專案或專案自己最後一次 `sync` 時的樣子。專案自己執行 `agentctl update` 不受影響。

## 2. 根本原因

update_all 執行的是**母版**的 `.agents/bin/update_framework.py --from <母版> --project <專案>`。它最後用 `FW / "bin" / "sync_agent_adapters.py"`（和 `update_tree.py`）重新產生入口檔；`FW` 是母版的 `.agents`。這兩支腳本自己判斷專案根目錄：`FW/project.toml` 存在就用 `FW.parent`，也就是母版，`cwd` 與 `--project` 都不影響。所以每次都在母版上重跑 sync，專案沒被碰到；結束碼與錯誤輸出也被忽略（只印 `🧹` 開頭的行），沒人發現。

## 3. 修正或規避方式

`update_framework.py` 改成執行專案自己的 `scripts/agentctl.py sync`（`cwd` 是專案），由專案的 agentctl 找到專案的框架（vendored 或 external 快取）並設定 `AGENTCTL_PROJECT_ROOT`；失敗時印出警告（`update.sync_failed`）並記 log，不再默默忽略；輸出中 `🧹`、`🛡️`、`⚠️` 開頭的行照印。

已更新過的專案：母版發下一版後再跑一次 update_all 就會補上。

## 4. 防回歸

`tests/test_update_all_sync.py::test_update_regenerates_the_projects_agent_files`：專案拿掉 deny、`GEMINI.md` 改成舊內容後跑 update_all → deny 與 RULE-CORE-017 回來、專案全部提交、母版沒有被改動。

## 相關文件

- [ISSUE-053](053-new-core-rules-never-reach-projects.md)
- [SPEC-019](../specs/019-prompt-injection-defenses.md)
