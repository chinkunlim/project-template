# ISSUE-019：補建舊版本的 GitHub Release 會搶走 Latest 標記

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-16
- **Agent**：`claude-code`
- **任務**：—

## 1. 現象

先建立 v3.9.1 的 Release，再依序補建 v3.8.0、v3.8.1、v3.9.0。最後建立的 v3.9.0 被 GitHub 標成 Latest，比較舊的版本顯示成最新版。當下以 `gh release edit v3.9.1 --latest` 把標記移回 v3.9.1。

## 2. 根本原因

`.agents/bin/release_tag.py` 呼叫 `gh release create` 時沒有指定 `--latest`。GitHub 預設把新發布的 Release 當成 Latest，不比較版號，所以只要補建舊版本就會發生。

## 3. 修正或規避方式

- 新增 `latest_flag(tag, tags)`：只有建立的版本是所有 `vX.Y.Z` 標籤中最高的，才傳 `--latest`，否則傳 `--latest=false`，並提示「不會標成 Latest」。
- 版號用數字比較（`v3.10.0` 高於 `v3.9.1`），`-rc` 等預發布標籤不參與比較。

## 4. 防回歸

- **測試**：`tests/test_release_fixes.py::ReleaseLatestTest`
- **檔案**：`.agents/bin/release_tag.py`
