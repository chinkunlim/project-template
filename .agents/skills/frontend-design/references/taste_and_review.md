# 視覺品味、Anti-Slop、認知與版面審查、品味工具

> 從 `SKILL.md` 移出（SPEC-004 R4.3），內容未改。

## 3. 視覺品味：三大設計旋鈕 (The Three Design Dials)

在動手寫任何前端程式碼前，先利用腳本決定或產生本頁面的三個品味旋鈕（1–10）：

| 旋鈕參數 | 低數值 (1–3) | 中數值 (4–7，預設推薦) | 高數值 (8–10) |
|---|---|---|---|
| **`DESIGN_VARIANCE`** (版面變化度) | 對稱雙欄、經典閱讀流 | 非對稱 Bento Grid、錯落雙欄 | 雜誌級破格排版、大膽留白對比 |
| **`MOTION_INTENSITY`** (動態強度) | 僅 Hover 微回饋 | Spring 彈簧物理過渡 + 進場交錯 | 敘事型捲動視差、流體微互動 |
| **`VISUAL_DENSITY`** (視覺密度) | 藝廊模式（大量呼吸留白） | 現代 SaaS 產品工作區 | 專業高密度儀表板（如 Linear / Bloomberg） |

---

## 4. 四大 Anti-Slop 硬性規定

1. **字體禁令與排版階層 (Typography Rules)**：
   - **禁止無腦使用 `Inter`、`Roboto`、`Arial`、`Open Sans` 作為主視覺字體**。
   - 推薦個性化字體組合：`Geist`、`Satoshi`、`Cabinet Grotesk`、`Outfit`、`Plus Jakarta Sans`、搭配襯線 `Instrument Serif` / `PP Editorial New` 與等寬 `JetBrains Mono`。
   - **標題 (Display)**：字距收緊 (`letter-spacing: -0.025em`)、行高緊湊 (`line-height: 1.1`)，桌面版主標題不超過 2 行。
   - **內文 (Body)**：行高舒適 (`line-height: 1.65`)，單行寬度嚴格限制在 `60ch–70ch` (`max-w-prose`)。
2. **色彩與表面質感 (Surface & Color Calibration)**：
   - **禁止純白 `#FFFFFF` 或純黑 `#000000` 作為大面積畫布底色**：改用帶有微溫/微冷色調的紙感白 (`#FAF8F5`、`#F9FAFB`) 或深炭黑 (`#0A0A0A`、`#111315`)。
   - **禁止俗套的紫藍霓虹漸層 (`from-purple-500 to-blue-500`)**。
   - **單一強調色鎖定 (Single Accent Lock)**：全頁只用 1 個高對比主強調色，搭配微透明細邊框 (`1px solid rgba(0,0,0,0.06)`) 與擴散柔影 (`0 8px 30px rgba(0,0,0,0.04)`)，禁止濫用刺眼的 `shadow-xl` / `shadow-2xl`。
3. **版面與圓角一致性鎖定 (Layout & Shape Lock)**：
   - 禁止連續兩個區塊使用相同的「三欄等寬卡片」結構。
   - 全頁容器圓角系統必須統一（全銳利 `4px`、全溫潤 `16px`、或全膠囊 Bento `28px`），不可混搭。
4. **物理感動態 (Fluid Physics Motion)**：
   - 禁止生硬的 `linear` 過渡；統一使用彈簧曲線 `cubic-bezier(0.22, 1, 0.36, 1)`，且必須支援 `@media (prefers-reduced-motion: reduce)`。

---

## 5. 認知與版面審查（SPEC-003 R5.9，基本版）

做完一個畫面，用兩個角色各看一次：

| 角色 | 檢查 |
|---|---|
| 設計師 | 視覺焦點只有一個；間距一致並落在 8pt 網格（細部 4px）；配色 60-30-10（主色、輔色、強調色）；對齊與留白一致 |
| 心理學家 | 一個畫面的焦點不超過 3 個；沒有製造焦慮的倒數、閃爍或連續警示；動態不干擾閱讀（尊重減少動態設定）；字級、深淺色、密度可由使用者調整 |

- **格式塔原則**：相關的東西靠近、對齊、用同一種樣式（接近、相似、連續、封閉）；看起來是一組的就必須真的是一組。
- **認知負荷**：一次只問一件事；預設值要合理；長表單分段；把「下一步」放在視線結束的地方。
- **情感設計三層**：第一眼（本能：乾淨、可信）→ 使用中（行為：快速、可預期、可復原）→ 用完後（反思：完成感、知道結果存在哪裡）。
- **例子（通用）**：設定頁把常用的三項放最上面、進階設定收合；匯入流程用三步驟進度條，每一步都能回上一步；刪除改成「封存＋可復原」而不是倒數確認。
- 能自動檢查的部分（間距是否在網格上、文字對比是否 ≥ 4.5:1）由 `taste_auditor.py --audit` 檢查，每個問題都附上對應的設計規則；其餘照上表人工看。

## 6. 品味工具 (`taste_auditor.py`)

1. 產生特定風格的 Anti-Slop 設計簡報與 CSS Token 預設集 (支援 editorial | linear-dark | warm-craft | swiss-grid)

```bash
python3 .agents/skills/frontend-design/scripts/taste_auditor.py --preset warm-craft

```

2. 掃描專案內的 HTML / CSS / JSX / TSX / Vue 檔案，抓出 AI Slop 違規、不在 8pt 網格的間距與對比不足的文字，並計算 Taste Score (0-100)

```bash
python3 .agents/skills/frontend-design/scripts/taste_auditor.py --audit src/
```
