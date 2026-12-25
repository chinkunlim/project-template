# ISSUE-067：多份 redact 規則不一致，漏遮 AWS key、Bearer、網址帳密與 email

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-25
- **Agent**：`claude-code`
- **任務**：第四次深度檢查（PLAN-019 P0）

## 1. 現象

用 7 種樣本（GitHub token、AWS key、Anthropic key、`password=…`、`Authorization: Bearer …`、`https://user:pass@host`、email）測試各份 `redact()`：

- **錯誤訊息**：無（樣本原文留在輸出裡）
- **重現步驟**：`run_status.redact("key AKIA…")` 原樣回傳；四份都原樣回傳 `https://user:pass@host/x`；只有 transcripts 遮 email。產生的 Python 專案的 `logging_setup.redact` 連 GitHub token 都不遮（只處理網址參數與 Bearer）。
- **影響範圍**：框架 log、母版的執行紀錄（runs.db）、每個新產生的 Python 專案的 log；秘密或個資可能寫進 `DATA_DIR/logs/`。

## 2. 根本原因

`.agents/lib/fw_log.py`、`.agents/lib/transcripts.py`、`src/project_template/adapters/storage/run_status.py`、`src/project_template/config/logging_setup.py` 與產生專案用的 `src/project_template/packs/python_config_templates.py` 各自寫了一份正規式，加新格式時沒有同步；沒有一個測試同時檢查所有複本。

## 3. 修正或規避方式

- 新增 `.agents/lib/redaction.py`（Refs: ISSUE-067）：token 格式取自 `project_config.SECRET_PATTERNS`（秘密掃描用的同一份清單），另加 Bearer、`key=value`、網址帳密與 email。
- 框架的 `fw_log`、`transcripts` 與母版的 `config/logging_setup` 改呼叫它（transcripts 用 `[REDACTED]`／`[EMAIL]` 標記）。
- 會複製進每個專案的檔案必須自給自足：`adapters/storage/run_status.py`（另外遮 32 字元以上的長 token）與產生 `logging_setup` 用的 `python_config_templates` 寫入同樣的規則，測試確認產生出來的兩份也遮得掉 7 種樣本。

## 4. 防回歸

`tests/test_issue067.py`：`RedactTest`（`test_shared_and_framework_copies`、`test_template_copies`、`test_generated_project_copy`）
