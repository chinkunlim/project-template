# SPEC-015：api-adapter-scaffold 加上需要登入的網站

- **狀態**：Implemented <!-- Draft | Approved | Implemented | Deprecated -->
- **日期**：2026-12-23
- **相關任務 / ADR**：TASK-026 / ROADMAP R-06（回饋 E5、E13）
- **工作規模**：module（理由：skill 多一種產生模式，產生的程式跨 adapters 與 tests；見 `docs/standards/testing/sdd_bdd_tdd.md` §2）

## 1. 目標

`docs/standards/coding/browser_automation.md` 的 RULE-CODE-090～096 都是人工規則，每個專案接需要登入的網站時要自己重寫一遍，容易漏掉「驗證後才取代登入狀態」「不刪憑證」這類細節。成功的樣子：`scaffold_adapter.py --name <名稱> --with browser` 產生一組照規則寫好、離線測試通過、通過專案 check 的骨架，專案只要填選擇器與讀資料的步驟。

## 2. 使用情境

開發者要從一個需要登入的網站讀資料。執行 `python3 .agents/skills/api-adapter-scaffold/scripts/scaffold_adapter.py --name portal --with browser`，得到 `adapters/browser/portal_session.py`、`portal_selectors.py` 與離線測試；在 config 層決定登入資料夾（`DATA_DIR/browser/portal`）與除錯埠，再由 services 呼叫。

## 3. 需求

> 每條需求一個固定編號 `R1`、`R2`…，不重用；取消的需求標 `[Superseded by ADR-NNN]`，不刪除。

- **R1**：`--with browser` 在 `src/<pkg>/adapters/<category>/`（預設 category `browser`）產生 `<name>_session.py`、`<name>_selectors.py`，在 `tests/` 產生 `test_<name>_session.py`；不加 `--with` 時行為不變。
- **R2**：`chrome_command(profile, chrome)` 回傳一般 Chrome 的啟動參數：獨立的 `--user-data-dir`、固定的 `--remote-debugging-port`，沒有 `--enable-automation`、`--headless` 等自動化參數；登入資料夾建立時權限 700（RULE-CODE-090）。
- **R3**：`login_status(cookies, profile, now)` 依核心登入 cookie 是否存在、未過期、網域符合，回傳 `ready`／`expired`／`missing`（RULE-CODE-092）。
- **R4**：`save_state_verified(state_text, target, verify)` 先寫同資料夾的暫存檔（600），`verify(暫存檔)` 成功才原子取代 `target`；失敗時刪暫存檔、保留原本的 `target`，回傳 False；任何情況都不刪 `target`（RULE-CODE-091）。
- **R5**：`challenge_cleared(checks)` 只有最後連續兩次都不是驗證頁才回 True；`NeedsUserError` 給無人值守時把項目標成待處理（RULE-CODE-093）。
- **R6**：`attach(profile, playwright, timeout_ms=60000)` 只在需要時用 CDP 接上 `http://127.0.0.1:<port>`，有逾時；Playwright 物件由呼叫端傳入，產生的程式不 import Playwright，專案不需要把它列為必要依賴（RULE-CODE-095）。
- **R7**：選擇器集中在 `<name>_selectors.py`（RULE-CODE-095）；產生的測試只用假 cookie、假驗證函式與暫存資料夾，不啟動瀏覽器、不連網（RULE-CODE-096）。
- **R8**：產生的程式通過專案自己的 `agentctl check`（註解、分層、logger、參數與長度上限），adapters 層不讀環境變數。

### 不做 (Out of scope)

- 不繞過機器人檢查、不改瀏覽器指紋、不自動點驗證（規範明文禁止）。
- 不實作頁面內下載（RULE-CODE-094 的 `fetch(..., {credentials: 'include'})` 留在 selectors 檔的註解範例，由專案依網站實作）。
- 不產生設定頁、HTTP、MCP 的登入狀態入口（RULE-CODE-092 的各入口由專案依需要用 `login_status()` 接）。
- 不把 Playwright 加進新專案的必要依賴。

## 4. 介面 / API

```python
@dataclass(frozen=True)
class ChromeProfile:
    profile_dir: Path          # DATA_DIR/browser/<name>（config 層決定）
    debug_port: int            # 固定的本機除錯埠
    domain: str                # 目標網站，例如 "portal.example.com"
    login_cookies: tuple[str, ...]  # 核心登入 cookie 名稱

chrome_command(profile: ChromeProfile, chrome: str) -> list[str]
login_status(cookies: list[dict], profile: ChromeProfile, now: float) -> str   # "ready" | "expired" | "missing"
save_state_verified(state_text: str, target: Path, verify: Callable[[Path], bool]) -> bool
challenge_cleared(checks: list[bool]) -> bool   # True = 這次檢查是驗證頁
attach(profile: ChromeProfile, playwright: Any, timeout_ms: int = 60000) -> Any
class NeedsUserError(RuntimeError)
```

## 5. 驗收標準 (BDD Given / When / Then)

> 每個場景一個固定編號 `S1`、`S2`…（含正常路徑、邊界條件、錯誤處理）。
> 對應的測試在 docstring 標 `@spec SPEC-NNN S1`；狀態改為 Implemented 後，`agentctl check` 會檢查每個場景都有測試。

- **S1（產生檔案）**：
  - **Given** 一個 python 新專案
  - **When** 執行 `scaffold_adapter.py --name portal --with browser`
  - **Then** 產生 session、selectors 與測試三個檔案，產生的測試離線通過，專案的 `agentctl check` 通過
- **S2（驗證後才取代）**：
  - **Given** 已有登入狀態檔
  - **When** 用驗證會失敗的新狀態呼叫 `save_state_verified`
  - **Then** 回傳 False，原檔內容不變，沒有留下暫存檔；驗證成功時原檔被取代且權限 600
- **S3（登入狀態）**：
  - **Given** 核心 cookie 存在且未過期／已過期／不存在或網域不符
  - **When** 呼叫 `login_status`
  - **Then** 分別回 `ready`／`expired`／`missing`
- **S4（啟動參數與驗證頁）**：
  - **Given** 一個 `ChromeProfile`
  - **When** 呼叫 `chrome_command` 與 `challenge_cleared`
  - **Then** 參數有獨立資料夾與除錯埠、沒有自動化參數；驗證頁要連續兩次不是驗證頁才算通過
- **S5（不加 --with）**：
  - **Given** 一個 python 新專案
  - **When** 執行不加 `--with` 的 `scaffold_adapter.py --name brave_search`
  - **Then** 和以前一樣只產生 `brave_search_adapter.py`、fixture 與測試

## 6. 未決問題

- 無。
