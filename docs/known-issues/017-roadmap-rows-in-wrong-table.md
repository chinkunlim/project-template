# ISSUE-017：ROADMAP 新增的需求列放進了「待辦（#NN）」表

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-15
- **Agent**：`claude-code`
- **任務**：`TASK-012`

## 1. 現象

母版 `docs/ROADMAP.md` 的 R-03～R-06 出現在「待辦（#NN）」表格裡：那張表的表頭只有 5 欄，這些列卻有 6 欄（多了「類別」），表格錯位。

## 2. 根本原因

`.agents/lib/roadmap.py` 的 `append()` 把新列插在「整份檔案的最後一列表格」之後；ROADMAP 有兩張表，最後一張是「待辦（#NN）」，所以需求 `R-NN` 都被放錯表。

## 3. 修正或規避方式

`append()` 改插在第一張表（需求 `R-NN`，6 欄）的最後一列之後；母版 ROADMAP 已把 R-03～R-07 移回需求表。其他專案的 ROADMAP 若有同樣錯位，手動把 `R-NN` 列移到第一張表即可（內容不變）。

## 4. 防回歸

- **測試**：`tests/test_release_fixes.py::RoadmapTableTest`
- **檔案**：`.agents/lib/roadmap.py`、`docs/ROADMAP.md`
- 規格：[SPEC-005](../specs/005-shared-io-and-run-status.md)（實作時發現）
