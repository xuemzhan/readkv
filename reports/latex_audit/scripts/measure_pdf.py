"""Measure text geometry, overlaps, and out-of-margin content in a PDF."""
import sys, json
import pymupdf

pdf = sys.argv[1]
doc = pymupdf.open(pdf)
W, H = doc[0].rect.width, doc[0].rect.height
print(f"# {pdf} pages={doc.page_count} page={W:.1f}x{H:.1f}")

def spans(page):
    out = []
    for b in page.get_text("dict")["blocks"]:
        if b.get("type") != 0:
            continue
        for l in b["lines"]:
            for s in l["spans"]:
                t = s["text"].strip()
                if t:
                    out.append((pymupdf.Rect(s["bbox"]), t, s["size"], s["font"]))
    return out

for i, page in enumerate(doc):
    sp = spans(page)
    if not sp:
        print(f"p{i+1}: EMPTY")
        continue
    x0 = min(r.x0 for r, *_ in sp); x1 = max(r.x1 for r, *_ in sp)
    y0 = min(r.y0 for r, *_ in sp); y1 = max(r.y1 for r, *_ in sp)
    # margins excluding page number line
    body = [s for s in sp if s[0].y1 < H - 60]
    by0 = min((r.y0 for r, *_ in body), default=0)
    by1 = max((r.y1 for r, *_ in body), default=0)
    # overlaps between spans from different blocks: use significant area overlap
    flags = []
    for a in range(len(sp)):
        ra, ta, sa, fa = sp[a]
        if ra.x1 > W - 45:
            flags.append(f"RIGHT-OVERFLOW({ra.x1:.0f}pt) {ta[:40]!r}")
        if ra.x0 < 45:
            flags.append(f"LEFT-OVERFLOW({ra.x0:.0f}pt) {ta[:40]!r}")
    print(f"p{i+1}: spans={len(sp)} x=[{x0:.1f},{x1:.1f}] body_y=[{by0:.1f},{by1:.1f}] botgap={H-by1:.1f}")
    seen = set()
    for f in flags:
        k = f.split("(")[0] + f[-20:]
        if k in seen:
            continue
        seen.add(k)
        print("   !", f)
