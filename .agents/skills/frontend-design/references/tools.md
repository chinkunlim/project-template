# 前端工具（frontend_tool.py）

> 從 `SKILL.md` 移出（SPEC-004 R4.3），內容未改。

## 2. 自動調用 Python 工具 (`frontend_tool.py`)

1. 一鍵在目標資料夾生成生產級 Web App 前端骨架 (含 Anti-Slop Design Tokens、4 種 UI 狀態模版與響應式 Grid)

```bash
python3 .agents/skills/frontend-design/scripts/frontend_tool.py --scaffold src/web --theme warm-craft

```

2. 針對既有前端檔案執行 Vercel Web Design Guidelines (無障礙 a11y、RWD、語意標籤、CLS) 工程審查

```bash
python3 .agents/skills/frontend-design/scripts/frontend_tool.py --check src/
```

---
