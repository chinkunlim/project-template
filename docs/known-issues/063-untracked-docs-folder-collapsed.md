# ISSUE-063：update_all 與總控台把只有對話自動存檔的專案判成「有其他修改」：docs/ 底下全是未追蹤檔時 git sta

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

update_all 與總控台把只有對話自動存檔的專案判成「有其他修改」：docs/ 底下全是未追蹤檔時 git status 只回報 docs/，不是 docs/history/…

- **錯誤訊息**：`tests/test_spec022.py` 的 `test_lag_stuck_ci_and_order`：`AssertionError: 'changes' != 'autosave'`
- **重現步驟**：新的 git repo，只建立未追蹤的 `docs/history/x.md`，執行 `git status --porcelain` → 只看到 `?? docs/`
- **影響範圍**：v3.24.0 的 ISSUE-059 修正（update_all 先提交自動存檔）在 `docs/` 沒有任何已追蹤檔的專案不會觸發；總控台的「卡住」欄位也會誤判

## 2. 根本原因

src/project_template/services/fleet_select.py 的 dirty_paths 用 --untracked-files=normal，git 會把整個未追蹤資料夾縮成一行
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

改用 --untracked-files=all 逐檔列出（相關程式碼註解加 `Refs: ISSUE-063`）

## 4. 防回歸

`tests/test_spec022.py` 的 `FleetHealthTest`（`test_lag_stuck_ci_and_order`：新的 git repo 裡只有 `docs/history/x.md` 未追蹤時判成 `autosave`）。
