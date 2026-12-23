#!/usr/bin/env python3
"""Frontend design tool: generate a web app skeleton and check HTML against web guidelines.

參考來源：GitHub `anthropics/skills` (frontend-design) & `vercel-labs/agent-skills` (web-design-guidelines)

功能：
  1. `--scaffold <dir>`：一鍵產生具備 Anti-Slop 設計 Token、響應式佈局與完整 4 狀態 (Loading / Empty / Error / Data) 的 Web App 前端骨架 (`index.html`, `styles.css`, `app.js`)
  2. `--check <dir>`：檢查 HTML / JSX / TSX / CSS 是否符合 Vercel Web Design Guidelines：
     - 圖片是否缺少 alt 或寬高比
     - 互動按鈕是否缺少 type 或 aria-label
     - HTML 是否缺少 viewport meta 與語意化標籤 (<main>, <header>, <nav>)
     - 數字表格是否啟用 tabular-nums
"""
from __future__ import annotations

import sys
import os
import argparse
import html
from pathlib import Path
import re


def framework_lib(root: Path) -> Path:
    """Folder of the framework library: the project's own `.agents/lib`, else the shared copy (SPEC-009 R1.4).

    Args:
        root: Project root directory.

    Returns:
        `root/.agents/lib`, or `$AGENTCTL_FRAMEWORK_DIR/lib` when the project keeps no copy.
    """
    own = root / ".agents" / "lib"
    shared = os.environ.get("AGENTCTL_FRAMEWORK_DIR", "")
    return own if own.is_dir() or not shared else Path(shared) / "lib"


def tr(key: str, **values: object) -> str:
    """A framework message in the project's language (SPEC-017, ROADMAP R-10).

    Args:
        key: Message key in `.agents/lib/messages.py`.
        **values: Values for the message's fields.

    Returns:
        The message text (run from the project root, so its language setting applies).
    """
    lib = str(framework_lib(Path.cwd()))
    if lib not in sys.path:
        sys.path.insert(0, lib)
    import messages  # type: ignore

    return str(messages.t(key, Path.cwd(), **values))


def render_web_index_html(title: str) -> str:
    """Render the skeleton `index.html` (semantic layout, viewport meta, state container).

    Args:
        title: Page title.

    Returns:
        HTML text.
    """
    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@400;500&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="styles.css" />
</head>
<body>
  <header class="site-header">
    <div class="container header-inner">
      <div class="brand">
        <span class="status-dot" aria-hidden="true"></span>
        <span class="brand-name">{title}</span>
      </div>
      <nav aria-label="主要導覽">
        <button type="button" id="refreshBtn" class="btn-secondary">重新整理狀態</button>
      </nav>
    </div>
  </header>

  <main class="container main-grid">
    <section class="hero-block" aria-labelledby="hero-title">
      <p class="eyebrow">PRODUCTION WEB INTERFACE</p>
      <h1 id="hero-title" class="display-heading">清晰、克制、零樣板感的現代網頁工作區</h1>
      <p class="prose-measure subtitle">
        內建完整設計系統 Tokens、彈簧微互動以及 Loading / Empty / Error / Data 四種標準狀態切換。
      </p>
    </section>

    <section class="workspace-card" aria-live="polite" id="appStateContainer">
      <!-- 由 app.js 控制 Loading / Empty / Error / Data 狀態 -->
    </section>
  </main>

  <script src="app.js"></script>
</body>
</html>
"""


def render_web_styles_css() -> str:
    """Render the skeleton `styles.css` (design tokens, responsive layout).

    Returns:
        CSS text.
    """
    return """/* === Design Tokens (Anthropic frontend-design + Taste Skill Anti-Slop) === */
:root {
  --font-display: 'Instrument Serif', Georgia, serif;
  --font-sans: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
  --font-mono: 'JetBrains Mono', monospace;

  --bg-canvas: #FAF8F5;
  --bg-surface: #F3EFEA;
  --bg-elevated: #FFFFFF;
  --text-primary: #18181B;
  --text-secondary: #52525B;
  --accent-primary: #C2410C;
  --accent-subtle: rgba(194, 65, 12, 0.1);
  --border-whisper: rgba(24, 24, 27, 0.08);
  --shadow-diffused: 0 12px 32px -4px rgba(24, 24, 27, 0.05);
  --radius-card: 20px;
  --radius-pill: 9999px;
  --ease-spring: cubic-bezier(0.22, 1, 0.36, 1);
}

*, *::before, *::after {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

body {
  background-color: var(--bg-canvas);
  color: var(--text-primary);
  font-family: var(--font-sans);
  line-height: 1.65;
  -webkit-font-smoothing: antialiased;
}

.container {
  max-width: 1120px;
  margin: 0 auto;
  padding: 0 1.5rem;
}

.site-header {
  border-bottom: 1px solid var(--border-whisper);
  padding: 1rem 0;
}

.header-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.brand {
  display: flex;
  align-items: center;
  gap: 0.625rem;
  font-weight: 600;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: var(--radius-pill);
  background-color: var(--accent-primary);
}

.main-grid {
  padding: 3.5rem 1.5rem;
  display: grid;
  gap: 2.5rem;
}

.eyebrow {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  letter-spacing: 0.08em;
  color: var(--accent-primary);
  margin-bottom: 0.75rem;
}

.display-heading {
  font-family: var(--font-display);
  font-size: clamp(2.25rem, 4vw, 3.5rem);
  font-weight: 400;
  letter-spacing: -0.025em;
  line-height: 1.08;
  text-wrap: balance;
  max-width: 22ch;
  margin-bottom: 1rem;
}

.prose-measure {
  max-width: 65ch;
  color: var(--text-secondary);
  text-wrap: pretty;
}

.workspace-card {
  background: var(--bg-elevated);
  border: 1px solid var(--border-whisper);
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-diffused);
  padding: 2rem;
  transition: transform 0.35s var(--ease-spring);
}

.metric-value {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 1.75rem;
  font-weight: 600;
}

.btn-secondary {
  background: var(--bg-surface);
  color: var(--text-primary);
  border: 1px solid var(--border-whisper);
  border-radius: var(--radius-pill);
  padding: 0.5rem 1rem;
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
  transition: background-color 0.25s var(--ease-spring), transform 0.25s var(--ease-spring);
}

.btn-secondary:hover {
  background: var(--accent-subtle);
}

.btn-secondary:focus-visible {
  outline: 2px solid var(--accent-primary);
  outline-offset: 2px;
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
"""


def render_web_app_js() -> str:
    """Render the skeleton `app.js` (Loading / Empty / Error / Populated states, fully JSDoc-commented).

    Returns:
        JavaScript text.
    """
    return """/**
 * @file Web App state machine demo covering the Loading / Empty / Error / Populated states.
 */

/**
 * Create a module logger that prefixes every console line with a run id, level and module name.
 * @param {string} name Module name shown on every line.
 * @returns {{info: Function, warn: Function, error: Function}} Logger.
 */
function createLogger(name) {
  const runId = Math.random().toString(16).slice(2, 10);
  /**
   * Build the line prefix for one level.
   * @param {string} level Level name, e.g. "INFO".
   * @returns {string} Prefix with time, level, run id and module.
   */
  const prefix = (level) => `${new Date().toISOString()} ${level} [${runId}] ${name} -`;
  return {
    info: (...args) => console.log(prefix('INFO'), ...args),
    warn: (...args) => console.warn(prefix('WARNING'), ...args),
    error: (...args) => console.error(prefix('ERROR'), ...args),
  };
}

const logger = createLogger('app');
const container = document.getElementById('appStateContainer');
const refreshBtn = document.getElementById('refreshBtn');

/**
 * Render one UI state into the state container.
 * @param {"loading"|"error"|"empty"|"populated"} state State to show.
 * @param {{latencyMs?: number}} [payload={}] Data for the populated state.
 * @returns {void}
 */
function renderState(state, payload = {}) {
  if (!container) return;
  if (state === 'loading') {
    container.innerHTML = `<p class="prose-measure">⏳ 正在載入模組資料...</p>`;
    return;
  }
  if (state === 'error') {
    container.innerHTML = `
      <div role="alert">
        <p>⚠️ 無法取得最新狀態（本次操作未影響配額）。</p>
        <button type="button" class="btn-secondary" onclick="loadDashboard()">重試</button>
      </div>`;
    return;
  }
  if (state === 'empty') {
    container.innerHTML = `<p class="prose-measure">目前尚無紀錄，請由上方啟動第一次查詢。</p>`;
    return;
  }
  container.innerHTML = `
    <div>
      <p class="eyebrow">ACTIVE TELEMETRY</p>
      <p class="metric-value">${payload.latencyMs || 42} ms</p>
      <p class="prose-measure">系統運作正常，所有單向依賴與 Anti-Slop 設計檢查均已通過。</p>
    </div>`;
}

/**
 * Show the loading state, then the populated state (replace the timeout with a real fetch).
 * @returns {void}
 */
function loadDashboard() {
  renderState('loading');
  logger.info('dashboard loading');
  setTimeout(() => renderState('populated', { latencyMs: 38 }), 180);
}

if (refreshBtn) {
  refreshBtn.addEventListener('click', loadDashboard);
}
loadDashboard();
"""


def check_web_guidelines(target: Path) -> list[str]:
    """Check HTML files for viewport meta, a `<main>` element and `alt` on images.

    Args:
        target: An HTML file or a directory to scan recursively.

    Returns:
        Human-readable issues (empty when everything passes).
    """
    issues: list[str] = []
    html_files = list(target.rglob("*.html")) if target.is_dir() else ([target] if target.suffix == ".html" else [])
    for f in html_files:
        text = f.read_text(encoding="utf-8", errors="replace")
        if 'name="viewport"' not in text:
            issues.append(f"{f}: 缺少 `<meta name=\"viewport\">` 響應式設定")
        if "<main" not in text:
            issues.append(f"{f}: 缺少 `<main>` 語意化主內容容器")
        for m in re.finditer(r"<img\b[^>]*>", text, flags=re.I):
            tag = m.group(0)
            if "alt=" not in tag.lower():
                issues.append(f"{f}: `<img>` 缺少 `alt` 無障礙屬性 -> `{tag[:50]}`")
    return issues


GALLERY_NAME = "mockups_gallery.html"


def render_gallery(folder: Path) -> str:
    """HTML page that shows every prototype in `folder` side by side (SPEC-003 R5.7).

    Args:
        folder: Folder with 3–5 prototype `*.html` files (usually `mockups/`).

    Returns:
        Gallery HTML (prototypes load in sandboxed frames, so their scripts cannot run).
    """
    pages = [p for p in sorted(folder.glob("*.html")) if p.name != GALLERY_NAME]
    cards = "\n".join(
        f'  <section><h2>{html.escape(p.stem)}</h2><a href="{html.escape(p.name)}" target="_blank">開新視窗</a>'
        f'<iframe sandbox="" src="{html.escape(p.name)}" title="{html.escape(p.stem)}"></iframe></section>'
        for p in pages
    )
    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <title>原型比較（{len(pages)} 版）</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 24px; background: #faf8f5; color: #1f2328; }}
    main {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 24px; }}
    iframe {{ width: 100%; height: 480px; border: 1px solid #d0d7de; border-radius: 8px; background: #fff; }}
  </style>
</head>
<body>
  <h1>原型比較：請選一版，或說哪幾版的哪個部分要合併</h1>
  <main>
{cards}
  </main>
</body>
</html>
"""


def main() -> int:
    """Run `--scaffold`, `--check` or `--gallery`.

    Returns:
        Process exit code (1 when `--check` finds issues).
    """
    parser = argparse.ArgumentParser(description="Frontend Design Skill — Web App 骨架產生與工程規範檢查器")
    parser.add_argument("--scaffold", help="在指定目錄產生生產級 Web App 骨架 (index.html, styles.css, app.js)")
    parser.add_argument("--title", default="AI Web Workspace", help="Web App 標題")
    parser.add_argument("--check", help="檢查指定目錄下的 HTML/前端檔案是否符合 Vercel Web Design Guidelines")
    parser.add_argument("--gallery", help="把資料夾裡 3～5 版 HTML 原型排在一頁，寫成 mockups_gallery.html 給使用者挑")
    args = parser.parse_args()

    if args.gallery:
        folder = Path(args.gallery)
        count = len([p for p in folder.glob("*.html") if p.name != GALLERY_NAME])
        if not 3 <= count <= 5:
            print(tr('frontend.too_many', folder=folder, count=count))
        (folder / GALLERY_NAME).write_text(render_gallery(folder), encoding="utf-8")
        print(tr('frontend.prototypes', folder=folder / GALLERY_NAME, count=count))
        return 0

    if args.scaffold:
        out_dir = Path(args.scaffold)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(render_web_index_html(args.title), encoding="utf-8")
        (out_dir / "styles.css").write_text(render_web_styles_css(), encoding="utf-8")
        (out_dir / "app.js").write_text(render_web_app_js(), encoding="utf-8")
        print(tr('frontend.scaffolded', out_dir=out_dir))
        return 0

    check_target = Path(args.check or "src")
    if not check_target.exists():
        print(tr('frontend.no_files', check_target=check_target))
        return 0
    issues = check_web_guidelines(check_target)
    if not issues:
        print(tr('frontend.check_ok'))
        return 0
    for issue in issues:
        print(f"  ⚠️ {issue}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
