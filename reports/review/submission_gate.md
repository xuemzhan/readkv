# Paper Submission Gate — `papers/readkv_v2_arxiv/main.tex`

Generated 2026-11-26. This gate checks mechanical consistency only. It does **not** replace the real PI's scientific sign-off and does **not** authorize submission by an agent.

## Verdict: CONDITIONAL

No hard blockers. Mechanical checks pass; the conditions below must be cleared by the PI before submission.

| # | Check | Status | Evidence / note |
|---|---|---|---|
| 1 | Evidence ledger | pass | `paper_evidence_ledger.json` verdict PASS; 22 exact_match, 2 rounding_ok, 3 scope_ok, zero blocking statuses |
| 2 | Cross-model review | warn | Automated/LLM review is a criticism generator, not an acceptance gate. Current reviews are same-family; independent human review is still required. |
| 3 | Citation verification | warn | 19/19 structural parity; `kapoor2023` (Narayanan A., DOI, vol/issue/pages) and `kaushik2020` (Kaushik D.) fixed. Full-text/DOI lookup for all entries not available locally. |
| 4 | Reproducibility | pass | 13 core v2 runs and 7 packaged v3 runs exist with config/metrics/scores; packed v3 files LF-normalized; 27/30 manifest hashes match, 3 E5 self-references are documented schema artifact (v3 G4 R2). |
| 5 | Contribution gate (§10) | pass | Negative/boundary study; (1)(2) withdrawn, (3) withheld; no mechanism or method-gain claim. |
| 6 | Negative-result disclosure | pass | Dual collapse, kd gap, seed-1 magnitude sensitivity, non-uniform TOST, E1 non-identifiability, held-out E_CF CIs crossing zero, BM worse dual all in main text. |
| 7 | TMLR identity | warn | This file is the named arXiv preprint. Anonymity and LLM-use disclosure apply to the separate TMLR package, not this file. |
| 8 | Human sign-off | warn | Prior PI sign-offs predate this revision. Real PI must sign off and submit personally; no agent submits. |
| 9 | Format / length | warn | Static checks pass; no local TeX compiler, so no compiled PDF and no visual overfull-box check. |

## Conditions to clear before submission

1. Real PI reviews and signs off on the revised text, including the GPU supplement and all scope qualifiers.
2. Verify all 19 references against arXiv/Crossref full-text records (two metadata errors already fixed; structural parity is complete).
3. Compile with `pdflatex`/`bibtex` (or `latexmk`) and visually inspect for overfull boxes, especially the wide tables (`tab:datafix`, `tab:control-test`, `tab:seqdiff`, `tab:gpu-supplement`) and figure widths.
4. Obtain at least one independent human review; treat automated review only as criticism generation.

## Notes

- `CONDITIONAL` means mechanical checks pass with warnings. It is **not** a scientific acceptance and does not authorize agent submission.
- The complete 39-cell GPU study remains on the separate `origin/master` branch; the 13 cells reported in the paper are packaged under `supplement/v3_gpu/runs/`.
- The evidence ledger reports zero hidden-negative flags, but that is a check performed by the same automated pipeline; the PI should independently confirm that unfavorable results remain visible in the main text.
