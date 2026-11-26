# v3.0 GPU supplement provenance

This directory records the GPU supplement reported in the arXiv manuscript.

- Frozen protocol: `gpu_followup_v3.0.yaml`
- Independent CPU verification: `independent_analysis.json`
- Authoritative run artifacts: `runs/v3_E2_heldout_s0s1s2`, `runs/v3_E5_affine_s{0,1,2}`,
  `runs/v3_E6_BM-MLP-KD_s{0,1,2}` (each with `config.json`, `metrics.json`,
  `scores.jsonl`, `manifest.json`). Files are LF-normalized so that the
  recorded SHA-256 values reproduce exactly.
- Source GPU study: repository branch `origin/master`, commit `ab827c6`.
  The complete 39-cell study, including the E1 intervention screen, aborted
  runs and the non-authoritative pilot, remains in that branch.
- Formal cells: 39 (`E1` 30, `E2` 6 cells in one one-shot evaluator, `E5` 3,
  `E6` 3). Only the 13 cells reported in the manuscript are packaged here.
- Model/data provenance and run-level hashes are recorded in the v3 study's
  `reports/runs/v3_*` manifests. Verification: 27/30 packaged files match
  their manifest SHA-256 exactly; the only three mismatches are the E5
  `manifest.json` self-reference entries, a known `RunContext.finalize()`
  design artifact already recorded in the v3 G4 review (R2), not a content
  change.

Interpretation boundaries:

1. All intervals are exploratory because the relevant analyses use fewer than
   24 template families.
2. E1 does not identify a single-defect causal contribution. Some nominal
   Panel A variants leave the calibration training file unchanged; the fully
   repaired condition changes multiple properties jointly.
3. E2 uses one fixed held-out split; its three seeds are mapper/calibration
   seeds, not independent test replicates.
4. E5 is one additional model pair and does not establish cross-model
   generalization.
5. E6 is an internal budget-matched control, not a faithful reproduction of a
   published method.
