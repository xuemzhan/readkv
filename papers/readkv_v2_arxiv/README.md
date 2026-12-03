# ReadKV arXiv manuscript

The canonical source is `main.tex`. The current revision describes an exploratory benchmark audit and retains the earlier v2.1 test evaluation in Appendix A, with its split and seed provenance disclosed.

Random K replaces mapped keys with moment-matched Gaussian draws and retains mapped values. The manuscript restricts its interpretation accordingly. Table 4 reports denominator sensitivity, and the AUC sensitivity table reports changes when F5 and F6 are excluded.

## Build

Run in this directory with pdfLaTeX and BibTeX.

```powershell
pdflatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```

Include `main.tex`, `main.bbl`, `references.bib`, `audit2_tables.tex`, `auc_sensitivity_rows.tex`, `audit4_sensitivity_rows.tex`, and `figures/*.pdf` in the source submission. The `supplement/v3_gpu` directory contains the exploratory Appendix A provenance.

## Replay

From the repository root, install the project dependencies and run the following commands.

```powershell
python -m scripts.audit4_sensitivity
python -m scripts.audit2_verify
python -m scripts.check_manuscript
python -m scripts.arxiv_auc_sensitivity --check
python scripts/m2_convention_b.py
```

The first command checks the archived audit2 results and generated macros. The AUC command regenerates the sensitivity estimates from `papers/readkv_v2_tmlr_anonymous/evaluation.json` and verifies the table. The M2 command recomputes paired family bootstrap intervals from `reports/runs/audit_2x2_*` and the named audit3 runs. Historical numeric artifacts retain their run identifiers.

The paper covers one synthetic model pair in its main analysis, six to eight families per seed, and remaining template overlap. All intervals are exploratory. The separate audit3 detailed draft remains outside this manuscript's main evidence.

Audit4 adds leave-one-family ranges on all pairs and F1–F4, margin sensitivity with Holm adjustment, and a dated Appendix A test provenance statement. These diagnostics strengthen the case-study reporting. New structure-independent confirmation, controlled calibration refits, repeated Random K draws and matched optimisation experiments remain future work.

The audit4 revision PDF is `main_audit4.pdf` (18 pages). `main.pdf` is held open by another process and could not be replaced. Use the audit4 PDF or rebuild from the source.
