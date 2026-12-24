# ISSUE-062：框架沒有 log，且讀到繼承的 DATA_DIR 環境變數

- **狀態**：🟢 已根治 (Resolved)
- **發現日期**：2026-12-24
- **Agent**：`claude-code`
- **任務**：`-`

## 1. 現象

框架 88 個模組的 logger 沒有 handler，guard 擋下的指令等事件不留紀錄；rule_registry.data_dir 優先讀環境變數 DATA_DIR，會拿到 Open WebUI 匯出的 /Users/…/open-webui-data

- **錯誤訊息**：TODO（貼上完整訊息或 log 片段）
- **重現步驟**：TODO
- **影響範圍**：TODO

## 2. 根本原因

- 框架腳本各自 `logging.getLogger(__name__)`，但沒有任何地方設定 handler（框架只用標準函式庫，沒有 `config/logging_setup.py` 可用），INFO 全部丟失，WARNING 只靠 logging 的 lastResort 印到 stderr。
- `.agents/lib/rule_registry.py` 的 `data_dir()` 先讀環境變數 `DATA_DIR`；母版的 config 層（`config/settings.py`）刻意忽略它，因為 Open WebUI 會匯出同名變數。兩邊規則不一致。

## 3. 修正或規避方式

- 新增 `.agents/lib/fw_log.py`：`setup()` 寫到 `DATA_DIR/logs/agentctl.log`（輪替、run id、腳本名稱、遮蔽憑證），警告照舊印到 stderr；`data_dir()` 是框架唯一的 DATA_DIR 讀取點，順序與 `doctor` 相同：`AGENTCTL_DATA_DIR` → 專案 `.env` → 繼承的 `DATA_DIR` 變數 → `.env.example`（專案自己設定時，Open WebUI 的全域變數不會蓋過它）。DATA_DIR 還不存在時只印到 stderr，不替專案建立資料夾（那是 `doctor --fix` 的工作；`doctor --fix` 也改成資料夾已存在時照樣補齊缺少的子資料夾）。
- `.agents/lib/fw_run.py`：`agentctl` 啟動每個框架腳本前先設定 log，腳本本身不用改；`agentctl` 自己執行的指令也設定。
- `rule_registry.data_dir`、`handover.data_dir`、`runs_cmd.data_dir` 改為呼叫 `fw_log.data_dir`（原本三份各自的寫法）。
- 母版自己的 `config/logging_setup.py` 也加上 `RedactFilter`。

## 4. 防回歸

`tests/test_fw_log.py` 的 `RedactTest`、`DataDirTest`、`GuardEventLoggedTest`。
