---
name: frontend-design
description: >-
  Scaffolds and audits production-grade web applications and UI components following
  Anthropic's frontend-design and Vercel's web-design-guidelines (token systems,
  semantic HTML5, responsive breakpoints, keyboard accessibility, and zero layout shift).
  Also enforces visual taste and removes generic "AI slop" (based on Leonxlnx/taste-skill):
  design dials, banned fonts/gradients, and an Anti-Slop auditor with a taste score.
  Activate whenever building, styling or reviewing web apps, dashboards, HTML/CSS/React/Vue UIs, or widgets.
---

# Frontend Design — Web 應用程式工程架構與無障礙規範

> **GitHub 來源基準**：整合自 [`anthropics/skills/frontend-design`](https://github.com/anthropics/skills)、[`vercel-labs/agent-skills/web-design-guidelines`](https://github.com/vercel-labs/agent-skills) 與 [`Leonxlnx/taste-skill`](https://github.com/Leonxlnx/taste-skill)。
> **現代原生標準互補**：底層原生 HTML / CSS / Web API 選型與 Baseline 相容性，請同步遵循 [`docs/standards/web/modern_web_guidance.md`](../../../docs/standards/web/modern_web_guidance.md)（對齊 [`GoogleChrome/modern-web-guidance`](https://github.com/GoogleChrome/modern-web-guidance)）。
> **可執行工具**：[`scripts/frontend_tool.py`](scripts/frontend_tool.py)（骨架、工程與無障礙檢查）、[`scripts/taste_auditor.py`](scripts/taste_auditor.py)（視覺品味與 Anti-Slop 審查）

當專案需要開發 Web-based App、管理後台、資料視覺化儀表板或互動式網頁元件時，啟動本技能確保前端具備**完整設計系統 (Design Tokens)、RWD 響應式佈局、無障礙 (a11y) 與高效能體驗**；視覺品味規則見 §3–§5。

---

## 1. Web App 開發五步工作流 (5-Step Frontend Workflow)

### Step 0：原型關卡（動工前，SPEC-003 R5.7）
寫正式的 HTML/CSS/JS 之前，**先給使用者看得到的版面，使用者選定後才動工**：
1. 使用者有線框圖或截圖：照它做，不另外發揮。
2. 沒有：做 **3～5 版** HTML 原型放在 `mockups/`（每版一個檔案，差異要明顯：版面、資訊層級、操作動線），再產生比較頁：
   `python3 .agents/skills/frontend-design/scripts/frontend_tool.py --gallery mockups/` → `mockups/mockups_gallery.html`。
3. 向使用者說明每版的取捨，請他選一版或指出要合併的部分；**使用者明確選定後**才進入 Step 1。

### Step 1：對焦產品情境與產生設計 Token (`frontend_tool.py --scaffold`)
在寫任何元件前，先確立：
1. **核心任務 (Job-to-be-Done)**：使用者打開這個頁面最常做的第一件事是什麼？核心操作必須在首屏（無須捲動）立即可見。
2. **4–6 個命名色彩與間距 Token**：透過 `frontend_tool.py` 自動生成 `tokens.css` 與基礎響應式骨架，禁止在元件內硬編碼散落的 Hex 色碼。

### Step 2：語意化結構與狀態完整性 (Complete UI States)
任何資料驅動的 Web 介面都**必須實作完整的 4 種狀態**（不可只寫 Happy Path）：
- **Loading State**：骨架屏 (Skeleton shimmer) 或非阻塞式進度指示。
- **Empty State**：具引導性的空白狀態圖示與「建立第一筆資料」行動按鈕 (CTA)。
- **Error State**：友善的錯誤提示與「重試 (Retry)」按鈕（不直接印出原始 JSON 或例外訊息）。
- **Populated State**：正常資料呈現，並處理超長文字截斷 (`truncate` / `line-clamp`) 與數字等寬對齊 (`font-variant-numeric: tabular-nums`)。

### Step 3：Vercel 網頁工程與無障礙準則 (Web Design Guidelines)
- **鍵盤與焦點可及性**：所有互動元素必須使用原生 `<button>` / `<a>`，保留清晰的 `:focus-visible` 輪廓；純圖示按鈕必須加上 `aria-label`。
- **表單與輸入體驗**：`<input>` 必須綁定 `<label>`、具備正確 `type` 與 `autocomplete`；行動裝置字級至少 `16px`（防止 iOS Safari 自動放大畫面）。
- **零版面跳動 (Zero CLS)**：`<img>` 與視覺容器必須設定明確長寬比 (`aspect-ratio` 或 `width`/`height`)。

---

- **工具用法**（`frontend_tool.py` 的參數與輸出）：[`references/tools.md`](references/tools.md)

- **視覺品味與審查**（三大設計旋鈕、四大 Anti-Slop 規定、認知與版面審查、`taste_auditor.py`）：做畫面或審查畫面前讀 [`references/taste_and_review.md`](references/taste_and_review.md)

## 相關規範（需要時才讀）

- 設計或修改網頁介面時：[`docs/standards/web/taste_design.md`](../../../docs/standards/web/taste_design.md)
- 撰寫 HTML／CSS／JS 時：[`docs/standards/web/modern_web_guidance.md`](../../../docs/standards/web/modern_web_guidance.md)
