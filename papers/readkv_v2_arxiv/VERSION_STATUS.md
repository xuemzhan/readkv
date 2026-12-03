# Canonical manuscript status

The canonical source is `main.tex`. The 2026-12-03 release revision corrects the Random K definition and dependent claims, discloses that Appendix A evaluated the v2.1 test split, distinguishes the 24.1 pp sequence contrast from the 21.7 pp within-A11 change, and distinguishes a ratio of means from mean normalized error.

Table 4 includes a/b/b2 denominator sensitivity. The generated AUC sensitivity table includes family bootstrap intervals. The main mapper-level association uses six validation cells. E4 is described as a planned evaluation. The author list retains the five-author PI decision and Xuemin spelling.

The PDF is built from this source with pdfLaTeX and BibTeX. Build and replay commands are in README.md. The manuscript is an exploratory audit preprint. External submission and author approval are handled by the authors.

Audit4 revision adopts the title *Corpus-Version Sensitivity in Paired Counterfactual KV Transfer: A Case Study*. It adds family deletion and margin sensitivity from archived scores, treats F1–F4 as the semantic interpretation subset, and synchronizes local repository test-status documentation. The public remote requires the authors to publish these changes. The revision accepts a restricted exploratory case-study scope. Confirmatory evaluation and single-defect GPU attribution remain outstanding research extensions.

The audit4 revision PDF is `main_audit4.pdf` (18 pages). `main.pdf` is held open by another process and could not be replaced. Use the audit4 PDF or rebuild from the source.
