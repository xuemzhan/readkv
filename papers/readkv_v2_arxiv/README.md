# readkv_v2_arxiv — arXiv submission package

This directory is an **independent** arXiv-format working package. It does not
modify `papers/readkv_v2_draft/**`, `papers/readkv_v2_tmlr_anonymous/**`, any
source code, data, preregistration file, or run artifact. Main-table numbers
are transcribed from frozen artifacts; the control/metric/scoring diagnostics
and the GPU supplement were additionally recomputed from saved per-pair scores
on the CPU (no statistic was fabricated).

## Files

| File | Purpose |
|---|---|
| `main.tex` | Self-contained arXiv-ready LaTeX source (11pt, two-column article). |
| `references.bib` | 19 BibTeX entries with semantic keys, used via natbib `plainnat`. |
| `figures/*.pdf` | Six publication-grade vector figures generated from frozen ledgers. |
| `supplement/v3_gpu/` | Frozen v3.0 GPU protocol, independent CPU verification, authoritative E2/E5/E6 run artifacts, provenance README. |
| `README.md` | This file: build, submission notes, draft differences. |
| `arxiv_conversion_notes.md` | Conversion assumptions, unverified items, draft-sync log. |

## Build

```bash
cd papers/readkv_v2_arxiv
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
```

A PDF should be produced as `main.pdf`. The same sequence works with
`latexmk -pdf main.tex` if available. The only external files are
`references.bib` and the PDFs under `figures/`; both must be included in the
arXiv upload. No custom `.cls` or `.sty` is required.

## arXiv submission notes

- **Class / packages.** `\documentclass[11pt,twocolumn]{article}` with standard
  arXiv-safe packages: `inputenc`, `fontenc`, `amsmath`, `amssymb`, `graphicx`,
  `booktabs`, `natbib`, `hyperref[hidelinks]`. No local `.cls`/`.sty`.
- **Figures.** Figures 1--6 are real vector PDFs in `figures/`, generated from
  the frozen numeric ledgers and independently checked for effective font size,
  stroke width and grayscale separation. Wide figures use `figure*`.
- **Bibliography.** `references.bib` is in this package; `\bibliography{references}`
  plus `\bibliographystyle{plainnat}` is used. All 19 `\citep`/`\citet` keys
  resolve; BibTeX keys are semantic (no `n1`--`n9` residue). Corrections:
  Kapoor and Narayanan (2023, *Patterns* 4(9):100804, DOI) and Kaushik *et al.*
  (ICLR 2020) carry verified author initials.
- **Abstract.** Boundary phrases are explicit: no single-defect attribution;
  internally specified (not externally registered) equivalence margin;
  exploratory intervals; a held-out split that is not a sealed independent
  replicate; one additional model pair; no published-baseline reproduction.
- **Statistics wording.** The main benchmark tables report the
  `template_family` primary CI and the pair-level sensitivity CI side by side;
  diagnostic and supplementary tables report family intervals with their
  cluster counts. The GPU supplement table reports family 95% CIs for all
  twelve cells. No pair-level asymptotic $p$ value is used as population-level
  evidence.
- **Status.** Numeric claims and scope are frozen in the manuscript; submission
  remains subject to the real PI's sign-off. No agent submits on the author's
  behalf.
- **Static checks.** Citation keys, figure files, table column counts and
  reference parity were checked by script (`python -m scripts.check_manuscript`).
  No LaTeX compiler (`pdflatex`/`tectonic`) is available on this machine, so the
  package was **not** compiled to PDF here; run the build sequence above in a
  compiler environment before submission and re-check overfull boxes.

## Differences from `papers/readkv_v2_draft/main.tex`

1. **Class/layout:** draft uses `[11pt,a4paper]{article}` with `geometry` and a
   single column; this package uses standard two-column `article` without
   `geometry`, for arXiv compatibility.
2. **Packages:** draft uses `hyperref` with custom `colorlinks`; this package
   uses `natbib` + `hyperref[hidelinks]` and drops `geometry`.
3. **Bibliography:** semantic BibTeX keys + natbib instead of embedded numbered
   `\bibitem`s; metadata corrections as noted above.
4. **Sections:** explicit *Research Questions* (RQ1--RQ5), split *Data and
   Audit*, *Method and Evaluation Protocol*, *Results*, *Discussion*,
   *Limitations*, and *Data Availability*; the GPU supplement is a subsection
   of *Results*.
5. **Tables:** all tables use `booktabs`; wide tables use `table*`. Every main
   $E_{\mathrm{CF}}$ table prints the family primary CI and pair-level
   sensitivity CI together.
6. **Framing:** descriptive version-contrast and failure-boundary study; no
   single-defect causal attribution, no restored mechanism or method claim.
   The GPU supplement adds held-out and extra-pair checks without redefining
   the primary endpoint.
7. **Denominators:** 398 corpus-level must-flip; 46 F1--F4 per cell; 34/45--
   34/46 after the Self threshold; first-token binary proxy with F5/F6 behavior.
8. **Status:** exploratory intervals throughout (8/6/16 families in the
   respective analyses); external-method reproduction gate not passed.
