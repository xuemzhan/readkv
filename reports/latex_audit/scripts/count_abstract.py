import re, sys

path = sys.argv[1]
t = open(path, encoding="utf-8").read()
m = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", t, re.S)
if not m:
    raise SystemExit("no abstract found")
a = m.group(1)
plain = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?(\{[^{}]*\})?", " ", a)
plain = re.sub(r"[{}$]", " ", plain)
toks = [w for w in plain.split() if re.search(r"[A-Za-z0-9]", w)]
print("approx tokens:", len(toks))
print("protocol gate present:", "protocol gate G1" in a)
