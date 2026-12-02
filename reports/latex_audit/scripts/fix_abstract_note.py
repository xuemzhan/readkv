import re

path = r"papers\readkv_v2_arxiv\arxiv_conversion_notes.md"
t = open(path, encoding="utf-8").read()
start = t.index("**Abstract accounting (corrected 2026-11-27).**")
end = t.index("**Status nuance.**")
new = """**Abstract accounting (final, 2026-11-27).** The earlier bookkeeping in this
section ("186 / 191 tokens", "both counts are under the 200-word cap") was a
**counting error**. Measured on the compiled PDF, undoing line-break
hyphenation, the old abstract was 363 whitespace tokens (394 raw); it is now
**266 tokens** after the round-3 compression recorded in §8. The compression
keeps every number and every boundary statement (18 degenerate pairs, >=15
overlap groups, -5.0--3.3 vs 23.3--61.7 points, p2=0.010, 28.3--41.7%,
delta=2 margin, -0.436/+0.435, 28--45 points, 21.7 points / 66.7->45.0, <=8
families, one model pair, no single-defect attribution, preliminary supplement
reported as non-evidence, no separate public data release) and only removes
redundant phrasing. Measured with `reports/latex_audit/scripts/abstract_stats.py`.

"""
t = t[:start] + new + t[end:]
open(path, "w", encoding="utf-8", newline="\n").write(t)
print("updated")
