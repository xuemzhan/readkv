"""Apply a list of literal replacements to a text file, with counts.

Each replacement is (old, new, expected_count). The script fails loudly if a
pattern is absent or has an unexpected count, so a silent no-op is impossible.
"""
import sys

path = sys.argv[1]
text = open(path, encoding="utf-8").read()
reps = [
    # label hygiene: labels now name content, not historical numbers
    (r"\label{fig:f1}", r"\label{fig:design}", 1),
    (r"\ref{fig:f1}", r"\ref{fig:design}", 1),
    (r"\label{fig:f2}", r"\label{fig:corpus}", 1),
    (r"\ref{fig:f2}", r"\ref{fig:corpus}", 1),
    (r"\label{fig:f3}", r"\label{fig:factorial}", 1),
    (r"\ref{fig:f3}", r"\ref{fig:factorial}", 1),
    (r"\label{fig:seq}", r"\label{fig:scoring}", 1),
    (r"\ref{fig:seq}", r"\ref{fig:scoring}", 1),
    # section-level headings in sentence case (subsections already are)
    (r"\section{Data and Audit}", r"\section{Data and audit}", 1),
    (r"\section{Method and Evaluation Protocol}", r"\section{Method and evaluation protocol}", 1),
    (r"\section{Results}", r"\section{Results}", 0),
    (r"\section*{Data Availability}", r"\section*{Data availability}", 1),
    # abbreviation first use
    (r"below the effect scale; EM agreement is", r"below the effect scale; exact-match (EM) agreement is", 1),
    (r"its G1 gate was not recorded as released", r"its protocol gate G1 was not recorded as released", 1),
    (r"TOST uses the" "\n" r"internally specified", r"the two one-sided tests (TOST) use the" "\n" r"internally specified", 1),
    (r"(closed-form ridge), whereas the \texttt{kd\_only} baseline has $7{,}340{,}032$",
     r"(closed-form ridge), whereas the \texttt{kd\_only} (knowledge-distillation) baseline has $7{,}340{,}032$", 1),
    # deictic "below" references that floats make ambiguous
    (r"the reversal below is not an implementation residual",
     r"the reversal in Section~\ref{sec:reversal} is not an implementation residual", 1),
    (r"All intervals below use the \texttt{template\_family}",
     r"All intervals in this subsection use the \texttt{template\_family}", 1),
    (r"The extended all-pair analysis below uses archived",
     r"The extended all-pair analysis at the end of this subsection uses archived", 1),
    (r"reported only as a sensitivity in the supplement.",
     r"reported only as a sensitivity in the accompanying package.", 1),
    (r"are deferred to supplementary material.",
     r"are provided in the accompanying package.", 1),
    # prose defects
    (r"under excludes $=[\mathrm{F5},\mathrm{F6}]$", r"under the exclusion set $[\mathrm{F5},\mathrm{F6}]$", 1),
    (r"Six/eight families are $<24$, so all", r"The six primary-analysis families and the eight extended families are both $<24$, so all", 1),
    (r"a localized Value-consumption mechanism", r"a localized value-consumption mechanism", 1),
    # number transcription slip: frozen artifact E5 seed-2 mean is 7.661458 -> 7.661
    (r"$E_{\mathrm{CF}}$ means are $6.985$, $7.632$, and $7.662$, with exploratory",
     r"$E_{\mathrm{CF}}$ means are $6.985$, $7.632$, and $7.661$, with exploratory", 1),
    # the discussion paragraph repeated the introduction's heading verbatim
    (r"\paragraph{What the study establishes.} The audit shows what can change",
     r"\paragraph{What the audit shows.} The audit shows what can change", 1),
    # cite a table that the prose never pointed to
    (r"Across the three seeds the Joint arm's dual-side correctness collapses",
     r"Table~\ref{tab:cleanmvp} reports the rebuilt-corpus results. Across the three\nseeds the Joint arm's dual-side correctness collapses", 1),
]

for old, new, expected in reps:
    if expected == 0:
        continue
    n = text.count(old)
    if n != expected:
        raise SystemExit(f"FAIL count={n} expected={expected} for: {old[:70]!r}")
    text = text.replace(old, new)

open(path, "w", encoding="utf-8", newline="\n").write(text)
print("applied", sum(1 for _, _, e in reps if e), "replacement groups OK")
