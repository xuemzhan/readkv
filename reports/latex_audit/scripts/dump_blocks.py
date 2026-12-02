"""Dump text blocks (with bbox) and drawing extents per page for inspection."""
import sys
import pymupdf

pdf = sys.argv[1]
pages = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else None
doc = pymupdf.open(pdf)
for i, page in enumerate(doc):
    if pages and (i + 1) not in pages:
        continue
    print(f"===== page {i+1} =====")
    for b in page.get_text("blocks"):
        x0, y0, x1, y1, txt, *_ = b
        t = " ".join(txt.split())[:70]
        if t:
            print(f"  [{x0:6.1f},{y0:6.1f},{x1:6.1f},{y1:6.1f}] {t}")
    dr = page.get_drawings()
    if dr:
        xs0 = min(d["rect"].x0 for d in dr); xs1 = max(d["rect"].x1 for d in dr)
        ys0 = min(d["rect"].y0 for d in dr); ys1 = max(d["rect"].y1 for d in dr)
        print(f"  drawings={len(dr)} bbox=[{xs0:.1f},{ys0:.1f},{xs1:.1f},{ys1:.1f}]")
