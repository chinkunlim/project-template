# ISSUE-076：Redaction leaked more secret formats and Taiwanese personal data

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-26
- **Agent**：`-`
- **任務**：`-`

## 1. 現象

AWS secret keys with spaces around =, JWTs, private key bodies, JSON api_key values, cookies, Stripe keys, --password flags, phone and ID numbers were written unmasked

- **錯誤訊息**：redact() 原樣輸出 `aws_secret_access_key = wJalr…`、JWT、PEM 內文等
- **重現步驟**：對每份 redact() 呼叫 tests/test_issue076.py 的 SAMPLES
- **影響範圍**：框架 log、對話紀錄、母版與新專案的 log 和執行紀錄

## 2. 根本原因

Three copies of the rules had drifted (framework, run log, generated logging setup) and none matched quoted keys, flags, key blocks or these token formats
根因在外部（第三方服務、作業系統、套件）時，狀態只能標「已規避」，並寫明外部的哪一部分。

## 3. 修正或規避方式

One product-side rule file config/redaction.py imported by the logging setup and the run log and copied into new projects; the framework copy has the same rules; Taiwanese mobile and checksum-valid ID numbers are masked (user decision P2)（相關程式碼註解加 `Refs: ISSUE-076`）

## 4. 防回歸

tests/test_issue076.py::RedactMoreTest::test_generated_project_copies
