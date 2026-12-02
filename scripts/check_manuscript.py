"""Static consistency check for the four synced manuscripts.

Checks, without a LaTeX engine: defined references/citations, figure files,
tabular column counts and the presence of the revised diagnostics.  The marker
check applies to the canonical arXiv paper only; the other three directories are
historical derivatives (see docs/manuscript_versions.md).

Usage:
    python -m scripts.check_manuscript
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPERS = (
    "readkv_v2_tmlr_anonymous",
    "readkv_v2_draft",
    "readkv_v2_arxiv",
    "readkv_v2_zh",
)
CANONICAL = "readkv_v2_arxiv"
# Markers the canonical revision must keep: the permutation baseline, the
# moment-matched control, the partial-correlation control, the layout of the
# version effect to the calibration side, and the single-defect disclaimer.
NEW_MARKERS = {
    CANONICAL: ("within-family permutation", "moment-matched", "partial",
                "calibration-side", "single-defect", "23.3"),
}


def tabular_blocks(tex: str):
    """Yield (spec, body) for every tabular environment, parsing nested braces."""
    for match in re.finditer(r"\\begin\{tabular\}", tex):
        i = match.end()
        if i >= len(tex) or tex[i] != "{":
            continue
        depth = 0
        j = i
        while j < len(tex):
            if tex[j] == "{":
                depth += 1
            elif tex[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        spec = tex[i + 1:j]
        end = tex.find(r"\end{tabular}", j)
        if end < 0:
            continue
        yield spec, tex[j + 1:end]


def n_columns(spec: str) -> int:
    """Count column entries, ignoring @{...} inter-column material."""
    cleaned = re.sub(r"@\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", "", spec)
    return len(re.findall(r"[lcr]|p\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", cleaned))


def check(paper: str) -> list[str]:
    folder = ROOT / "papers" / paper
    tex = (folder / "main.tex").read_text(encoding="utf-8")
    problems: list[str] = []

    labels = set(re.findall(r"\\label\{([^}]+)\}", tex))
    refs = set(re.findall(r"\\(?:ref|eqref)\{([^}]+)\}", tex))
    for ref in sorted(refs - labels):
        problems.append(f"undefined ref: {ref}")

    bib = folder / "references.bib"
    if bib.exists():
        keys = set(re.findall(r"@\w+\s*\{\s*([^,\s]+)", bib.read_text(encoding="utf-8")))
        cites = set()
        for group in re.findall(r"\\cite\w*\{([^}]+)\}", tex):
            cites.update(k.strip() for k in group.split(","))
        for key in sorted(cites - keys):
            problems.append(f"undefined citation: {key}")

    for figure in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", tex):
        target = folder / figure
        if not target.exists():
            problems.append(f"missing figure: {figure}")

    for spec, body in tabular_blocks(tex):
        ncols = n_columns(spec)
        structural = ("\\toprule", "\\midrule", "\\bottomrule", "\\cmidrule")
        merged: list[str] = []
        buffer = ""
        for line in body.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith(("%", *structural)) or re.match(r"^\\[A-Za-z]", stripped):
                continue
            buffer = (buffer + " " + stripped).strip() if buffer else stripped
            if not buffer.endswith("&"):
                merged.append(buffer)
                buffer = ""
        for line in merged:
            cells = line.split("&")
            if len(cells) != ncols and "\\multicolumn" not in line and "\\cmidrule" not in line:
                problems.append(f"tabular has {len(cells)} cells but spec has {ncols}: {line.strip()[:70]}")
                break

    for marker in NEW_MARKERS.get(paper, ()):
        if marker not in tex:
            problems.append(f"missing revised-diagnostic marker: {marker}")
    return problems


def main() -> int:
    total = 0
    for paper in PAPERS:
        problems = check(paper)
        print(f"[{paper}] {len(problems)} issue(s)")
        for problem in problems:
            print("  -", problem)
        total += len(problems)
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())
