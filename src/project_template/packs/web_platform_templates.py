"""Front-end templates that work under a strict Content-Security-Policy (SPEC-003 R5.4, R5.5, R5.7).

Purpose:
    The web page may only run its own files (`script-src 'self'`, `style-src 'self'`), so it has no
    inline scripts, inline styles or `on*=` attributes. These templates show the replacements:
    `data-on-*` action dispatch, `data-style` applied through CSSOM, safe rendering of untrusted
    text, shared state views, file and folder pickers, server-side preferences and a first-use
    screen. `__NAME__` and `__PREFS__` are replaced when the project is created.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

INDEX_HTML = """<!DOCTYPE html>
<!--
  __NAME__ — web front end entry page. Strict CSP: no inline <script>, no style="", no on*="" handlers.
  Buttons and forms declare actions with data-on-click / data-on-submit (dom.js); #welcome is the first-use screen.
-->
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>__NAME__</title>
  <link rel="stylesheet" href="styles.css" />
  <script type="module" src="app.js"></script>
</head>
<body data-prefs="__PREFS__">
  <a class="skip-link" href="#main">跳到主要內容</a>
  <header class="site-header">
    <h1>__NAME__</h1>
  </header>
  <main id="main">
    <section id="welcome" class="first-use" hidden aria-labelledby="welcome-title">
      <h2 id="welcome-title">歡迎使用 __NAME__</h2>
      <p>第一次使用：按「重新載入」看看資料。這段說明之後不會再出現。</p>
      <button type="button" data-on-click="dismissWelcome">知道了</button>
    </section>
    <section id="app" aria-live="polite"></section>
    <button type="button" data-on-click="reload">重新載入</button>
  </main>
</body>
</html>
"""

APP_JS = """// @ts-check
/**
 * @file Page logic: load data, render the four UI states, run the actions declared with data-on-*.
 */
import { applyDataStyles, bindActions, show } from "./dom.js";
import { createLogger } from "./logger.js";
import { getPreference, setPreference } from "./prefs.js";
import { renderState } from "./states.js";

const logger = createLogger("app");
const container = document.getElementById("app");
const welcome = document.getElementById("welcome");

/**
 * Load data and render it (replace the sample items with apiJson() calls to your API).
 * @returns {Promise<void>}
 */
async function load() {
  renderState(container, "loading");
  try {
    const items = ["範例資料 A", "範例資料 B"];
    renderState(container, items.length ? "data" : "empty", { items });
    logger.info(`loaded items=${items.length}`);
  } catch (error) {
    logger.error("load failed", error);
    renderState(container, "error", { error });
  }
}

/**
 * Show the first-use screen until the user dismisses it once.
 * @returns {Promise<void>}
 */
async function showFirstUse() {
  show(welcome, !(await getPreference("welcomeSeen", false)));
}

/**
 * Hide the first-use screen for good.
 * @returns {Promise<void>}
 */
async function dismissWelcome() {
  await setPreference("welcomeSeen", true);
  show(welcome, false);
}

bindActions({ reload: load, dismissWelcome });
applyDataStyles(document);
showFirstUse();
load();
"""

DOM_JS = """// @ts-check
/**
 * @file DOM helpers that work under a strict CSP (no inline handlers, scripts or style attributes).
 *
 *   <button data-on-click="reload">        -> handlers.reload(event, element)
 *   <form data-on-submit="save">           -> handlers.save(event, element), default submit prevented
 *   <div data-style="--bar-width: 40%">    -> set through CSSOM, which `style-src 'self'` allows
 * Never use alert(), confirm() or prompt(): show a <dialog> or an inline message instead.
 */
import { createLogger } from "./logger.js";

const logger = createLogger("dom");
const EVENTS = ["click", "submit", "change", "input"];

/**
 * Route data-on-<event> attributes to handler functions (one listener per event type).
 * @param {Record<string, (event: Event, element: HTMLElement) => unknown>} handlers Action name -> function.
 * @returns {void}
 */
export function bindActions(handlers) {
  for (const type of EVENTS) {
    const key = `on${type[0].toUpperCase()}${type.slice(1)}`;
    document.addEventListener(type, (event) => {
      const target = event.target instanceof Element ? event.target.closest(`[data-on-${type}]`) : null;
      if (!(target instanceof HTMLElement)) return;
      const name = target.dataset[key] || "";
      const handler = handlers[name];
      if (!handler) {
        logger.warn(`no handler for data-on-${type}="${name}"`);
        return;
      }
      if (type === "submit") event.preventDefault();
      handler(event, target);
    });
  }
}

/**
 * Apply every data-style="prop: value; ..." below `root` through element.style.
 * @param {ParentNode} root Where to look.
 * @returns {void}
 */
export function applyDataStyles(root) {
  for (const element of root.querySelectorAll("[data-style]")) {
    if (!(element instanceof HTMLElement)) continue;
    for (const rule of (element.dataset.style || "").split(";")) {
      const [prop, ...value] = rule.split(":");
      if (prop && value.length) element.style.setProperty(prop.trim(), value.join(":").trim());
    }
  }
}

/**
 * Show or hide an element with the hidden attribute.
 * @param {HTMLElement|null} element Element to toggle.
 * @param {boolean} visible True to show it.
 * @returns {void}
 */
export function show(element, visible) {
  if (element) element.hidden = !visible;
}
"""

SAFE_JS = r"""// @ts-check
/**
 * @file Show untrusted content safely: text never becomes HTML, links are http(s) only, HTML goes in a sandbox.
 */

const ENTITIES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

/**
 * Escape text for the rare case it must be put into HTML (prefer element.textContent).
 * @param {unknown} value Any value.
 * @returns {string} HTML-escaped text.
 */
export function escHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ENTITIES[/** @type {keyof typeof ENTITIES} */ (c)]);
}

/**
 * Allow only http(s) and same-site links (blocks javascript:, data: and other schemes).
 * @param {unknown} value URL from data or user input.
 * @returns {string} The absolute URL, or "#" when it is not safe.
 */
export function safeHttpUrl(value) {
  try {
    const url = new URL(String(value), window.location.origin);
    return url.protocol === "http:" || url.protocol === "https:" ? url.href : "#";
  } catch {
    return "#";
  }
}

/**
 * Render untrusted HTML (e-mail bodies, model output) in a sandboxed iframe without scripts.
 * @param {HTMLElement} container Where to put the frame.
 * @param {string} html Untrusted HTML.
 * @param {string} [title="外部內容"] Accessible name of the frame.
 * @returns {HTMLIFrameElement} The frame.
 */
export function renderUntrusted(container, html, title = "外部內容") {
  const frame = document.createElement("iframe");
  frame.setAttribute("sandbox", "");
  frame.referrerPolicy = "no-referrer";
  frame.title = title;
  frame.className = "untrusted";
  frame.srcdoc = String(html);
  container.replaceChildren(frame);
  return frame;
}
"""

STATES_JS = """// @ts-check
/**
 * @file The four standard UI states (loading, empty, error, data), built with textContent only.
 */

/**
 * Render one UI state into a container.
 * @param {HTMLElement|null} container Region to fill (aria-live="polite").
 * @param {"loading"|"empty"|"error"|"data"} state State to show.
 * @param {{items?: unknown[], error?: {detail?: string, hint?: string, message?: string}}} [payload={}] Data or error.
 * @returns {void}
 */
export function renderState(container, state, payload = {}) {
  if (!container) return;
  container.setAttribute("aria-busy", String(state === "loading"));
  if (state === "data") {
    const list = document.createElement("ul");
    for (const item of payload.items || []) {
      const row = document.createElement("li");
      row.textContent = String(item);
      list.append(row);
    }
    container.replaceChildren(list);
    return;
  }
  const message = document.createElement("p");
  if (state === "error") {
    const error = payload.error || {};
    message.setAttribute("role", "alert");
    message.textContent = `載入失敗：${error.detail || error.message || "請重試"}${error.hint ? `（${error.hint}）` : ""}`;
  } else {
    message.className = "muted";
    message.textContent = state === "loading" ? "載入中…" : "目前沒有資料。";
  }
  container.replaceChildren(message);
}
"""

PICKERS_JS = """// @ts-check
/**
 * @file File and folder pickers: path fields are always chosen, never typed (SPEC-003 R5.7).
 */

/**
 * Open the system chooser through a temporary file input.
 * @param {(input: HTMLInputElement) => void} configure Sets accept / multiple / webkitdirectory.
 * @returns {Promise<File[]>} Chosen files (empty when cancelled).
 */
function choose(configure) {
  return new Promise((resolve) => {
    const input = document.createElement("input");
    input.type = "file";
    configure(input);
    input.addEventListener("change", () => resolve(Array.from(input.files || [])), { once: true });
    input.addEventListener("cancel", () => resolve([]), { once: true });
    input.click();
  });
}

/**
 * Let the user choose files.
 * @param {{accept?: string, multiple?: boolean}} [options={}] File types and whether several are allowed.
 * @returns {Promise<File[]>} Chosen files.
 */
export function pickFiles(options = {}) {
  return choose((input) => {
    input.accept = options.accept || "";
    input.multiple = Boolean(options.multiple);
  });
}

/**
 * Let the user choose a folder (every file inside, with webkitRelativePath).
 * @returns {Promise<File[]>} Files of the folder.
 */
export function pickFolder() {
  return choose((input) => {
    input.webkitdirectory = true;
  });
}
"""

PREFS_JS = """// @ts-check
/**
 * @file Preferences: on the server when the project has a database (every device sees the same),
 * otherwise in this browser's localStorage. <body data-prefs="server|local"> decides.
 */
import { apiFetch } from "./api_client.js";
import { createLogger } from "./logger.js";

const logger = createLogger("prefs");
const PREFS_URL = "/preferences";

/**
 * Whether preferences live on the server.
 * @returns {boolean}
 */
function onServer() {
  return document.body?.dataset.prefs === "server";
}

/**
 * Read one preference.
 * @param {string} key Preference name.
 * @param {unknown} fallback Value when it was never set.
 * @returns {Promise<any>} The value.
 */
export async function getPreference(key, fallback) {
  if (onServer()) {
    try {
      const res = await apiFetch(PREFS_URL);
      if (res.ok) {
        const all = await res.json();
        return key in all ? all[key] : fallback;
      }
    } catch (error) {
      logger.warn("server preferences unavailable", error);
    }
  }
  const raw = window.localStorage.getItem(`pref:${key}`);
  return raw === null ? fallback : JSON.parse(raw);
}

/**
 * Save one preference.
 * @param {string} key Preference name.
 * @param {unknown} value JSON-serialisable value.
 * @returns {Promise<void>}
 */
export async function setPreference(key, value) {
  if (onServer()) {
    const init = { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ value }) };
    await apiFetch(`${PREFS_URL}/${encodeURIComponent(key)}`, init);
    return;
  }
  window.localStorage.setItem(`pref:${key}`, JSON.stringify(value));
}
"""

API_JSON_JS = """
const UNSAFE = new Set(["POST", "PUT", "PATCH", "DELETE"]);

/** Error thrown by apiJson(): the server's {detail, code, hint} plus the HTTP status. */
export class ApiError extends Error {
  /**
   * @param {number} status HTTP status.
   * @param {{detail?: string, code?: string, hint?: string}} body Error body from the API.
   */
  constructor(status, body) {
    super(body.detail || `HTTP ${status}`);
    this.status = status;
    this.code = body.code || "";
    this.detail = body.detail || "";
    this.hint = body.hint || "";
  }
}

/**
 * Call the API and return its JSON; writes get an Idempotency-Key so a retry never runs twice.
 * @param {string} path API path such as "/greetings".
 * @param {RequestInit} [init={}] Fetch options.
 * @returns {Promise<any>} Parsed JSON body.
 */
export async function apiJson(path, init = {}) {
  const method = String(init.method || "GET").toUpperCase();
  const headers = new Headers(init.headers || {});
  if (UNSAFE.has(method) && !headers.has("Idempotency-Key")) headers.set("Idempotency-Key", crypto.randomUUID());
  const res = await apiFetch(path, { ...init, headers });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(res.status, body);
  return body;
}
"""

STYLES_EXTRA = """
/* --- Strict-CSP page helpers, accessibility and dark mode (SPEC-003 R5.4, R5.5) --- */
[hidden] { display: none !important; }

:focus-visible {
  outline: 3px solid var(--color-accent);
  outline-offset: 2px;
}

.skip-link {
  position: absolute;
  left: -999px;
}

.skip-link:focus {
  left: var(--space);
  top: var(--space);
  padding: 0.5rem 1rem;
  background: var(--color-bg);
}

.first-use {
  margin-bottom: var(--space);
  padding: var(--space);
  border-radius: var(--radius);
  background: #e8f1fb;
}

iframe.untrusted {
  width: 100%;
  min-height: 16rem;
  border: 1px solid #d0d7de;
  border-radius: var(--radius);
}

@media (prefers-color-scheme: dark) {
  :root {
    --color-bg: #16181c;
    --color-text: #e6e8eb;
    --color-muted: #a5adb8;
    --color-accent: #4c9be8;
    --color-on-accent: #0b1220;
  }

  .first-use { background: #1f2a38; }
}
"""

WEB_GUIDE = """# Web 前端

純 HTML + CSS + JavaScript（ES modules），不需要建置工具；每個 `.js` 第一行是 `// @ts-check`，編輯器會做型別檢查。

## 嚴格 CSP（SPEC-003 R5.4）

伺服器對每個回應加上 `Content-Security-Policy: script-src 'self'; style-src 'self' …`，所以：

- **不寫** `<script>…</script>`、`style="…"`、`onclick="…"`；動作用 `data-on-click="名稱"`、`data-on-submit="名稱"`（`dom.js` 的 `bindActions`），動態樣式用 `data-style="--寬度: 40%"` 或 CSS class。
- **不用** `alert()`、`confirm()`、`prompt()`：改用 `<dialog>` 或頁面上的訊息（`tests/test_web_rules.py` 會擋）。
- **不可信的內容**（使用者輸入、外部資料、模型輸出）：文字一律 `textContent`；必須放進 HTML 時用 `safe.js` 的 `escHtml`；連結用 `safeHttpUrl`；整段 HTML 用 `renderUntrusted`（沙箱 iframe，不能執行腳本）。
- 瀏覽器端到端測試（`tests/e2e/`）確認 CSP 違規 0、主控台錯誤 0。

## 檔案

- `api_client.js`：`apiFetch`（GET 斷線重試 1 次、寫入不重試、離線橫幅）、`apiJson`（解析 `{detail, code, hint}` 錯誤、寫入自動帶 `Idempotency-Key`）。
- `dom.js`：`bindActions`、`applyDataStyles`、`show`。`states.js`：載入中／沒有資料／錯誤／資料四種狀態。
- `safe.js`：不可信內容的顯示工具。`pickers.js`：檔案與資料夾選擇器（**路徑欄位一律用選的，不讓使用者打字**）。
- `prefs.js`：偏好設定；有資料庫時存在伺服器（每台裝置一樣），否則存在這個瀏覽器。
- `#welcome`：第一次使用的說明，看過一次就不再出現。
- 有 API 時，`uv run python scripts/gen_api_types.py` 從 OpenAPI 產生 `api_types.js`（JSDoc 型別）。
- 快取：伺服器對靜態檔回 `Cache-Control: no-cache`（每次重新驗證），所以不需要合併檔案或在檔名加版本號。

## 無障礙與 RWD 檢查清單

- 每個輸入都有 `<label>`；按鈕文字說明動作；圖片有 `alt`；可以只用鍵盤操作（`:focus-visible` 有外框、「跳到主要內容」連結）。
- 狀態訊息放在 `aria-live="polite"` 的區域；錯誤用 `role="alert"`，並寫原因與下一步。
- 文字和背景對比至少 4.5:1；觸控目標至少 44×44（`@media (pointer: coarse)`）；尊重 `prefers-reduced-motion` 與深色模式。
- 在 375、768、1440 寬度都不需要左右捲動；長字串會換行；表格在小螢幕改成卡片或可捲動容器。
- `scripts/ui_snapshots.py` 一次拍 3 種寬度 × 淺色／深色的截圖到 `DATA_DIR/reports/snapshots/`。

## 本機周邊服務預設關閉

相機、麥克風、定位、USB 等由 `Permissions-Policy` 標頭預設關閉；真的需要時在 `entrypoints/http/security.py` 開放單一項目並寫進 ADR。

本機預覽（只綁 `127.0.0.1`）：

```bash
uv run python -m http.server 8000 --bind 127.0.0.1 -d web
```

然後打開 http://127.0.0.1:8000 （不要用 localhost）。
"""
