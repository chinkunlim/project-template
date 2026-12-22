# ISSUE-046：交易檢查把 unit of work 自己的 commit()／rollback() 當成違規

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-23
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

code-review-guard [Transaction] flagged a repository's own commit()/rollback() methods (unit of work) in gemini-notebook-study-studio as commits outside session_scope()

- **錯誤訊息**：`[Transaction] \`commit\` 直接呼叫 self.session.commit()；改用 \`with session_scope() as session:\``
- **重現步驟**：repository 類別有 `def commit(self): self.session.commit()`，執行 code-review-guard。
- **影響範圍**：用 unit of work 模式的專案（gemini-notebook-study-studio 有 4 個）；v3.15.0 起的 R-16 檢查。

## 2. 根本原因

`guard_web.transaction_issues()` 只排除名為 `session_scope` 的函式。名為 `commit`／`rollback` 的方法本身就是交易邊界（呼叫端決定何時提交），卻被當成散落的 commit。

## 3. 修正或規避方式

交易邊界函式改成 `session_scope`、`commit`、`rollback` 三個名稱都排除；其他方法裡直接 commit 仍會被找出。

## 4. 防回歸

tests/test_spec011.py::EfficiencyTest.test_transaction_path_and_log_checks
