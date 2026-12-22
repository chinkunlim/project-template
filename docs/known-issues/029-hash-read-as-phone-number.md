# ISSUE-029：The built-in push scan read a SHA-256 in framework.lock as a Taiwan mobile number

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-22
- **Agent**：`claude-code`
- **任務**：`TASK-020`

## 1. 現象

Pushes from new projects were blocked: '.agents/framework.lock:48 phone 09***' once the file hashes happened to contain 09 followed by eight digits

- **錯誤訊息**：`❌ [PRE-PUSH BLOCKED] 要推送的 commit 含秘密或個資（內建規則（備用））：204b4164  .agents/framework.lock:48  phone  09***`
- **重現步驟**：沒有安裝 gitleaks 的電腦上，`framework.lock` 的某個雜湊值含有 `09` 加 8 位數字時執行 `agentctl commit --push`。
- **影響範圍**：碰巧遇到的專案完全無法推送；平行測試時 3 個推送掃描測試類別失敗才發現。

## 2. 根本原因

.agents/lib/secret_rules.py TW_PHONE_RE only required no digit around the number; inside a hex hash the neighbours are letters (a–f), so 09xxxxxxxx in the middle of a SHA-256 matched. Only the built-in fallback (no gitleaks) was affected; the gitleaks rule uses \b
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

TW_PHONE_RE now refuses letters or digits on either side, so a number inside a longer letters-and-digits run is not a phone（相關程式碼註解加 `Refs: ISSUE-029`）

## 4. 防回歸

tests/test_spec011.py 的 `EfficiencyTest.test_hash_is_not_a_phone_number`
