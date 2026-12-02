"""Replace the abstract block in main.tex with the reviewed draft."""
import re, sys

main = r"papers\readkv_v2_arxiv\main.tex"
draft = r"reports\latex_audit\abstract_draft.txt"

text = open(main, encoding="utf-8").read()
abstract = open(draft, encoding="utf-8").read().strip()

start = text.index(r"\begin{abstract}") + len(r"\begin{abstract}")
end = text.index(r"\end{abstract}")
new = text[:start] + "\n" + abstract + "\n" + text[end:]
open(main, "w", encoding="utf-8", newline="\n").write(new)
print("abstract replaced; words in block:", len(abstract.split()))
