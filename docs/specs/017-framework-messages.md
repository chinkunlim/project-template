# SPEC-017：框架訊息集中管理（中文／英文）第一階段

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-23
- **相關任務 / ADR**：TASK-028 / ROADMAP R-10
- **工作規模**：module（理由：新增框架共用函式庫與一個設定項目，改到 agentctl、check、commit 三個入口；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

框架訊息直接寫在各個程式裡，約 284 行、44 個檔案，大多是中文，其他團隊或不讀中文的人無法使用。這一階段建立訊息目錄與語系設定，先遷移最常看到的訊息，並加上「寫死的中文訊息只能減少」的上限，讓之後每一批都往下降。成功的樣子：`AGENTCTL_LANG=en`（或 `[project] language = "en"`）時，`agentctl` 的分派錯誤、`check` 的結論、`commit` 的結果都是英文；沒設定時和今天完全一樣。

## 2. 使用情境

其他團隊的開發者在 `.agents/project.toml` 設 `[project] language = "en"`，執行 `agentctl check`，最後一行看到 `✅ All passed (13 checks)`；打錯指令時看到英文錯誤。

## 3. 需求

> 每條需求一個固定編號 `R1`、`R2`…，不重用；取消的需求標 `[Superseded by ADR-NNN]`，不刪除。

- **R1**：`.agents/lib/messages.py` 提供 `t(key, **values)`：依語系取訊息並代入 `{values}`。只用標準函式庫。
- **R2**：語系的決定順序：環境變數 `AGENTCTL_LANG` ＞ 專案 `.agents/project.toml` 的 `[project] language` ＞ `zh-TW`。支援 `zh-TW` 與 `en`；其他值當成 `zh-TW`。
- **R3**：英文沒有的訊息退回中文；不存在的 key 回傳 key 本身並記一筆 warning，不讓指令失敗。
- **R4**：目錄裡每個中文訊息都有英文版本，兩者的 `{placeholder}` 相同（測試檢查）。
- **R5**：第一批遷移：`agentctl` 找不到腳本、未知子指令；`check` 的結論行；`commit` 的成功、被紀錄檢查擋下、自動更新產生檔、推送提醒。預設語系下輸出文字和遷移前相同。
- **R6**：框架（`.agents/bin`、`.agents/lib`、`.agents/skills/*/scripts`）裡含中文的 `print` 行數有上限，只能降低；超過時測試失敗並說明改用 `messages.t()`。
- **R7**：新專案的 `.agents/project.toml` 有 `[project] language = "zh-TW"`（附註解），`project_config` 的預設值也有這一項。

### 不做 (Out of scope)

- 這一階段不遷移其餘約 270 行訊息（ROADMAP 另開項目分批做）。
- 不翻譯規範文件、AGENTS.md、skills 內文與 log（log 仍用英文）。
- 不支援 `zh-TW`、`en` 以外的語系。

## 4. 介面 / API

```python
messages.t("check.summary_ok", count=13)        # "✅ 全部通過（13 項檢查）" / "✅ All passed (13 checks)"
messages.language() -> str                      # "zh-TW" | "en"
messages.CATALOG: dict[str, dict[str, str]]     # {"zh-TW": {...}, "en": {...}}
```

```toml
[project]
language = "zh-TW"   # 框架訊息的語言：zh-TW 或 en（AGENTCTL_LANG 可暫時覆寫）
```

## 5. 驗收標準 (BDD Given / When / Then)

> 每個場景一個固定編號 `S1`、`S2`…（含正常路徑、邊界條件、錯誤處理）。
> 對應的測試在 docstring 標 `@spec SPEC-NNN S1`；狀態改為 Implemented 後，`agentctl check` 會檢查每個場景都有測試。

- **S1（英文）**：
  - **Given** `AGENTCTL_LANG=en`
  - **When** 執行未知的 `agentctl` 子指令，並呼叫 `t("check.summary_ok", count=13)`
  - **Then** 錯誤訊息是英文；結論是 `✅ All passed (13 checks)`
- **S2（預設與設定檔）**：
  - **Given** 沒有環境變數，專案設定 `[project] language = "en"`；以及沒有任何設定的情況
  - **When** 呼叫 `language()` 與 `t()`
  - **Then** 分別得到 `en` 與 `zh-TW`；`zh-TW` 的文字和遷移前相同
- **S3（退回與未知 key）**：
  - **Given** 英文缺少某個訊息、或 key 不存在
  - **When** 呼叫 `t()`
  - **Then** 前者回中文，後者回 key 本身，都不拋例外
- **S4（目錄完整）**：
  - **Given** 訊息目錄
  - **When** 比對兩個語系
  - **Then** 每個 key 兩邊都有，placeholder 相同
- **S5（上限）**：
  - **Given** 框架程式
  - **When** 計算含中文的 `print` 行數
  - **Then** 不超過上限

## 6. 未決問題

- 無。
