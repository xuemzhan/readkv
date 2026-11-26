# Paper Evidence Ledger — `papers/readkv_v2_arxiv/main.tex`

Generated 2026-11-26. Method: transcribe frozen artifacts only; per-pair diagnostics independently verified by `scripts/analyze_v3_gpu.py` on CPU. No statistical value was recomputed for this ledger.

## Verdict: PASS

Status counts: exact_match 22, rounding_ok 2, scope_ok 3; no `no_evidence`, `config_mismatch`, `aggregation_mismatch`, `speculation`, `scope_overclaim` or `hidden_negative` item.

## Claim-by-claim table

| ID | Location | Claim (short) | Type | Status | Evidence |
|---|---|---|---|---|---|
| C01 | abstract | 18 degenerate pairs; ≥15 overlap groups | quantitative | exact_match | `data/tasks/manifest.json` + `reports/data/data_fix_report.md` |
| C02 | abstract | L −5.0–3.3 pp vs 23.3–61.7 pp | quantitative | exact_match | `reports/audit_2x2_l_ci.json`, `audit_2x2_formal_summary.json` |
| C03 | abstract, §v3gpu | E_CF ≤ mismatch/zero, ≈ random; seed-0 p₂=0.010 | comparison | rounding_ok | `reports/audit_reanalysis.json` p=0.00986; unadjusted stated |
| C04 | abstract, §controltest | δ=2 equivalence seed 1 all, seed 2 random | comparison | exact_match | `configs/prereg/equivalence_margin_v2.9.yaml`, `audit_reanalysis.json` |
| C05 | abstract, §metricvalid | ρ −0.436 vs +0.435; sign reverses per seed | comparison | exact_match | `audit_reanalysis.json`; per-seed ρ recomputed from scatter |
| C06 | abstract, §seqscore | 21.7 pp drop (61.7→40.0) | quantitative | exact_match | `docs/audit/reanalysis_results.md` E7 |
| C07 | abstract, §v3gpu | held-out affine .280/.367/.320 vs kd .763/.593/.667 | quantitative | exact_match | `reports/v3_gpu_independent_analysis.json` E2 |
| C08 | abstract, §v3gpu | extra pair dual .150/.183/.167 | quantitative | exact_match | `v3_gpu_independent_analysis.json` E5 |
| C09 | abstract, §v3gpu | BM dual .217/.367/.217, E_CF 8.217/8.593/9.499 | quantitative | exact_match | `v3_gpu_independent_analysis.json` E6 |
| C10 | abstract, §v3gpu | no single-defect causal attribution | scope | scope_ok | §v3gpu interpretation paragraph |
| C11 | §e0 | E0 cosine 1.0, KL 0, EM .975, 2.2e−16 | quantitative | exact_match | `reports/runs/e0_clean_mvp_seed0/metrics.json` |
| C12 | tab:cleanmvp | clean affine E_CF + dual | quantitative | exact_match | `reports/bootstrap_summary.json` |
| C13 | tab:cleankd | kd E_CF + dual | quantitative | exact_match | `reports/bootstrap_summary.json` |
| C14 | tab:control-test | 9 paired differences + TOST | quantitative | exact_match | `reports/audit_reanalysis.json` E3 |
| C15 | tab:scale | ratio 0.32→0.80–0.90 | quantitative | exact_match | `reports/audit_reanalysis.json` E4 |
| C16 | tab:rank | per-seed descriptive ρ | quantitative | exact_match | `audit_reanalysis.json` E4 scatter |
| C17 | tab:audit2x2 | 12 cell L values | quantitative | exact_match | `reports/audit_2x2_l_ci.json` |
| C18 | seq tables | primary + reading contrasts | quantitative | exact_match | `docs/audit_seq_statistical_interpretation.md` |
| C19 | extended seq tables | all-60/8-family extension | quantitative | exact_match | `docs/audit/reanalysis_results.md` E7 |
| C20 | tab:gpu-supplement | 12 supplementary cells + CIs | quantitative | exact_match | `v3_gpu_independent_analysis.json` E2/E5/E6 |
| C21 | §stats | ~7.4M coefficients vs 7,340,032 params | quantitative | rounding_ok | AffineMapper shape; `configs/eval.yaml` |
| C22 | limitations | real=0 | scope | exact_match | `data/tasks/manifest.json` |
| C23 | §v3gpu | held-out ≠ sealed replicate | scope | scope_ok | `gpu_followup_v3.0.yaml` E2 |
| C24 | §v3gpu | reproduction gate NOT PASSED | scope | scope_ok | `docs/decisions/v3_baseline_spec.md` |
| C25 | intro, conclusion | contributions withdrawn/withheld | scope | scope_ok | `final_boundary_study_signoff.md` |

## Lipton four pathologies (arXiv:1807.03341)

- **Explanation vs speculation:** no flag. Interpretation stays at bundle-level version sensitivity; §v3gpu explicitly declines causal decomposition and does not promote local diagnostics to mechanism.
- **Gain source:** no flag. The paper is a negative/boundary study; the legacy-corpus defects are disclosed and the version contrast is the evidence, not a claimed method gain.
- **Mathiness:** no flag. `g`, `D`, `E_CF`, `L` and normalized `E_CF` all correspond to computed quantities.
- **Terminology misuse:** no flag. `gap`, `transfer_broken`, `exploratory` follow `configs/prereg/**`; the term "sealed" was replaced throughout by "previously unevaluated held-out split".

## Hidden-negative audit

No flag. Unfavorable evidence is disclosed in the main text: dual collapse, kd nonzero gap, seed-1 21.7 pp magnitude sensitivity, non-uniform TOST, E1 non-identifiability, held-out E_CF family CIs crossing zero, and the budget-matched control's worse dual correctness.

## Notes for the gate

- Source evidence files all exist (13/13 checked, including the arXiv supplement copies).
- `p2=0.010` is a display rounding of 0.00986 and the text explicitly calls it uncorrected/exploratory.
- The six vector figures referenced by `main.tex` all exist under `papers/readkv_v2_arxiv/figures/`.
- All 19 citation keys resolve; no `n1`–`n9` residue.
