"""Audit a compiled paper PDF: overflow past the text block, span-on-span
overlaps, and float-to-reference distance.

Usage: python audit_layout.py paper.pdf
Prints a machine-checkable report; exit code 1 if defects remain.
"""
import sys, re, collections
import pymupdf

pdf = sys.argv[1]
doc = pymupdf.open(pdf)
W, H = doc[0].rect.width, doc[0].rect.height

spans = []  # (page, rect, text, size, font)
for i, page in enumerate(doc):
    for b in page.get_text("dict")["blocks"]:
        if b.get("type") != 0:
            continue
        for l in b["lines"]:
            for s in l["spans"]:
                t = s["text"].strip()
                if t:
                    spans.append((i + 1, pymupdf.Rect(s["bbox"]), t, s["size"], s["font"]))

# --- text block from the dominant body span extents -------------------------
body = [s for s in spans if abs(s[3] - 10.95) < 0.6]
xs1 = collections.Counter(round(s[1].x1) for s in body)
xs0 = collections.Counter(round(s[1].x0) for s in body)
left = min(xs0) if xs0 else 72
right = max(xs1) if xs1 else W - 72
print(f"# pages={doc.page_count} page={W:.0f}x{H:.0f} textblock_x=[{left},{right}]")

TOL = 1.5
problems = []

# --- horizontal overflow ----------------------------------------------------
for pg, r, t, sz, fn in spans:
    if r.x1 > right + TOL:
        problems.append((pg, "H-OVERFLOW", f"{r.x1-right:5.1f}pt past right edge: {t[:60]!r}"))
    if r.x0 < left - TOL:
        problems.append((pg, "H-UNDERFLOW", f"{left-r.x0:5.1f}pt past left edge: {t[:60]!r}"))
    if r.x1 > W - 12:
        problems.append((pg, "OFF-PAGE", f"runs off page (x1={r.x1:.0f} of {W:.0f}): {t[:60]!r}"))

# --- span-on-span overlaps (different lines only) ---------------------------
ACCENTS = set("\u02c6\u00b4\u02dc\u00a8\u02d9\u0060")
by_page = collections.defaultdict(list)
for s in spans:
    if len(s[2]) <= 1 and s[2] in ACCENTS:
        continue  # combining hat/acute glyphs legitimately overlap their base
    by_page[s[0]].append(s)
for pg, ss in by_page.items():
    ss = sorted(ss, key=lambda s: (s[1].y0, s[1].x0))
    for a in range(len(ss)):
        pa, ra, ta, _, _ = ss[a]
        for b2 in range(a + 1, len(ss)):
            pb, rb, tb, _, _ = ss[b2]
            if rb.y0 > ra.y1 - 0.5:
                break
            inter = pymupdf.Rect(ra) & rb
            if inter.is_empty:
                continue
            area = inter.width * inter.height
            small = min(ra.width * ra.height, rb.width * rb.height)
            if small > 0 and area / small > 0.25 and inter.width > 3 and inter.height > 2:
                problems.append((pg, "OVERLAP",
                                 f"{area/small:.0%} overlap {ta[:28]!r} <-> {tb[:28]!r}"))

# --- float vs. reference distance ------------------------------------------
def norm(t):
    t = re.sub(r"\s+", " ", t.replace("\u00a0", " "))
    return re.sub(r"(\w)-\s+(\w)", r"\1\2", t)  # undo end-of-line hyphenation

text_by_page = {i + 1: norm(doc[i].get_text()) for i in range(doc.page_count)}
cap = {}
for pg, txt in text_by_page.items():
    for m in re.finditer(r"(Figure|Table) (\d+):", txt):
        cap.setdefault(m.group(1), {}).setdefault(int(m.group(2)), pg)
for kind, d in cap.items():
    for n, pg in sorted(d.items()):
        refs = [p for p, txt in text_by_page.items()
                if re.search(rf"{kind} {n}(?![0-9:])", txt)]
        if not refs:
            print(f"# {kind} {n}: page {pg}, NO in-text reference found")
            continue
        first = min(refs)
        dist = pg - first
        flag = "" if 0 <= dist <= 2 else "  <-- CHECK"
        print(f"# {kind} {n}: caption p{pg}, first mention p{first}, delta={dist}{flag}")
        if abs(dist) > 2:
            problems.append((pg, "FLOAT-FAR", f"{kind} {n} caption p{pg} vs first mention p{first}"))

# --- report -----------------------------------------------------------------
if problems:
    print(f"\n## {len(problems)} layout problems")
    counts = collections.Counter(k for _, k, _ in problems)
    print("## by type:", dict(counts))
    for pg, kind, msg in sorted(problems):
        print(f"p{pg:02d} {kind:12s} {msg}")
    sys.exit(1)
print("\n## clean: no overflow, overlap or float-distance defects")
