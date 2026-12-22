# ISSUE-024：The closeout graphify test emptied HOME, so uv run tried to download Python and the test needed the network

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`-`（建立時沒有任務卡；新增此檔的 commit：d1739f7）

## 1. 現象

發 v3.11.0 時 `release prepare` 在乾淨 checkout 跑完整測試，只有這個測試失敗；之前幾次完整測試都通過。

- **錯誤訊息**：`error: Request failed after 3 retries in 292.6s` … `Failed to download https://github.com/astral-sh/python-build-standalone/…/cpython-3.11.17…` … `operation timed out`，接著 `❌ 測試未通過，已中止收尾。`
- **重現步驟**：網路不穩或離線時執行 `tests.test_tier1_tier2.Tier1FrameworkFixesTest.test_closeout_refreshes_graphify_synchronously`。
- **影響範圍**：完整測試依賴網路，發版會被和程式無關的原因擋下；違反「測試一律離線」的規則。

## 2. 根本原因

`tests/test_tier1_tier2.py` 的 `test_closeout_refreshes_graphify_synchronously` 為了隔離全域 graphify，把 `HOME` 設成空資料夾後執行 `agentctl closeout`。收尾會跑專案的測試指令 `uv run python -m unittest …`；uv 的受管理 Python 放在 `~/.local/share/uv/python`，`HOME` 改掉後找不到，又因 `python-preference = "only-managed"` 改成上網下載。之前通過是因為下載成功（有網路）。

## 3. 修正或規避方式

這個測試把專案的測試指令改成目前的 Python 直譯器（和其他工作流程測試一樣），不經過 uv，並斷言替換成功。

## 4. 防回歸

`tests/test_tier1_tier2.py` 的 `Tier1FrameworkFixesTest.test_closeout_refreshes_graphify_synchronously`：斷言專案的測試指令已換成目前的直譯器（沒有 `uv run`），測試不再需要網路。之後母版測試另以 `UV_OFFLINE=1` 讓子程序離線（SPEC-010 R17）。

## 相關文件

- [SPEC-010](../specs/010-rules-at-the-right-moment.md)
