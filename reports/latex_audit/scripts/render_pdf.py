"""Render every page of a PDF to PNG for visual inspection, and dump text blocks."""
import sys, os
import pymupdf

pdf = sys.argv[1]
outdir = sys.argv[2]
dpi = int(sys.argv[3]) if len(sys.argv) > 3 else 110
os.makedirs(outdir, exist_ok=True)
doc = pymupdf.open(pdf)
print(f"pages={doc.page_count} meta={doc.metadata}")
for i, page in enumerate(doc):
    r = page.rect
    print(f"p{i+1}: {r.width:.1f}x{r.height:.1f} words={len(page.get_text().split())}")
    pix = page.get_pixmap(dpi=dpi)
    pix.save(os.path.join(outdir, f"page{i+1:02d}.png"))
