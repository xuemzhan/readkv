"""Independent CPU verification of the v3.0 GPU study.

Reads raw reports/runs/v3_* from a chosen repository (the v3 study lives on
origin/master, checked out into a sibling worktree).  Recomputes dual
correctness, E_CF and paired mapper contrasts from scores.jsonl; compares them
with metrics.json; writes a compact JSON ledger.  No GPU, no new run data.

Usage:
    python scripts/analyze_v3_gpu.py --source .worktrees/gpu-v3 \
        --output reports/v3_gpu_independent_analysis.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def cluster_interval(values: np.ndarray, families: list[str], seed: int, *, n_boot: int = 10000,
                     other: tuple[np.ndarray, list[str]] | None = None,
                     family_equal: bool = False) -> list[float]:
    """template_family cluster bootstrap; mirrors reproduce.interval conventions."""
    values = np.asarray(values, dtype=float)
    labels = np.asarray(families)
    fam = sorted(set(labels))
    sums = np.array([values[labels == f].sum() for f in fam])
    counts = np.array([(labels == f).sum() for f in fam])

    def draws(s, c, picks):
        if family_equal:
            return (s / c)[picks].mean(axis=1)
        return s[picks].sum(axis=1) / c[picks].sum(axis=1)

    rng = np.random.default_rng(seed)
    if other is None:
        point = float(np.mean(sums / counts) if family_equal else np.mean(values))
        picks = rng.integers(0, len(fam), (n_boot, len(fam)))
        boot = draws(sums, counts, picks)
    else:
        ov, ol = other
        ol = np.asarray(ol)
        ofam = sorted(set(ol))
        os = np.array([ov[ol == f].sum() for f in ofam])
        oc = np.array([(ol == f).sum() for f in ofam])
        point = float(np.mean(sums / counts) if family_equal else np.mean(values))
        if family_equal:
            point -= float(np.mean(os / oc))
        else:
            point -= float(np.mean(ov))
        if len(fam) == len(ofam):
            picks = rng.integers(0, len(fam), (n_boot, 2, len(fam)))
            boot = draws(sums, counts, picks[:, 0, :], ) - draws(os, oc, picks[:, 1, :])
        else:
            a = rng.integers(0, len(fam), (n_boot, len(fam)))
            b = rng.integers(0, len(ofam), (n_boot, len(ofam)))
            boot = draws(sums, counts, a) - draws(os, oc, b)
    lo, hi = np.quantile(boot, (0.025, 0.975))
    return [round(point, 6), round(float(lo), 6), round(float(hi), 6)]


def interval_pair(values: np.ndarray, seed: int, *, n_boot: int = 10000,
                  other: np.ndarray | None = None) -> list[float]:
    values = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    n = len(values)
    point = float(np.mean(values))
    if other is None:
        picks = rng.integers(0, n, (n_boot, n))
        boot = values[picks].mean(axis=1)
    else:
        other = np.asarray(other, dtype=float)
        point -= float(np.mean(other))
        picks = rng.integers(0, n, (n_boot, n))
        boot = values[picks].mean(axis=1) - other[picks].mean(axis=1)
    lo, hi = np.quantile(boot, (0.025, 0.975))
    return [round(point, 6), round(float(lo), 6), round(float(hi), 6)]


def arm_summary(rows: list[dict[str, Any]], arm: str, seed: int) -> dict[str, Any]:
    selected = [r for r in rows if r["arm"] == arm]
    fam = [r["template_family"] for r in selected]
    ecf = np.array([float(r["E_CF"]) for r in selected])
    dual = np.array([float(r["dual_correct"]) for r in selected])
    out = {
        "n": len(selected), "families": len(set(fam)),
        "dual": round(float(dual.mean()), 6),
        "ecf_mean": round(float(ecf.mean()), 6),
        "ecf_family_equal": cluster_interval(ecf, fam, seed, family_equal=True),
        "ecf_sample_weighted": cluster_interval(ecf, fam, seed),
        "ecf_pair": interval_pair(ecf, seed),
    }
    return out


def factorial_contrast(rows: list[dict[str, Any]], arm: str, seed: int) -> dict[str, Any]:
    self_rows = [r for r in rows if r["arm"] == "self"]
    joint_rows = [r for r in rows if r["arm"] == "joint"]
    key = row_key
    sj = {key(r): r for r in self_rows}
    jj = {key(r): r for r in joint_rows}
    common = sorted(set(sj) & set(jj))
    l = np.array([float(sj[k]["dual_correct"]) - float(jj[k]["dual_correct"]) for k in common])
    fam = [k[1] for k in common]
    return {"n": len(common), "families": len(set(fam)), "L": round(float(l.mean()), 6),
            "L_family": cluster_interval(l, fam, seed), "L_pair": interval_pair(l, seed)}


def row_key(r: dict[str, Any]) -> tuple[str, str]:
    return (str(r.get("sample_id") or r["pair_id"]), r["template_family"])


def paired_ecf(rows: list[dict[str, Any]], a: str, b: str, seed: int) -> dict[str, Any]:
    by_arm: dict[str, dict[tuple[str, str], dict[str, Any]]] = {}
    for arm in (a, b):
        by_arm[arm] = {row_key(r): r for r in rows if r["arm"] == arm}
    common = sorted(set(by_arm[a]) & set(by_arm[b]))
    x = np.array([float(by_arm[a][k]["E_CF"]) for k in common])
    y = np.array([float(by_arm[b][k]["E_CF"]) for k in common])
    fam = [k[1] for k in common]
    return {"a": a, "b": b, "n": len(common), "families": len(set(fam)),
            "diff_family_equal": cluster_interval(x, fam, seed, other=(y, fam), family_equal=True),
            "diff_sample_weighted": cluster_interval(x, fam, seed, other=(y, fam)),
            "diff_pair": interval_pair(x, seed, other=y)}


def summarize_e1(root: Path) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for panel in ("A", "B"):
        for seed in range(3):
            variants = {}
            for variant in ("legacy_bundle", "dedup_only", "entity_disjoint_only",
                            "template_disjoint_only", "fully_repaired"):
                stem = f"v3_E1_{panel}_{variant}_s{seed}"
                candidates = [root / stem, root / f"{stem}_r2"]
                run = next((p for p in candidates if (p / "scores.jsonl").exists()), None)
                if run is None:
                    variants[variant] = {"status": "NO_SCORES"}
                    continue
                cfg = read_json(run / "config.json")
                rows = read_rows(run / "scores.jsonl")
                variants[variant] = {
                    "run": run.name,
                    "data_task_change": bool(cfg.get("metadata", {}).get("data_task_change", False)),
                    "train_hash": cfg["experiment_config"]["input_sha256"]["train"],
                    "val_hash": cfg["experiment_config"]["input_sha256"]["val"],
                    "self": arm_summary(rows, "self", seed),
                    "joint": arm_summary(rows, "joint", seed),
                    "L": factorial_contrast(rows, "self", seed),
                }
            out[f"{panel}_{seed}"] = variants
    return out


def summarize_e2(root: Path) -> dict[str, Any]:
    run = root / "v3_E2_heldout_s0s1s2"
    rows = read_rows(run / "scores.jsonl")
    metrics = read_json(run / "metrics.json")
    cells: dict[str, Any] = {}
    for mapper in ("affine", "kd_only"):
        for seed in range(3):
            selected = [r for r in rows if r["mapper"] == mapper and r["seed"] == seed]
            fam = [r["template_family"] for r in selected]
            ecf = np.array([float(r["E_CF"]) for r in selected])
            dual = np.array([float(r["dual_correct"]) for r in selected])
            cells[f"{mapper}_{seed}"] = {
                "n": len(selected), "families": len(set(fam)),
                "dual": round(float(dual.mean()), 6),
                "ecf_family_equal": cluster_interval(ecf, fam, seed, family_equal=True),
                "ecf_sample_weighted": cluster_interval(ecf, fam, seed),
                "ecf_pair": interval_pair(ecf, seed),
                "metric_ecf_mean": next(c["E_CF"]["mean"] for c in metrics["cells"]
                                        if c["mapper"] == mapper and c["seed"] == seed),
            }
    pairs: dict[str, Any] = {}
    for seed in range(3):
        selected = [r for r in rows if r["seed"] == seed
                    and r["mapper"] in ("affine", "kd_only")]
        # matched on pair_id and family; mapper rows share the same test pairs per seed
        a = {(r["pair_id"], r["template_family"]): r for r in selected if r["mapper"] == "affine"}
        b = {(r["pair_id"], r["template_family"]): r for r in selected if r["mapper"] == "kd_only"}
        common = sorted(set(a) & set(b))
        x = np.array([float(a[k]["E_CF"]) for k in common])
        y = np.array([float(b[k]["E_CF"]) for k in common])
        fam = [k[1] for k in common]
        dl = np.array([float(a[k]["dual_correct"]) - float(b[k]["dual_correct"]) for k in common])
        pairs[str(seed)] = {
            "n": len(common), "families": len(set(fam)),
            "affine_minus_kd_ecf_family": cluster_interval(x, fam, seed, other=(y, fam), family_equal=True),
            "affine_minus_kd_dual_family": cluster_interval(dl, fam, seed, family_equal=True),
        }
    return {"cells": cells, "paired_affine_minus_kd": pairs}


def summarize_e5(root: Path) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for seed in range(3):
        run = root / f"v3_E5_affine_s{seed}"
        rows = read_rows(run / "scores.jsonl")
        arms = {}
        for arm in ("self", "joint", "k_only", "v_only", "control:mismatch", "control:zero", "control:random"):
            arms[arm] = arm_summary(rows, arm, seed)
        contrasts = {f"joint_minus_{arm}": paired_ecf(rows, "joint", arm, seed)
                     for arm in ("k_only", "v_only", "control:mismatch", "control:zero", "control:random")}
        out[str(seed)] = {"arms": arms, "contrasts": contrasts,
                          "L": factorial_contrast(rows, "self", seed)}
    return out


def summarize_e6(root: Path) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for seed in range(3):
        run = root / f"v3_E6_BM-MLP-KD_s{seed}"
        rows = read_rows(run / "scores.jsonl")
        cfg = read_json(run / "config.json")
        out[str(seed)] = {
            "trainable_params": cfg.get("trainable_params"),
            "self": arm_summary(rows, "self", seed),
            "joint": arm_summary(rows, "joint", seed),
            "L": factorial_contrast(rows, "self", seed),
        }
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, required=True, help="repository containing reports/runs/v3_*")
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    root = args.source / "reports" / "runs"
    result = {
        "source": str(args.source), "note": "recomputed from scores.jsonl; no GPU and no new data",
        "E1": summarize_e1(root), "E2": summarize_e2(root),
        "E5": summarize_e5(root), "E6": summarize_e6(root),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
