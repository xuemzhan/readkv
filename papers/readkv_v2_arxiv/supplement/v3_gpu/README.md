# v3.0 GPU supplement provenance

This directory records the GPU supplement reported in the arXiv manuscript.

- Frozen protocol: `gpu_followup_v3.0.yaml`
- Independent CPU verification: `independent_analysis.json`
- Source GPU study: repository branch `origin/master`, commit `ab827c6`
- Formal cells: 39 (`E1` 30, `E2` 6 cells in one one-shot evaluator, `E5` 3,
  `E6` 3), with aborted and non-authoritative pilot runs retained in the
  source study.
- Model/data provenance and run-level hashes are recorded in the v3 study's
  `reports/runs/v3_*` manifests. The source branch is intentionally separate
  from the current manuscript branch; the manuscript incorporates only the
  summarized, independently checked evidence.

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
