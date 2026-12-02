# arXiv PDF layout audit and repair — `papers/readkv_v2_arxiv`

> **2026-11-27 audit2 revision.** The manuscript was rewritten per
> `docs/audit/audit2.md` and is now **16 pages** (0 overfull boxes, 0 unresolved
> references, floats ≤2 pages from first mention). A fresh layout audit and page
> renders are in `reports/latex_audit/audit2final/`; the sections below document the
> earlier 21-page layout pass and remain valid as history.

Date: 2026-11-27. Scope: the canonical arXiv submission package only
(`papers/readkv_v2_arxiv/main.tex` + `figures/` + `references.bib`). No number,
claim, scope statement, frozen artifact or run was modified, with the single
transcription correction recorded in §5.

## 1. Why this pass happened

The first compiled PDF of the package (26 pages) was not submittable: text and
tables overlapped, several tables ran off the page or into the next column, all
six figures were pushed to the last four pages, figure labels were unreadable at
column width, the author line was a single cramped metadata line, and the PDF
properties were empty. The review below was done on the actual PDF (rendered page
images plus a geometric audit of every text span), so each finding is measured
rather than guessed.

Tooling: `latex-compile` skill workflow (engine and bib system detection →
`pdflatex`/`bibtex`/`pdflatex`/`pdflatex`), MiKTeX 25.12 (pdfTeX 1.40.28),
PyMuPDF for geometric inspection.

## 2. Baseline defects (measured on the 26-page build)

| # | Defect | Measurement |
|---|---|---|
| 1 | Every page wasted a third of its height | text block 130--671pt (541pt tall) instead of 72--722pt; stock two-column `article` sets `\textheight=541.4pt` on US letter |
| 2 | Tables printed over body text | 16 overfull `\hbox`es; Table 2 154pt too wide (ran off the page), the 2×2 table 163pt too wide (printed across the column gutter), the weighting `center` table 86pt too wide |
| 3 | Equations ran into the next column | Eq. (3) 138pt overfull; equation tags pushed onto their own lines |
| 4 | Figures divorced from their text | all six captions on pages 23--26, i.e. 12--19 pages after first mention |
| 5 | Figure labels illegible | four figures at `\columnwidth` (230pt) though authored at 367--460pt with 7--8.6pt type → effective 3.6--4.0pt |
| 6 | Broken author block / metadata | `Zhang Xuein~<tt>email</tt>` on one line; PDF `title`/`author` empty |
| 7 | Stretched headings | justified two-line headings and run-in heads with word-by-word gaps ("Background    and    Related") |
| 8 | Bitmap text fonts | Type3 CM fonts; `microtype` expansion impossible |

## 3. Fixes

Preamble: `geometry[letterpaper,margin=1in]`, `lmodern`, `microtype`, `caption`,
`url`, float-parameter tuning, ragged-right section headings in sentence case,
boxed run-in `\paragraph` heads, `\hyphenation{Table Tables Figure Figures …}`,
`\emergencystretch`, widow/club penalties, and `\hypersetup` metadata.

Exhibits: every table re-set to fit its block (`tabular*` + `\extracolsep{\fill}`
for wide ones; `\small`/`\footnotesize` + reduced `\tabcolsep` for narrow ones);
the loose `center` tabular promoted to a numbered, captioned, referenced table;
all six figures set as `figure*` at `\textwidth` and moved next to the paragraph
that cites them; five uncited tables wired into the prose.

Text: equation block split and set in `\small` so tags stay on their rows; long
repository paths made breakable; `\citep`→`\citet` where the citation is the
subject; EM/TOST/G1/`kd_only` expanded at first use; deictic "below" references
replaced by numbered ones.

## 4. Verification of the rebuilt package

| Check | Before | After |
|---|---|---|
| Pages | 26 | 21 |
| Overfull `\hbox` | 16 (worst 163.8pt) | **0** |
| Text past the text block | 23 off-page/right-spill spans | **0** |
| Text-over-text overlaps | 38 span collisions (70 flagged problems in total) | **0** |
| Float distance (caption page − first mention) | up to 19 pages | **≤3 pages** (figures ≤2) |
| Unreferenced floats | 5 tables | **0** |
| Unresolved refs / cites / hyperref warnings | n/a | **0** |
| PDF metadata | empty | title, author, subject, keywords |
| Effective figure label size | 3.6--4.0pt | 7.9--9.0pt |

Reproduce:

```powershell
# from the repository root
& reports/latex_audit/scripts/build_paper.ps1        # compile, report overfull boxes
python reports/latex_audit/scripts/audit_layout.py papers/readkv_v2_arxiv/main.pdf
python reports/latex_audit/scripts/render_pdf.py papers/readkv_v2_arxiv/main.pdf reports/latex_audit/after
```

Evidence kept here: `baseline/main_baseline.pdf` (the broken 26-page build),
`baseline/main.tex.bak` (its source), `build/main_final.log` (clean build log),
`layout_changes.diff` (every source change of this pass), `before/` and `after/`
page renders, and the three scripts.

## 5. The one number touched

Body text gave the extra-pair seed-2 mean as `7.662`. The frozen artifact
`papers/readkv_v2_arxiv/supplement/v3_gpu/independent_analysis.json` records
`E5/2/arms/joint/ecf_mean = 7.661458`, and Table 17 prints `7.661`. The body now
reads `7.661`. Nothing else numeric changed.

## 6. Residual items deliberately not changed

- `[38.3,83.1]` (Table 10, A11 seed-1 first-token) versus `[38.3,83.0]`
  (Table 15, all-60-pair first-token): different archived analyses, 0.1 apart;
  not a transcription slip, so both stand.
- `MVP` stays unexpanded (no authoritative expansion in the frozen artifacts);
  the explicit `1.7B→0.6B` pair is used wherever the model pair matters.
- No author affiliation is printed: none is on record, and inventing one would
  misstate authorship. Author identity is unchanged and matches PI decision 5.
- A few floats sit two to three pages after their first mention in the
  table-dense Results section; with 16 full-width exhibits in 21 pages this is
  normal for a two-column layout, and no exhibit is deferred to the end.
