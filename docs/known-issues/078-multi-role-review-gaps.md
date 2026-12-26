# ISSUE-078：Older projects logged secrets unmasked; records, timeouts and update notes from the multi-role review

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-26
- **Agent**：`-`
- **任務**：`-`

## 1. 現象

Five projects made before log masking had no redact in logging_setup.py; 40 saved conversations kept the old masking with no retention; 109 of 114 subprocess calls had no time limit, so gh and git ls-remote could hang; update_all wrote the kickoff message with ADR-024 into project ROADMAPs, breaking their docs links

- **錯誤訊息**：各專案 `logging_setup.py` 的 `def redact` 數量為 0；`update_all` 回報「斷鏈：docs/ROADMAP.md — 引用了不存在的 ADR-024」
- **重現步驟**：在 v3.20 之前建立的專案記錄含 token 的 log；把 v3.26.1 的 kickoff 檢查訊息寫進子專案 ROADMAP 再跑 docs check
- **影響範圍**：既有子專案的 log、本機對話紀錄、框架所有網路呼叫、update_all 寫的 ROADMAP

## 2. 根本原因

logging_setup.py is project-owned so updates never touch it; transcripts were masked once when saved; the git runner and gh calls set no timeout; ROADMAP rows copied check messages verbatim
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

agentctl update places config/redaction.py and agentctl redaction adopt --yes hooks it up after the user confirms; conversations redact and prune --older-than 90 with preview; time limits on git and gh; ROADMAP rows drop record ids the project lacks; RULE-CORE-017 names the Edit guard (user decisions: auto-place plus dialog, re-mask and keep 90 days)（相關程式碼註解加 `Refs: ISSUE-078`）

## 4. 防回歸

tests/test_issue078.py::LogMaskingTest::test_place_then_adopt_masks_log_records
