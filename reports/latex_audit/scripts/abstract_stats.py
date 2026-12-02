"""Count abstract words three ways: source block, PDF text, de-hyphenated PDF text."""
import re, sys
import pymupdf

tex = r"papers\readkv_v2_arxiv\main.tex"
t = open(tex, encoding="utf-8").read()
s = t.index(r"\begin{abstract}") + len(r"\begin{abstract}")
e = t.index(r"\end{abstract}")
src = t[s:e]
src = re.sub(r"\\[a-zA-Z]+", " ", src)
src = re.sub(r"[{}$]", " ", src)
print("source block words:", len(src.split()))


def pdf_count(path):
    d = pymupdf.open(path)
    txt = " ".join(d[0].get_text().split())
    a = txt[txt.find("Abstract") + 8: txt.find("1 Introduction")]
    raw = len(a.split())
    dehy = re.sub(r"(\w)-\s+(\w)", r"\1\2", a)
    return raw, len(dehy.split())


print("current pdf (raw, de-hyphenated):", pdf_count(r"papers\readkv_v2_arxiv\main.pdf"))
print("baseline pdf (raw, de-hyphenated):", pdf_count(r"reports\latex_audit\baseline\main_baseline.pdf"))
