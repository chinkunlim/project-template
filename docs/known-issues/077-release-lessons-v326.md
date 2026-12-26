# ISSUE-077：The v3.26 release took manual steps and left v3.26.0 out of the notes

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-26
- **Agent**：`-`
- **任務**：`-`

## 1. 現象

CI took 35 minutes, release ship stopped before CI finished, the v3.26.1 Release notes left out v3.26.0, issue new left the code column TODO without saying so, the kickoff message cited SPEC-023 and ADR-024 in child projects, and commit refused a plain message

- **錯誤訊息**：`⚠️ v3.26.1 已推送；CI 狀態還在執行`（rc=3）；Release 說明只有 v3.26.1 的 3 個 commit
- **重現步驟**：發一版：CI 超過 15 分鐘時 `release ship` 停在推送後；`issue new` 不給路徑時索引寫 TODO
- **影響範圍**：母版發版流程與子專案的 kickoff 訊息、commit 指令

## 2. 根本原因

Every CI run measured coverage with child processes; release push waited 15 minutes; release notes took one CHANGELOG section; issue new only guessed code paths from the text
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

Coverage on one CI run; test --coverage runs it locally like CI; releases wait 30 minutes; notes add unpublished versions; issue new warns and takes --code; the kickoff message cites RULE-CORE-016; commit takes a plain message（相關程式碼註解加 `Refs: ISSUE-077`）

## 4. 防回歸

tests/test_issue077.py::ReleaseLessonsTest::test_notes_include_unpublished_versions
