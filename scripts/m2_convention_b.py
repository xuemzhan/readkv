"""M2: dual-convention sensitivity for the arXiv 2x2 cells and the audit3 mapper cells.

Conventions (PI 2026-12-03, pi_reply_2026-12-03.md):
  a   all pairs; F5 negative-control pairs count as correct by construction (primary).
  b   drop pairs with slice_id == "F5" (sensitivity).
  b2  drop pairs with slice_id in {"F5", "F6"} (extra sensitivity).

Per pair: L_i = 100 * (self dual_i - joint dual_i); L = mean_i L_i (percentage points).
CI: the same procedure as scripts/audit_2x2_ci.py (primary, template_family cluster):
    readkv.stats.bootstrap.cluster_bootstrap(L_list, families, n_resamples=10000, seed=s)
    with seed = calibration seed s (0, 1, 2). Returns (point, low, high).

Self-checks (exit code 1 on failure):
  - convention a reproduces the 12 L point values in papers/readkv_v2_arxiv/main.tex, tab:audit2x2 (0.1 pp);
  - each validation run has exactly 8 template families;
  - arms "self" and "joint" are present and each pair has one record per arm.

STATUS: first execution gave point estimates matching the paper, but CIs were computed with a
different bootstrap (global seed, separate arm resampling) and did not match the paper's CIs.
This version uses the paper's bootstrap; it has not been executed yet.
Run: python scripts/m2_convention_b.py
Output: reports/review/m2_convention_b_sensitivity.json
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from readkv.stats.bootstrap import cluster_bootstrap  # noqa: E402

RUNS = ROOT / "reports" / "runs"
OUT = ROOT / "reports" / "review" / "m2_convention_b_sensitivity.json"

N_BOOT = 10000
N_FAMILIES_EXPECTED = 8

CELLS_2X2 = ["A00", "A01", "A10", "A11"]
SEEDS = [0, 1, 2]

# Values printed in papers/readkv_v2_arxiv/main.tex, tab:audit2x2 (L, pp).
PAPER_L_A = {
    ("A00", 0): 1.7, ("A00", 1): -5.0, ("A00", 2): 3.3,
    ("A01", 0): 26.7, ("A01", 1): 28.3, ("A01", 2): 33.3,
    ("A10", 0): 38.3, ("A10", 1): 23.3, ("A10", 2): 25.0,
    ("A11", 0): 40.0, ("A11", 1): 61.7, ("A11", 2): 40.0,
}

AUDIT3_CELLS = ["audit3_M0_s{seed}", "audit3_M1_s{seed}", "audit3_M2_s{seed}"]


def load_rows(run_id):
    path = RUNS / run_id / "scores.jsonl"
    if not path.exists():
        raise FileNotFoundError(path)
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def family_of(row):
    if "template_family" in row:
        return row["template_family"]
    return re.sub(r"-\d+$", "", row["cluster"])


def keep(slice_id, convention):
    if convention == "a":
        return True
    if convention == "b":
        return slice_id != "F5"
    if convention == "b2":
        return slice_id not in ("F5", "F6")
    raise ValueError(convention)


def per_pair(rows):
    """Return {pair_id: {"self": dual, "joint": dual, "family": f, "slice": s}}."""
    out = {}
    for r in rows:
        if r["arm"] not in ("self", "joint"):
            continue
        rec = out.setdefault(r["pair_id"], {"family": family_of(r), "slice": r["slice_id"]})
        if r["arm"] in rec:
            raise RuntimeError(f"duplicate record for pair {r['pair_id']} arm {r['arm']}")
        rec[r["arm"]] = float(r["dual_correct"])
    incomplete = [p for p, v in out.items() if "self" not in v or "joint" not in v]
    if incomplete:
        raise RuntimeError(f"{len(incomplete)} pairs lack a self or joint record")
    return out


def L_and_ci(pairs, convention, seed):
    kept = [v for v in pairs.values() if keep(v["slice"], convention)]
    L_list = [100.0 * (v["self"] - v["joint"]) for v in kept]
    fams = [v["family"] for v in kept]
    point, lo, hi = cluster_bootstrap(L_list, fams, n_resamples=N_BOOT, seed=seed)
    return {
        "L_pp": round(float(point), 4),
        "ci95_pp": [round(float(lo), 4), round(float(hi), 4)],
        "n_pairs": len(kept),
        "self_dual": round(sum(v["self"] for v in kept) / len(kept), 4),
        "joint_dual": round(sum(v["joint"] for v in kept) / len(kept), 4),
        "n_families": len(set(fams)),
    }


def analyse_run(run_id, seed):
    pairs = per_pair(load_rows(run_id))
    families = {v["family"] for v in pairs.values()}
    if len(families) != N_FAMILIES_EXPECTED:
        raise RuntimeError(f"{run_id}: {len(families)} families, expected {N_FAMILIES_EXPECTED}")
    return {"run_id": run_id, "n_families": len(families),
            "a": L_and_ci(pairs, "a", seed),
            "b": L_and_ci(pairs, "b", seed),
            "b2": L_and_ci(pairs, "b2", seed)}


def main():
    report = {"conventions": {"a": "all pairs", "b": "drop F5", "b2": "drop F5 and F6"},
              "bootstrap": {"n": N_BOOT, "unit": "template family",
                            "method": "readkv.stats.bootstrap.cluster_bootstrap, seed = calibration seed"},
              "cells_2x2": {}, "cells_audit3": {}, "checks": []}
    failures = []

    for cell in CELLS_2X2:
        for seed in SEEDS:
            run_id = f"audit_2x2_{cell}_s{seed}"
            res = analyse_run(run_id, seed)
            report["cells_2x2"][run_id] = res
            paper = PAPER_L_A[(cell, seed)]
            ok = abs(res["a"]["L_pp"] - paper) <= 0.1
            report["checks"].append({"run_id": run_id, "paper_L_pp": paper,
                                     "recomputed_a_L_pp": res["a"]["L_pp"], "match": ok})
            if not ok:
                failures.append(run_id)

    for template in AUDIT3_CELLS:
        for seed in SEEDS:
            run_id = template.format(seed=seed)
            report["cells_audit3"][run_id] = analyse_run(run_id, seed)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("run_id                  L_a      L_b      L_b2     joint_a joint_b")
    for run_id, res in list(report["cells_2x2"].items()) + list(report["cells_audit3"].items()):
        print(f"{run_id:22s} {res['a']['L_pp']:8.3f} {res['b']['L_pp']:8.3f} {res['b2']['L_pp']:8.3f} "
              f"{res['a']['joint_dual']:8.4f} {res['b']['joint_dual']:8.4f}")

    if failures:
        print("CONVENTION-A MISMATCH vs paper:", failures)
        sys.exit(1)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
