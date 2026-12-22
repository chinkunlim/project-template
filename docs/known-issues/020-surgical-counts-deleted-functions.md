# ISSUE-020：Surgical comment check counts the docstring of a function deleted as a whole

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-017`

## 1. 現象

SPEC-008 刪除了兩個已經沒有用的函式（`agent_task._git_info`、`scan_compliance.board_freshness_issues`），母版的 `agentctl check` 在嚴格模式（`warnings_fail = true`）下不通過。

- **錯誤訊息**：`⚠️ [IMPORTANT] (git diff):L1 ➔ [Surgical] 本次修改刪除了 12 行既有註解；除非是自己剛寫的，否則不要刪除既有註解。 [RULE-CODE-013]`
- **重現步驟**：刪除一個有 docstring 的 Python 函式（整個函式），執行 `agentctl check`。
- **影響範圍**：Agent 刪除死碼時被擋下，只能保留沒用的程式或繞過檢查；嚴格模式（SPEC-007 R1.2）讓這個誤報從提醒變成不通過。

## 2. 根本原因

`.agents/skills/code-review-guard/scripts/review_guard.py` 的 `_diff_comment_lines()` 把 diff 裡每一行被刪除的註解與 docstring 都算成「刪除既有註解」，不分辨註解所屬的程式是否也一起刪除。RULE-CODE-013 的本意是「程式留著、註解被刪」，整個函式刪除時註解隨程式消失是正常的。同一個函式也把「改寫註解以符合新的行為」（RULE-CORE-001 要求註解正確）算成刪除：同一個 hunk 裡刪一行、加一行不同文字的註解，被當成少了一行。

## 3. 修正或規避方式

`_diff_comment_lines()` 在 Python 檔案中遇到被刪除的 `def`／`class` 行時，記下它的縮排；緊接著被刪除、縮排更深（或空白）的行屬於同一個區塊，不計入。遇到非刪除行或縮排回到同層就結束。同一個 hunk 裡被刪的註解，若有同樣數量新增的註解，視為改寫，不算刪除；多刪的仍然計入。程式碼註解標 `ISSUE-020`。

## 4. 防回歸

`tests/test_spec008.py` 的 `SurgicalDeletedFunctionTest.test_deleting_a_whole_function_is_not_counted`（整個函式刪除不計、改寫不計、只刪 docstring 仍計）。
