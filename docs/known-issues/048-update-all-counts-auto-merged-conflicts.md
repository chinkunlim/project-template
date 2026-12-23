# ISSUE-048：update_all 把已自動合併的衝突仍算成待合併，沒有 commit

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-23
- **Agent**：`-`
- **任務**：`-`

## 1. 現象

gemini-notebook-study-studio 更新到 v3.18.0：update_framework 已三方合併 catalog.json、.graphifyignore 並刪掉 .template，update_all 卻回報「2 個衝突待合併（*.template），未 commit」

- **錯誤訊息**：`gemini-notebook-study-studio: ⚠️ 已更新，2 個衝突待合併（*.template），未 commit`（專案裡其實沒有任何 *.template）
- **重現步驟**：專案改過某個框架檔、母版這次沒改它 → `update_all --apply` → update_framework 自動合併成功並刪掉 .template → update_all 仍依預覽的衝突清單停下，不 commit
- **影響範圍**：改過框架檔的專案（例如 gemini-notebook-study-studio 的 catalog.json、.graphifyignore）每次更新都要手動 commit

## 2. 根本原因

update_all._apply 用更新前預覽的 conflict 清單決定能不能 commit，沒有看 update_framework 自動合併（ADR-012）後實際還剩哪些 *.template
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

套用後只把仍有 <檔案>.template 的衝突算成待合併；全部自動合併時照常 check、commit（相關程式碼註解加 `Refs: ISSUE-048`）

## 4. 防回歸

tests/test_spec013.py::ApplyTest::test_auto_merged_conflicts_are_committed
