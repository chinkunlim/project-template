#!/usr/bin/env python3
"""Document linkage check: links, back-links, orphans, numbering and status (SPEC-003 R4.4, S11, S12).

Purpose:
    Records only help when they point at each other. This checks the project's documents:
      - broken references: `ADR-NNN` / `ISSUE-NNN` / `SPEC-NNN` that do not exist, and relative
        Markdown links to missing files (always "must fix", S11);
      - missing back-links: ADR-7 names ISSUE-3 but ISSUE-3 never names ADR-7 (S12) —
        a suggestion at `module` scale, "must fix" at `system`;
      - orphans: a record not listed in its index (DECISIONS.md / KNOWN_ISSUES.md / SPECS.md);
      - numbering conflicts: two files with the same number in one folder (always "must fix");
      - status contradictions: an index status that differs from the record, `Superseded by`
        a record that does not exist, a resolved issue without a regression test.
    References inside inline code (`ISSUE-099`) are examples, not links, and are ignored.
    Findings on documents recorded in the scale baseline and unchanged since are only
    suggestions (R0.5). At `feature` scale back-links and orphans are not checked.
    `agentctl closeout` refuses to run while anything is "must fix".

Usage:
    python3 scripts/agentctl.py docs check
    python3 scripts/agentctl.py docs check --json
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import logging
from pathlib import Path
import re
import sys
from typing import Any
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]  # .agents/bin/<script> -> project root
sys.path.insert(0, str(ROOT / ".agents" / "lib"))

from project_config import load_config  # noqa: E402
import scale as sc  # noqa: E402

logger = logging.getLogger(__name__)
KINDS = {"ADR": ("docs/adr", "DECISIONS.md"), "ISSUE": ("docs/known-issues", "KNOWN_ISSUES.md"), "SPEC": ("docs/specs", "SPECS.md")}
REF_RE = re.compile(r"\b(ADR|ISSUE|SPEC)-(\d{3})\b")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
CODE_RE = re.compile(r"```.*?```|`[^`\n]*`", re.S)
STATUS_RE = re.compile(r"\*\*狀態\*\*[：:]\s*([^<\n]+)")
EXTRA_DOCS = ("docs/ROADMAP.md", "docs/architecture/ARCHITECTURE.md", "docs/architecture/GLOSSARY.md")


@dataclass
class Finding:
    """One problem found in the documents.

    Attributes:
        level: `must` (must fix) or `suggest` (suggested).
        kind: Short category, e.g. `斷鏈`, `缺反向連結`.
        path: Repo-relative document.
        message: What is wrong and how to fix it.
        source: For a missing back-link, the document that makes the reference ("" otherwise).
    """

    level: str
    kind: str
    path: str
    message: str
    source: str = ""


def records(root: Path) -> dict[str, list[Path]]:
    """Numbered records by id (a list, so duplicates show up).

    Args:
        root: Project root.

    Returns:
        `ADR-007` -> files with that number.
    """
    found: dict[str, list[Path]] = {}
    for kind, (folder, _index) in KINDS.items():
        for path in sorted((root / folder).glob("[0-9][0-9][0-9]-*.md")):
            found.setdefault(f"{kind}-{path.name[:3]}", []).append(path)
    return found


def prose(text: str) -> str:
    """Text without code spans and blocks (examples there are not references).

    Args:
        text: Markdown.

    Returns:
        Markdown with code replaced by spaces.
    """
    return CODE_RE.sub(" ", text)


def scanned_docs(root: Path) -> list[Path]:
    """Documents whose references are checked.

    Args:
        root: Project root.

    Returns:
        Records, their indexes, ROADMAP, architecture docs and plans.
    """
    docs = [p for paths in records(root).values() for p in paths]
    docs += [root / folder / index for folder, index in KINDS.values()]
    docs += [root / rel for rel in EXTRA_DOCS]
    docs += sorted((root / "docs" / "plans").glob("*.md")) if (root / "docs" / "plans").is_dir() else []
    return [p for p in docs if p.is_file() and not p.name.startswith("_")]


def link_findings(root: Path, path: Path, text: str, known: dict[str, list[Path]]) -> list[Finding]:
    """Broken id references and broken relative links in one document.

    Args:
        root: Project root.
        path: Document.
        text: Its prose (code removed).
        known: Output of `records()`.

    Returns:
        `must` findings.
    """
    rel = path.relative_to(root).as_posix()
    out = []
    for ref in sorted({f"{k}-{n}" for k, n in REF_RE.findall(text)} - set(known)):
        out.append(Finding("must", "斷鏈", rel, f"引用了不存在的 {ref}：建立它或改正編號"))
    for target in LINK_RE.findall(text):
        if re.match(r"^(https?:|mailto:|#)", target):
            continue
        local = unquote(target.split("#", 1)[0])
        if not local:
            continue
        dest = Path(local[len("file://"):]) if local.startswith("file://") else (path.parent / local)
        if not dest.exists():
            out.append(Finding("must", "斷鏈", rel, f"連結的檔案不存在：{target}"))
    return out


def backlink_findings(root: Path, known: dict[str, list[Path]], level: str) -> list[Finding]:
    """Records that are referenced by another record but do not refer back.

    Args:
        root: Project root.
        known: Output of `records()`.
        level: Severity to use (`must` at system scale, `suggest` at module).

    Returns:
        Findings, one per missing back-link.
    """
    refs = {rid: {f"{k}-{n}" for k, n in REF_RE.findall(prose(paths[0].read_text(encoding="utf-8")))} - {rid}
            for rid, paths in known.items()}
    out = []
    for source, targets in sorted(refs.items()):
        for target in sorted(targets):
            if target in refs and source not in refs[target]:
                rel = known[target][0].relative_to(root).as_posix()
                src = known[source][0].relative_to(root).as_posix()
                out.append(Finding(level, "缺反向連結", rel, f"{source} 提到 {target}，但 {target} 沒有提到 {source}：在 {target} 加上連結", src))
    return out


def index_findings(root: Path, known: dict[str, list[Path]], level: str) -> list[Finding]:
    """Orphans and index rows whose status differs from the record.

    Args:
        root: Project root.
        known: Output of `records()`.
        level: Severity for orphans (`must` at system scale, `suggest` at module).

    Returns:
        Findings.
    """
    out = []
    for kind, (folder, index_name) in KINDS.items():
        index = root / folder / index_name
        rows = index.read_text(encoding="utf-8").splitlines() if index.is_file() else []
        for rid, paths in sorted(known.items()):
            if not rid.startswith(kind + "-"):
                continue
            rel = paths[0].relative_to(root).as_posix()
            row = next((r for r in rows if paths[0].name in r or f"{rid}]" in r or f"| {rid} " in r), "")
            if not row:
                out.append(Finding(level, "孤兒文件", rel, f"{rid} 沒有列在 {folder}/{index_name}：補一列索引"))
                continue
            status = STATUS_RE.search(paths[0].read_text(encoding="utf-8"))
            word = status.group(1).strip().split()[0] if status else ""
            if word and word not in row:
                out.append(Finding("suggest", "狀態不一致", rel, f"{rid} 的狀態是「{status.group(1).strip() if status else ''}」，索引寫的不同：更新索引"))
    return out


def record_findings(root: Path, known: dict[str, list[Path]]) -> list[Finding]:
    """Numbering conflicts and contradictions inside records.

    Args:
        root: Project root.
        known: Output of `records()`.

    Returns:
        `must` findings.
    """
    out = []
    for rid, paths in sorted(known.items()):
        rel = paths[0].relative_to(root).as_posix()
        if len(paths) > 1:
            out.append(Finding("must", "編號衝突", rel, f"{rid} 有 {len(paths)} 個檔案：{', '.join(p.name for p in paths)}；改號其中一個"))
        text = paths[0].read_text(encoding="utf-8")
        superseded = re.search(r"Superseded by (ADR-\d{3})", STATUS_RE.search(text).group(1) if STATUS_RE.search(text) else "")
        if superseded and superseded.group(1) not in known:
            out.append(Finding("must", "狀態矛盾", rel, f"標為被 {superseded.group(1)} 取代，但它不存在"))
        if rid.startswith("ISSUE-") and "已根治" in text:
            section = text.split("## 4.", 1)[1] if "## 4." in text else ""
            if not section.strip() or "TODO" in section.split("\n## ", 1)[0]:
                out.append(Finding("must", "狀態矛盾", rel, "標「已根治」但「防回歸」沒有寫測試：補上測試名稱，或改回「已規避」"))
    return out


def run(root: Path) -> list[Finding]:
    """Every finding for the project, with baseline documents downgraded to suggestions.

    Args:
        root: Project root.

    Returns:
        Findings, "must fix" first.
    """
    scale = sc.project_scale(load_config(root))
    known = records(root)
    findings = record_findings(root, known)
    for path in scanned_docs(root):
        findings += link_findings(root, path, prose(path.read_text(encoding="utf-8")), known)
    if scale != "feature":
        level = "must" if scale == "system" else "suggest"
        findings += backlink_findings(root, known, level) + index_findings(root, known, level)
    for f in findings:
        old = sc.is_pre_baseline(root, f.path) and (not f.source or sc.is_pre_baseline(root, f.source))
        if f.level == "must" and f.kind != "編號衝突" and old:
            f.level, f.message = "suggest", f.message + "（基準前的文件）"
    logger.info("docs check: %d findings", len(findings))
    return sorted(findings, key=lambda f: (f.level != "must", f.path, f.kind))


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point.

    Args:
        argv: Arguments; defaults to `sys.argv[1:]`.

    Returns:
        1 when something must be fixed, else 0.
    """
    parser = argparse.ArgumentParser(description="文件聯動檢查（斷鏈、反向連結、孤兒文件、編號、狀態）")
    parser.add_argument("--json", action="store_true", help="輸出 JSON")
    args = parser.parse_args(argv)
    findings = run(ROOT)
    must = [f for f in findings if f.level == "must"]
    if args.json:
        payload: dict[str, Any] = {"passed": not must, "findings": [asdict(f) for f in findings]}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1 if must else 0
    for f in findings:
        print(f"{'❌ 必須修' if f.level == 'must' else 'ℹ️ 建議補'} [RULE-DOCS-010] {f.kind}：{f.path} — {f.message}")
    print(f"{'✅' if not must else '❌'} 文件聯動：{len(must)} 項必須修、{len(findings) - len(must)} 項建議補")
    return 1 if must else 0


if __name__ == "__main__":
    raise SystemExit(main())
