#!/usr/bin/env python3
"""
Taste Skill — Anti-Slop 前端設計基因產生器與 UI 品味審查工具 (taste_auditor.py)
參考來源：GitHub `Leonxlnx/taste-skill` & `anthropics/skills` (frontend-design)

功能：
  1. `--preset <style>`：根據專案類型輸出精心調校的色彩、字體、圓角、陰影與三旋鈕 (Variance / Motion / Density) CSS Tokens
  2. `--audit <path>`：靜態掃描 HTML / CSS / JS / JSX / TSX / Vue 檔案，偵測常見的「AI Slop (AI 樣板劣質設計)」：
     - 禁用之預設無個性字體 (Inter, Roboto, Arial)
     - 刺眼純黑/純白背景 (#000000 / #FFFFFF)
     - 俗套的紫藍霓虹漸層 (purple-to-blue / indigo-to-purple)
     - 過重的預設陰影 (shadow-xl / shadow-2xl)
     - 缺乏彈簧物理曲線的 linear transition
     - 缺少 prefers-reduced-motion 無障礙保護
     並計算 **UI Taste Score (0–100)** 與具體修正建議。
"""
from __future__ import annotations

import sys
import os
import argparse
import json
from pathlib import Path
import re

PRESETS = {
    "warm-craft": {
        "name": "Warm Editorial Craft (紙感人文與高質感產品)",
        "dials": {"DESIGN_VARIANCE": 7, "MOTION_INTENSITY": 5, "VISUAL_DENSITY": 4},
        "fonts": {
            "display": "'Instrument Serif', 'Playfair Display', Georgia, serif",
            "sans": "'Plus Jakarta Sans', 'Satoshi', -apple-system, sans-serif",
            "mono": "'JetBrains Mono', monospace",
        },
        "tokens": {
            "--bg-canvas": "#FAF8F5",
            "--bg-surface": "#F3EFEA",
            "--bg-elevated": "#FFFFFF",
            "--text-primary": "#18181B",
            "--text-secondary": "#52525B",
            "--accent-primary": "#C2410C",
            "--border-whisper": "rgba(24, 24, 27, 0.08)",
            "--shadow-diffused": "0 12px 32px -4px rgba(24, 24, 27, 0.05)",
            "--radius-card": "20px",
            "--ease-spring": "cubic-bezier(0.22, 1, 0.36, 1)",
        },
    },
    "linear-dark": {
        "name": "Precision Obsidian Tech (高精密深色工程風)",
        "dials": {"DESIGN_VARIANCE": 6, "MOTION_INTENSITY": 6, "VISUAL_DENSITY": 7},
        "fonts": {
            "display": "'Geist', 'Outfit', -apple-system, sans-serif",
            "sans": "'Geist', 'Plus Jakarta Sans', -apple-system, sans-serif",
            "mono": "'JetBrains Mono', 'Fira Code', monospace",
        },
        "tokens": {
            "--bg-canvas": "#0A0B0E",
            "--bg-surface": "#12141A",
            "--bg-elevated": "#1A1D24",
            "--text-primary": "#F3F4F6",
            "--text-secondary": "#9CA3AF",
            "--accent-primary": "#10B981",
            "--border-whisper": "rgba(255, 255, 255, 0.07)",
            "--shadow-diffused": "0 16px 40px -8px rgba(0, 0, 0, 0.45)",
            "--radius-card": "12px",
            "--ease-spring": "cubic-bezier(0.22, 1, 0.36, 1)",
        },
    },
    "swiss-grid": {
        "name": "Swiss Neo-Brutalist Grid (瑞士國際主義網格風)",
        "dials": {"DESIGN_VARIANCE": 8, "MOTION_INTENSITY": 4, "VISUAL_DENSITY": 6},
        "fonts": {
            "display": "'Cabinet Grotesk', 'Space Grotesk', sans-serif",
            "sans": "'Satoshi', 'DM Sans', sans-serif",
            "mono": "'JetBrains Mono', monospace",
        },
        "tokens": {
            "--bg-canvas": "#F4F4F0",
            "--bg-surface": "#EAEAE4",
            "--bg-elevated": "#FAF9F6",
            "--text-primary": "#111111",
            "--text-secondary": "#4A4A46",
            "--accent-primary": "#E11D48",
            "--border-whisper": "rgba(17, 17, 17, 0.14)",
            "--shadow-diffused": "0 4px 16px rgba(17, 17, 17, 0.04)",
            "--radius-card": "6px",
            "--ease-spring": "cubic-bezier(0.16, 1, 0.3, 1)",
        },
    },
}

SLOP_RULES = [
    (
        r"font-family\s*:[^;]*\b(Inter|Roboto|Arial|Open Sans)\b",
        12,
        "[Typography Slop] 偵測到預設無個性字體 (Inter/Roboto/Arial)，請改用 Geist、Satoshi、Outfit、Plus Jakarta Sans 或 Instrument Serif。",
    ),
    (
        r"(?:from-purple-\d+|from-indigo-\d+)[^\"'\n]*(?:to-blue-\d+|to-pink-\d+|to-purple-\d+)",
        15,
        "[Color Slop] 偵測到俗套的 AI 紫藍/粉紫漸層 (from-purple/indigo to-blue/pink)，請改用單一高質感強調色與微色調畫布。",
    ),
    (
        r"background(?:-color)?\s*:\s*#(?:ffffff|fff|000000|000)\b",
        8,
        "[Surface Slop] 偵測到刺眼的純白 (#FFF) 或純黑 (#000) 背景，建議改用 #FAF8F5 (暖紙白)、#F9FAFB 或 #0A0B0E (深炭黑)。",
    ),
    (
        r"\bshadow-(?:xl|2xl)\b",
        10,
        "[Elevation Slop] 偵測到厚重的預設陰影 (shadow-xl/2xl)，請改用低透明度擴散柔影 `0 12px 32px rgba(0,0,0,0.05)` 與微透明邊框。",
    ),
    (
        r"transition\s*:[^;]*\blinear\b",
        8,
        "[Motion Slop] 偵測到生硬的 `linear` 動畫過渡，請改用彈簧物理曲線 `cubic-bezier(0.22, 1, 0.36, 1)`。",
    ),
]

FRONTEND_EXTS = {".html", ".css", ".scss", ".jsx", ".tsx", ".vue", ".svelte"}
SPACING_RE = re.compile(r"\b(?:margin|padding|gap|row-gap|column-gap)(?:-[a-z]+)?\s*:\s*([^;}{]+)")
BLOCK_RE = re.compile(r"([^{}]+)\{([^{}]*)\}")
HEX_RE = re.compile(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})\b")
GRID_RULE = "[Spacing] 間距不在 8pt 網格上（8 的倍數，細部可用 4px）：一致的間距讓畫面有節奏、視線好走（R5.9 設計師清單）。"
CONTRAST_RULE = "[Contrast] 文字和背景對比不到 4.5:1（WCAG AA）：小字、弱視或強光下看不清，請加深文字或調整背景。"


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


def off_grid(value: str) -> list[int]:
    """Pixel values in a spacing declaration that are not on the 8pt grid.

    Args:
        value: Right-hand side of `margin: ...` etc.

    Returns:
        Offending pixel values (0, 1px hairlines and multiples of 4 are fine).
    """
    return [n for n in (int(float(x)) for x in re.findall(r"(\d+(?:\.\d+)?)px", value)) if n > 1 and n % 4]


def luminance(hex_color: str) -> float:
    """Relative luminance of a hex colour (WCAG 2).

    Args:
        hex_color: `rgb` or `rrggbb` without `#`.

    Returns:
        Luminance between 0 and 1.
    """
    full = "".join(c * 2 for c in hex_color) if len(hex_color) == 3 else hex_color
    channels = [int(full[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: str, b: str) -> float:
    """Contrast ratio of two hex colours.

    Args:
        a: First colour (hex without `#`).
        b: Second colour.

    Returns:
        Ratio from 1 to 21.
    """
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def low_contrast_blocks(text: str) -> list[tuple[int, float]]:
    """CSS rules whose text colour and background are both set and contrast below 4.5:1.

    Args:
        text: CSS (or HTML with CSS) source.

    Returns:
        `(line, ratio)` pairs.
    """
    variables = dict(re.findall(r"(--[\w-]+)\s*:\s*(#[0-9a-fA-F]{3,6})\b", text))
    hits = []
    for match in BLOCK_RE.finditer(text):
        body = re.sub(r"var\((--[\w-]+)\)", lambda m: variables.get(m.group(1), m.group(0)), match.group(2))
        fg = re.search(r"(?<![-\w])color\s*:\s*#([0-9a-fA-F]{3,6})\b", body)
        bg = re.search(r"background(?:-color)?\s*:\s*#([0-9a-fA-F]{3,6})\b", body)
        if fg and bg and len(fg.group(1)) in (3, 6) and len(bg.group(1)) in (3, 6):
            ratio = contrast(fg.group(1), bg.group(1))
            if ratio < 4.5:
                hits.append((text.count("\n", 0, match.start(2)) + 1, round(ratio, 2)))
    return hits


def design_findings(path: Path, text: str) -> list[dict]:
    """Automatic checks of the cognitive and layout review: 8pt spacing and text contrast (R5.9, S21).

    Args:
        path: File being checked.
        text: Its content.

    Returns:
        Findings with the design rule they come from.
    """
    findings = []
    for idx, line in enumerate(text.splitlines(), start=1):
        for match in SPACING_RE.finditer(line):
            bad = off_grid(match.group(1))
            if bad:
                findings.append({"file": str(path), "line": idx, "penalty": 5,
                                 "message": f"{GRID_RULE}（{', '.join(f'{n}px' for n in bad)}）"})
    for line, ratio in low_contrast_blocks(text):
        findings.append({"file": str(path), "line": line, "penalty": 10, "message": f"{CONTRAST_RULE}（{ratio}:1）"})
    return findings


def generate_preset_css(preset_key: str) -> str:
    """Render a CSS design-token block for one style preset.

    Args:
        preset_key: Key in `PRESETS`.

    Returns:
        CSS text (`:root` custom properties plus base rules).
    """
    p = PRESETS[preset_key]
    lines = [
        f"/* === Taste Skill Preset: {p['name']} === */",
        f"/* Dials: DESIGN_VARIANCE={p['dials']['DESIGN_VARIANCE']} | "
        f"MOTION_INTENSITY={p['dials']['MOTION_INTENSITY']} | "
        f"VISUAL_DENSITY={p['dials']['VISUAL_DENSITY']} */",
        ":root {",
        f"  --font-display: {p['fonts']['display']};",
        f"  --font-sans: {p['fonts']['sans']};",
        f"  --font-mono: {p['fonts']['mono']};",
    ]
    for k, v in p["tokens"].items():
        lines.append(f"  {k}: {v};")
    lines.extend([
        "}",
        "",
        "body {",
        "  background-color: var(--bg-canvas);",
        "  color: var(--text-primary);",
        "  font-family: var(--font-sans);",
        "  line-height: 1.65;",
        "  -webkit-font-smoothing: antialiased;",
        "}",
        "",
        "h1, h2, .display-heading {",
        "  font-family: var(--font-display);",
        "  letter-spacing: -0.025em;",
        "  line-height: 1.1;",
        "  text-wrap: balance;",
        "}",
        "",
        "p, .prose-measure {",
        "  max-width: 65ch;",
        "  text-wrap: pretty;",
        "}",
        "",
        "@media (prefers-reduced-motion: reduce) {",
        "  *, *::before, *::after {",
        "    animation-duration: 0.01ms !important;",
        "    transition-duration: 0.01ms !important;",
        "  }",
        "}",
    ])
    return "\n".join(lines)


def audit_directory(target: Path) -> tuple[int, list[dict]]:
    """Scan front-end files for generic "AI slop" patterns and compute a taste score.

    Args:
        target: A file or a directory scanned recursively (HTML/CSS/JSX/TSX/Vue/Svelte).

    Returns:
        Tuple of score (0-100) and findings.
    """
    files: list[Path] = []
    if target.is_file():
        files = [target]
    elif target.exists():
        files = [f for f in sorted(target.rglob("*")) if f.is_file() and f.suffix.lower() in FRONTEND_EXTS]

    if not files:
        return 100, []

    findings: list[dict] = []
    penalty = 0
    has_css_vars = False
    has_reduced_motion = False

    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        if "--" in text and "var(--" in text:
            has_css_vars = True
        if "prefers-reduced-motion" in text:
            has_reduced_motion = True

        for item in design_findings(f, text):
            penalty += item["penalty"]
            findings.append(item)
        for idx, line in enumerate(text.splitlines(), start=1):
            for pattern, weight, msg in SLOP_RULES:
                if re.search(pattern, line, flags=re.I):
                    penalty += weight
                    findings.append({
                        "file": str(f),
                        "line": idx,
                        "penalty": weight,
                        "message": msg,
                    })

    if not has_css_vars:
        penalty += 10
        findings.append({
            "file": str(target),
            "line": 1,
            "penalty": 10,
            "message": "[Token System] 尚未定義 CSS Variables (`--bg-canvas`, `--accent-primary`)，請先建立設計 Token 系統。",
        })
    if not has_reduced_motion:
        penalty += 5
        findings.append({
            "file": str(target),
            "line": 1,
            "penalty": 5,
            "message": "[Accessibility] 缺少 `@media (prefers-reduced-motion: reduce)` 動態降級保護。",
        })

    score = max(0, 100 - min(85, penalty))
    return score, findings


def main() -> int:
    """Run `--preset` (generate CSS tokens) or `--audit`.

    Returns:
        Process exit code.
    """
    parser = argparse.ArgumentParser(description="Taste Skill — Anti-Slop 前端設計產生器與審查工具")
    parser.add_argument("--preset", choices=list(PRESETS.keys()), help="產生指定風格的 Anti-Slop CSS Token 系統")
    parser.add_argument("--out", help="將產生的 CSS 寫入指定檔案路徑")
    parser.add_argument("--audit", help="掃描指定目錄或檔案的 UI Slop 違規並計算 Taste Score")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式輸出審查結果")
    args = parser.parse_args()

    if args.preset:
        css = generate_preset_css(args.preset)
        if args.out:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(css + "\n", encoding="utf-8")
            print(tr('taste.tokens_written', preset=args.preset, out_path=out_path))
        else:
            print(css)
        return 0

    audit_target = Path(args.audit or "src")
    score, findings = audit_directory(audit_target)
    if args.json:
        print(json.dumps({"taste_score": score, "findings": findings}, ensure_ascii=False, indent=2))
        return 0

    print("=" * 64)
    print(tr('taste.report', audit_target=audit_target))
    print(f"🏆 UI Taste Score: {score} / 100")
    print("=" * 64)
    if not findings:
        print(tr('taste.clean'))
    else:
        for item in findings[:15]:
            print(tr('taste.finding', file=item['file'], line=item['line'], penalty=item['penalty'], message=item['message']))
    return 0 if score >= 70 else 1


if __name__ == "__main__":
    raise SystemExit(main())
