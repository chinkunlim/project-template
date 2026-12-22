# ISSUE-041：update_all 每次更新都新增一筆相同的 ROADMAP 項目

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-024`

## 1. 現象

updating wk13, chhskel_teacher, literature-parser and ndhu-course-rush from v3.14.1 to v3.14.3 added R-02 with the same findings as the still-open R-01

- **錯誤訊息**：沒有錯誤；四個專案的 ROADMAP 同時有 R-01（update_all v3.14.1，待辦）與 R-02（update_all v3.14.3，待辦），問題內容相同。
- **重現步驟**：專案自己的檢查未通過時跑 `update_all --apply`，不修正、再升一版跑一次。
- **影響範圍**：所有有專案程式問題的專案；每次更新多一筆重複項目，`status --brief` 與 ROADMAP 越來越雜。

## 2. 根本原因

`src/project_template/services/update_all.py` 的 `record_findings` 不看 ROADMAP 現有內容，每次都直接 `agentctl roadmap add`。SPEC-013 只考慮了第一次更新的情境。

## 3. 修正或規避方式

`record_findings` 先用 `open_update_item` 找之前 update_all 加入、還沒結束（待辦／進行中）的項目：問題相同就沿用它，不新增；不同就新增一筆，再用 `roadmap set … 被取代 --note "被 R-NN 取代"` 結束舊的（ROADMAP 項目不刪除）。程式註解有 `Refs: ISSUE-041`。

## 4. 防回歸

tests/test_spec013.py::RecordFindingsTest.test_same_findings_keep_the_open_item
