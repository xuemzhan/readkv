"""audit3 CPU 分析：从 scores.jsonl 重建 §6 全部表（不手写数字）。

`docs/audit/GPU_experiment_plan_audit2.md` §6 + prereg `configs/prereg/gpu_followup_v4.0.yaml`
（prereg v4.0 **已冻结**，2026-12-02，D10+D11；本脚本只读，不做科学判定，不判定 §7 分支，不改冻结判据）。

输入：`reports/runs/audit3_*`（每格 scores.jsonl + metrics.json + config.json + manifest.json）；
M0 复用 `reports/runs/audit_2x2_A11_s*`（先核验指纹；§3.5 不重跑，仅 fingerprint check）；
E3 K3/K4 优先从给定 `--archived-v3` 目录做锁定重分析（归档 v3 E2 分数；只重分析不调参）；
E4 密封集 `audit3_sealed_*`。

统计（§3.1 + §6 统一约定）：
- template_family 簇级 bootstrap 95%（10,000 次）；pair-level 作敏感性；
- **逐 seed，绝不 pool seeds**；族数 <24 `exploratory=true`；
- 主端点 Joint dual（L=Self−Joint pp）；E_CF、d_A/d_B、方向一致率、R²、参数量、拟合时间为次端点；
- M3 λ 曲线 + CV-selected λ + oracle λ（**oracle 标 diagnostic=true，不作选择依据**）；
- M4 校准规模曲线；E1 逐层 R²（从 run 的 metrics/config 重构诊断取，§3.2 无 R² 字段）；
- E4 主端点 kd−affine Joint dual 差 + 族聚类 95% CI；自锚点只算一次在表中重复展示。

用法： python -m scripts.audit3_analysis --runs-root reports/runs --out reports/audit3_reanalysis.json
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import numpy as np

from readkv.mapper.audit3 import LAM_GRID
from readkv.stats.bootstrap import cluster_bootstrap, paired_bootstrap

ROOT = Path(__file__).resolve().parents[1]
N_BOOT = 10_000
SELF_THRESHOLD = 0.1
EXPLORATORY_MIN_FAMILIES = 24

# §3.2 强制逐对字段
SCHEMA_FIELDS: tuple[str, ...] = (
    "pair_id", "sample_id", "sample_hash", "version_tag", "split", "slice_id",
    "template_family", "cluster", "arm", "seed",
    "token_len_A", "token_len_B", "cache_seq_len_A", "cache_seq_len_B",
    "g_self_A", "g_self_B", "g_trans_A", "g_trans_B",
    "correct_A", "correct_B", "pred_A", "pred_B", "correct_doc_A", "correct_doc_B",
    "D_self", "D_trans", "E_CF", "normalized_E_CF", "dual_correct",
    "flip_consistency", "evaluable",
    "lam", "mapper", "control", "head_perm_seed", "n_train_pairs",
    "params", "fit_seconds", "note",
)


def rnd(x: Any, nd: int = 6) -> Any:
    if isinstance(x, (list, tuple)):
        return [rnd(v, nd) for v in x]
    if isinstance(x, (int, float, np.floating, np.integer)) and not isinstance(x, bool):
        v = float(x)
        return round(v, nd) if np.isfinite(v) else None
    return x


def load_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_schema(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    """§3.2 schema 完整性：每行必须含全部 39 字段。返回缺失列表。"""
    problems: list[str] = []
    for i, r in enumerate(rows):
        missing = [f for f in SCHEMA_FIELDS if f not in r]
        if missing:
            problems.append(f"row {i} (pair={r.get('pair_id')}, arm={r.get('arm')}): missing {missing}")
    return problems


def family_of(r: Mapping[str, Any]) -> str:
    if r.get("template_family"):
        return str(r["template_family"])
    if r.get("cluster"):
        return derive_template_family(str(r["cluster"]))
    return str(r.get("pair_id") or "")


def _base_structure(family: str) -> str:
    parts = str(family).split("-")
    if parts and parts[-1] in ("A", "B", "C", "D", "P", "R"):
        return "-".join(parts[:-1])
    return str(family)


def derive_template_family(cluster: str) -> str:
    """audit_2x2 cluster（val-S-F1-city-C-006）-> template_family（S-F1-city-C）。"""
    s = str(cluster)
    for pref in ("val-", "train-", "test-", "probe-"):
        if s.startswith(pref):
            s = s[len(pref):]
            break
    parts = s.split("-")
    if parts and parts[-1].isdigit():
        parts = parts[:-1]
    return "-".join(parts)


# ---------------------------------------------------------------------------
# cluster bootstrap + pair-level sensitivity
# ---------------------------------------------------------------------------

def interval(values: Sequence[float], clusters: Sequence[str], *, n_boot: int = N_BOOT, seed: int = 0) -> dict[str, Any]:
    vals = [float(v) for v in values]
    if not vals:
        return {"point": None, "ci95_family": [None, None], "n_families": 0, "n_pairs": 0}
    point, lo, hi = cluster_bootstrap(vals, [str(c) for c in clusters], n_resamples=n_boot, seed=seed)
    return {"point": rnd(point), "ci95_family": [rnd(lo), rnd(hi)],
            "n_families": len(set(str(c) for c in clusters)), "n_pairs": len(vals)}


def pair_interval(values: Sequence[float], *, n_boot: int = N_BOOT, seed: int = 0) -> dict[str, Any]:
    vals = [float(v) for v in values]
    if not vals:
        return {"point": None, "ci95_pair": [None, None], "n_pairs": 0}
    point, lo, hi = paired_bootstrap(vals, n_resamples=n_boot, seed=seed)
    return {"point": rnd(point), "ci95_pair": [rnd(lo), rnd(hi)], "n_pairs": len(vals)}


def _with_sensitivity(values: Sequence[float], clusters: Sequence[str], *, seed: int) -> dict[str, Any]:
    out = interval(values, clusters, seed=seed)
    out["pair_level_sensitivity"] = pair_interval(values, seed=seed)
    out["exploratory"] = out["n_families"] < EXPLORATORY_MIN_FAMILIES
    return out


# ---------------------------------------------------------------------------
# 单格汇总（从逐对 scores 重算）
# ---------------------------------------------------------------------------

def _paired_by_pair(rows: Sequence[Mapping[str, Any]], arm_a: str, arm_b: str | None = None
                    ) -> list[tuple[Mapping[str, Any], Mapping[str, Any]]]:
    idx: dict[tuple[str, str], Mapping[str, Any]] = {}
    transfer_arm = arm_b
    for r in rows:
        arm = str(r.get("arm"))
        idx[(str(r.get("pair_id")), arm)] = r
        if transfer_arm is None and arm not in (arm_a, "identity"):
            transfer_arm = arm
    out = []
    for (pid, arm), r in idx.items():
        if arm != arm_a:
            continue
        other = idx.get((pid, transfer_arm)) if transfer_arm else None
        if other is not None:
            out.append((r, other))
    return out


def cell_metrics(rows: Sequence[Mapping[str, Any]], *, seed: int = 0) -> dict[str, Any]:
    """一格的 Joint dual / Self dual / L / E_CF / d_A / d_B / 方向一致率 / coverage。"""
    self_rows = [r for r in rows if r.get("arm") == "self"]
    paired = _paired_by_pair(rows, "self")
    fam = [family_of(j) for _, j in paired]
    self_fam = [family_of(s) for s, _ in paired]
    dual_joint = [float(j["dual_correct"]) for _, j in paired]
    dual_self = [float(s["dual_correct"]) for s, _ in paired]
    ecf = [float(j["E_CF"]) for _, j in paired]
    norm_ecf = [float(j["normalized_E_CF"]) for _, j in paired if j.get("normalized_E_CF") is not None]
    dA = [float(j["correct_doc_A"]) for _, j in paired if j.get("correct_doc_A") is not None]
    dB = [float(j["correct_doc_B"]) for _, j in paired if j.get("correct_doc_B") is not None]
    evaluable = [bool(j.get("evaluable")) for _, j in paired]
    flips = [bool(j["flip_consistency"]) for _, j in paired
             if j.get("evaluable") and j.get("flip_consistency") is not None]
    L_deltas = [float(s["dual_correct"]) - float(j["dual_correct"]) for s, j in paired]
    n_families = len(set(fam))
    out: dict[str, Any] = {
        "n_pairs": len(paired), "n_families": n_families,
        "exploratory": n_families < EXPLORATORY_MIN_FAMILIES,
        "self_dual": _with_sensitivity(dual_self, self_fam, seed=seed),
        "joint_dual": _with_sensitivity(dual_joint, fam, seed=seed),
        "E_CF": _with_sensitivity(ecf, fam, seed=seed),
        "normalized_E_CF_mean": rnd(float(np.mean(norm_ecf)) if norm_ecf else None),
        "d_A": rnd(float(np.mean(dA)) if dA else None),
        "d_B": rnd(float(np.mean(dB)) if dB else None),
        "sign_agreement": rnd(float(np.mean(flips)) if flips else None),
        "n_sign_evaluable": len(flips),
        "coverage": rnd(float(np.mean(evaluable)) if evaluable else None),
        "L_self_minus_joint_pp": _with_sensitivity([100.0 * x for x in L_deltas], fam, seed=seed),
        "n_self_rows": len(self_rows),
    }
    return out


def corr_and_permutation(x: Sequence[float], y: Sequence[float], labels: Sequence[str],
                         *, n_perm: int = 1000, seed: int = 0) -> dict[str, Any]:
    """corr(D_trans, D_self) + 族内置换 null（shuffle D_trans within family）。"""
    xa = np.asarray(x, float); ya = np.asarray(y, float)
    labs = np.asarray([str(l) for l in labels])
    def pearson(a, b):
        if a.std() == 0 or b.std() == 0 or a.size < 2:
            return float("nan")
        return float(np.corrcoef(a, b)[0, 1])
    def sign_agree(a, b):
        m = np.abs(a) >= SELF_THRESHOLD
        return float(np.mean(np.sign(b[m]) == np.sign(a[m]))) if m.sum() else float("nan")
    obs_corr = pearson(xa, ya); obs_sign = sign_agree(xa, ya)
    rng = np.random.default_rng(seed)
    fams = sorted(set(labs))
    null_c, null_s = [], []
    for _ in range(n_perm):
        yp = ya.copy()
        for f in fams:
            ii = np.where(labs == f)[0]
            yp[ii] = ya[rng.permutation(ii)]
        c = pearson(xa, yp); s = sign_agree(xa, yp)
        if np.isfinite(c): null_c.append(c)
        if np.isfinite(s): null_s.append(s)
    def pval(null, obs):
        null = np.asarray(null, float)
        return float((1 + np.sum(null >= obs)) / (1 + len(null))) if len(null) and np.isfinite(obs) else None
    return {"corr_Dtrans_Dself": rnd(obs_corr), "sign_agreement": rnd(obs_sign),
            "corr_perm_p": rnd(pval(null_c, obs_corr)), "sign_perm_p": rnd(pval(null_s, obs_sign)),
            "n_perm": n_perm}


# ---------------------------------------------------------------------------
# 格发现
# ---------------------------------------------------------------------------

def discover_cells(runs_root: Path, prefix: str) -> list[dict[str, Any]]:
    cells = []
    if not runs_root.exists():
        return cells
    for d in sorted(runs_root.iterdir()):
        if not d.is_dir() or not d.name.startswith(prefix):
            continue
        scores = d / "scores.jsonl"
        if not scores.exists():
            continue
        rows = load_rows(scores)
        metrics = load_json(d / "metrics.json") if (d / "metrics.json").exists() else {}
        config = load_json(d / "config.json") if (d / "config.json").exists() else {}
        cells.append({"run_id": d.name, "dir": d, "rows": rows, "metrics": metrics, "config": config})
    return cells


def _exp_config(cell: Mapping[str, Any]) -> Mapping[str, Any]:
    cfg = cell.get("config", {})
    return cfg.get("experiment_config", cfg)


def _seed_of(cell: Mapping[str, Any]) -> int:
    m = cell.get("metrics", {})
    if isinstance(m.get("seed"), int):
        return int(m["seed"])
    cfg = cell.get("config", {})
    if isinstance(cfg.get("seed"), int):
        return int(cfg["seed"])
    rows = cell.get("rows", [])
    if rows and isinstance(rows[0].get("seed"), int):
        return int(rows[0]["seed"])
    return -1


# ---------------------------------------------------------------------------
# M0 指纹核验（复用 A11；§3.5 不重跑）
# ---------------------------------------------------------------------------

def verify_m0_fingerprint(run_dir: Path, seed: int) -> dict[str, Any]:
    out: dict[str, Any] = {"run_id": run_dir.name, "seed": seed, "verified": False, "checks": {}}
    cfg = load_json(run_dir / "config.json") if (run_dir / "config.json").exists() else {}
    scores = run_dir / "scores.jsonl"
    checks = {
        "config_exists": bool(cfg),
        "scores_exists": scores.exists(),
        "manifest_exists": (run_dir / "manifest.json").exists(),
        "metrics_exists": (run_dir / "metrics.json").exists(),
        "zero_re_prefill": bool(cfg.get("zero_re_prefill", False)),
        "input_sha256_present": bool((cfg.get("experiment_config", {}) or {}).get("input_sha256")
                                     or cfg.get("experiment_config", {}).get("input_sha256")),
        "seed_match": int(cfg.get("seed", -1)) == seed,
    }
    metrics = load_json(run_dir / "metrics.json") if (run_dir / "metrics.json").exists() else {}
    checks["n_train_120"] = int(metrics.get("n_train", 0)) == 120
    out["checks"] = checks
    out["verified"] = all(checks.values())
    return out


def _m0_rows(run_dir: Path, seed: int) -> list[dict[str, Any]]:
    """audit_2x2 schema -> §3.2 兼容最小映射（M0 重分析）。"""
    rows = load_rows(run_dir / "scores.jsonl")
    out = []
    for r in rows:
        fam = r.get("template_family") or derive_template_family(str(r.get("cluster", "")))
        out.append({
            **r,
            "template_family": fam, "seed": seed,
            "correct_doc_A": r.get("correct_doc_A"), "correct_doc_B": r.get("correct_doc_B"),
        })
    # audit_2x2 无 correct_doc_A/B；从 g_trans + gold 重算（无则 None）
    for r in out:
        if r.get("correct_doc_A") is None and "g_trans_A" in r:
            r["correct_doc_A"] = _correct_from_g(float(r["g_trans_A"]), r.get("correct_A", "A"))
        if r.get("correct_doc_B") is None and "g_trans_B" in r:
            r["correct_doc_B"] = _correct_from_g(float(r["g_trans_B"]), r.get("correct_B", "B"))
    return out


def _correct_from_g(g: float, correct: Any) -> bool:
    label = str(correct).strip().upper()
    if label in ("A/B", "B/A", "A&B", "A AND B", "BOTH"):
        return True
    pred = "A" if g >= 0 else "B"
    return pred == ("A" if label.startswith("A") and not label.startswith("B") else "B")


# ---------------------------------------------------------------------------
# E1
# ---------------------------------------------------------------------------

def build_e1(runs_root: Path, *, n_boot: int = N_BOOT) -> dict[str, Any]:
    out: dict[str, Any] = {"table": [], "note": "E1 管线正/负控制；C1/C2/C3 × 3 置换 seed；"
                                                "不 pool；exploratory = 族数<24；不做分支判定。"}
    for cell_name in ("C1", "C2", "C3"):
        cells = discover_cells(runs_root, f"audit3_{cell_name}")
        for cell in cells:
            seed = _seed_of(cell)
            m = cell_metrics(cell["rows"], seed=seed)
            metrics = cell["metrics"]; exp = _exp_config(cell)
            recon = metrics.get("reconstruction_r2") or exp.get("reconstruction_r2") or {}
            gate = metrics.get("technical_gate", {})
            max_ecf = max((float(r["E_CF"]) for r in cell["rows"] if r.get("arm") == "joint"), default=None)
            out["table"].append({
                "cell": cell_name, "run_id": cell["run_id"], "seed": seed,
                "head_perm_seed": exp.get("head_perm_seed", cell["rows"][0].get("head_perm_seed") if cell["rows"] else None),
                "control": exp.get("control"), "mapper": exp.get("mapper"),
                "head_perm": exp.get("head_perm"),
                **m,
                "max_abs_E_CF": rnd(max_ecf),
                "reconstruction_r2_median": recon.get("median_r2"),
                "reconstruction_r2_min": recon.get("min_r2"),
                "reconstruction_r2_per_layer": recon.get("per_layer"),
                "identity_anchor_abs_diff": gate.get("anchor_abs_diff"),
                "identity_error": rnd(max_ecf),   # C1 恒等误差（最大 |E_CF|）
                "zero_re_prefill": bool(metrics.get("zero_re_prefill", exp.get("zero_re_prefill", False))),
                "params": int(cell["rows"][0].get("params", 0)) if cell["rows"] else None,
                "fit_seconds": cell["rows"][0].get("fit_seconds") if cell["rows"] else None,
            })
    out["n_cells"] = len(out["table"])
    return out


# ---------------------------------------------------------------------------
# E2
# ---------------------------------------------------------------------------

E2_M_CELLS = ("M0", "M1", "M2", "M3", "M4", "M5", "M6")


def build_e2(runs_root: Path, *, n_boot: int = N_BOOT) -> dict[str, Any]:
    out: dict[str, Any] = {"ablation_table": [], "M3_lambda_curve": None, "M4_scale_curve": None,
                           "M0_fingerprint": None, "note": "E2；M0 复用 A11 需指纹；M3 oracle=diagnostic；不做判定。"}
    # ---- M0 复用 A11 ----
    m0_entries = []
    m0_fp = []
    for seed in (0, 1, 2):
        d = runs_root / f"audit_2x2_A11_s{seed}"
        if not d.exists():
            continue
        fp = verify_m0_fingerprint(d, seed); m0_fp.append(fp)
        rows = _m0_rows(d, seed)
        m = cell_metrics(rows, seed=seed)
        m0_entries.append({"cell": "M0", "run_id": d.name, "seed": seed, "mapper": "affine_per_head",
                           "lam": 1e-3, "n_train": 120, "reuse": "authoritative A11",
                           "fingerprint_verified": fp["verified"], **m,
                           "params": rows[0].get("params"), "fit_seconds": rows[0].get("fit_seconds")})
    out["M0_fingerprint"] = m0_fp
    out["ablation_table"].extend(m0_entries)

    # ---- M1..M6 ----
    for mcell in E2_M_CELLS[1:]:
        prefix = f"audit3_{mcell}"
        cells = discover_cells(runs_root, prefix)
        for cell in cells:
            seed = _seed_of(cell)
            m = cell_metrics(cell["rows"], seed=seed)
            metrics = cell["metrics"]; exp = _exp_config(cell)
            recon = metrics.get("reconstruction_r2") or exp.get("reconstruction_r2") or {}
            out["ablation_table"].append({
                "cell": mcell, "run_id": cell["run_id"], "seed": seed,
                "mapper": exp.get("mapper"), "lam": cell["rows"][0].get("lam") if cell["rows"] else None,
                "n_train": cell["rows"][0].get("n_train_pairs") if cell["rows"] else None,
                "control": exp.get("control"), "target_mode": metrics.get("target_mode", exp.get("target_mode")),
                **m,
                "params": int(cell["rows"][0].get("params", 0)) if cell["rows"] else None,
                "fit_seconds": cell["rows"][0].get("fit_seconds") if cell["rows"] else None,
                "reconstruction_r2_median": recon.get("median_r2"),
                "reconstruction_r2_min": recon.get("min_r2"),
                "cond_diagnostic": (metrics.get("fit_info", {}) or {}).get("cond_over_1e8")
                                   or (metrics.get("fit_info", {}) or {}).get("fullwidth_diagnostics"),
                # §6 E2 附带 CPU 诊断
                "per_head_identity_deviation": metrics.get("per_head_identity_deviation"),
                "cross_head_r2_matrix_V": metrics.get("cross_head_r2_matrix_V"),
            })
    out["ablation_table"].sort(key=lambda r: (r["cell"], r["seed"]))

    # ---- M3 λ 曲线（CV vs oracle 诊断） ----
    m3 = discover_cells(runs_root, "audit3_M3")
    out["M3_lambda_curve"] = build_m3_lambda_curve(m3, n_boot=n_boot)
    # ---- M4 规模曲线 ----
    m4 = discover_cells(runs_root, "audit3_M4")
    out["M4_scale_curve"] = build_m4_scale_curve(m4, n_boot=n_boot)
    # ---- M5 target_mode ----
    m5 = discover_cells(runs_root, "audit3_M5")
    out["M5_target_modes"] = sorted({str(_exp_config(c).get("target_mode") or c["metrics"].get("target_mode"))
                                     for c in m5} - {"None"})
    return out


def build_m3_lambda_curve(m3_cells: Sequence[Mapping[str, Any]], *, n_boot: int = N_BOOT) -> dict[str, Any]:
    """M3 λ 曲线：每 λ 每 seed dual；CV-selected λ 列 + oracle λ 列（oracle diagnostic）。"""
    lam_grid = list(LAM_GRID)
    per_seed: dict[int, dict[float, float]] = defaultdict(dict)
    cv_lam: dict[int, float] = {}
    n_train = None
    for cell in m3_cells:
        seed = _seed_of(cell)
        rows = cell["rows"]
        lam = float(rows[0].get("lam")) if rows and rows[0].get("lam") is not None else None
        m = cell_metrics(rows, seed=seed)
        if lam is not None:
            per_seed[seed][lam] = m["joint_dual"]["point"] or 0.0
            n_train = rows[0].get("n_train_pairs", n_train)
        # CV-selected λ（本实现 _fit 记录的诊断；config/metrics）
        exp = _exp_config(cell)
        cv = (cell["metrics"].get("fit_info", {}) or {}).get("lam_cv") or exp.get("lam_cv") or {}
        note = rows[0].get("note", "") if rows else ""
        if cv.get("selected_lam") is not None:
            cv_lam[seed] = float(cv["selected_lam"])
        elif "cv_lam=" in note:
            try:
                cv_lam[seed] = float(note.split("cv_lam=")[1].split(";")[0])
            except ValueError:
                pass
    seeds = sorted(per_seed)
    curve = []
    for lam in lam_grid:
        entry: dict[str, Any] = {"lam": lam, "per_seed_dual": {}, }
        vals = []
        for s in seeds:
            v = per_seed[s].get(lam)
            entry["per_seed_dual"][str(s)] = rnd(v)
            if v is not None:
                vals.append(v)
        entry["mean_dual_across_seeds_descriptive"] = rnd(float(np.mean(vals)) if vals else None)
        entry["note"] = "不 pool；均值仅描述，逐 seed 见 per_seed_dual"
        curve.append(entry)
    oracle = {}
    for s in seeds:
        if per_seed[s]:
            best_lam = max(per_seed[s].items(), key=lambda kv: kv[1])[0]
            oracle[str(s)] = {"oracle_lam": best_lam, "oracle_dual": rnd(per_seed[s][best_lam]),
                              "diagnostic": True, "note": "oracle 仅诊断，不作为选择依据（防泄漏）"}
    return {
        "lam_grid": lam_grid, "curve": curve, "n_train": n_train,
        "cv_selected_lam_per_seed": {str(k): v for k, v in sorted(cv_lam.items())},
        "oracle_lam_per_seed": oracle, "oracle_tag": "diagnostic",
        "seeds": seeds, "exploratory": True,  # 族数<24 → exploratory（从格取，此处保守标记）
        "note": "M3 λ 曲线；CV 选 λ 与 oracle λ（诊断）对照；逐 seed 不 pool。",
    }


def build_m4_scale_curve(m4_cells: Sequence[Mapping[str, Any]], *, n_boot: int = N_BOOT) -> dict[str, Any]:
    per_seed: dict[int, dict[int, float]] = defaultdict(dict)
    for cell in m4_cells:
        seed = _seed_of(cell); rows = cell["rows"]
        n = int(rows[0].get("n_train_pairs")) if rows and rows[0].get("n_train_pairs") is not None else None
        m = cell_metrics(rows, seed=seed)
        if n is not None:
            per_seed[seed][n] = m["joint_dual"]["point"] or 0.0
    n_grid = sorted({n for s in per_seed.values() for n in s})
    curve = []
    for n in n_grid:
        entry = {"n_train": n, "per_seed_dual": {}}
        for s in sorted(per_seed):
            entry["per_seed_dual"][str(s)] = rnd(per_seed[s].get(n))
        curve.append(entry)
    return {"n_grid": n_grid, "curve": curve, "seeds": sorted(per_seed),
            "note": "M4 校准规模曲线；逐 seed 不 pool。"}


# ---------------------------------------------------------------------------
# E3
# ---------------------------------------------------------------------------

def build_e3(runs_root: Path, *, archived_v3: Path | None = None, n_boot: int = N_BOOT) -> dict[str, Any]:
    out: dict[str, Any] = {"K1_wrong_doc": [], "K2_per_pair": [], "K3_heldout": None, "K4_stratified": None,
                           "note": "E3 kd 内容 vs 模板；K2 复用/重算；K3 锁定重分析归档 v3；不 pool seed；不判定。"}
    # ---- K1 wrong-doc（kd arm；本脚本不实现 kd GPU runner，读已有 cell） ----
    for cell in discover_cells(runs_root, "audit3_K1"):
        seed = _seed_of(cell)
        kd = [r for r in cell["rows"] if _kd_arm(r)]
        out["K1_wrong_doc"].append({"run_id": cell["run_id"], "seed": seed, **_simple_arm_metrics(kd, seed=seed)})
    # ---- K2 per-pair kd ----
    kd_cells = _find_kd_cells(runs_root)
    for cell in kd_cells:
        seed = _seed_of(cell)
        kd_rows = [r for r in cell["rows"] if r.get("arm") == "joint" or _kd_arm(r)]
        joint = kd_rows or cell["rows"]
        ds = [float(r["D_self"]) for r in joint]
        dt = [float(r["D_trans"]) for r in joint]
        labels = [family_of(r) for r in joint]
        dual = float(np.mean([float(r["dual_correct"]) for r in joint])) if joint else None
        perm = corr_and_permutation(ds, dt, labels, seed=seed)
        dA = [float(r["correct_doc_A"]) for r in joint if r.get("correct_doc_A") is not None]
        dB = [float(r["correct_doc_B"]) for r in joint if r.get("correct_doc_B") is not None]
        out["K2_per_pair"].append({"run_id": cell["run_id"], "seed": seed, "dual": rnd(dual),
                                   "d_A": rnd(float(np.mean(dA)) if dA else None),
                                   "d_B": rnd(float(np.mean(dB)) if dB else None), **perm})
    # ---- K3/K4：archived v3 锁定重分析 ----
    if archived_v3 is not None and archived_v3.exists():
        out["K3_heldout"] = _k3_k4_reanalysis(archived_v3, n_boot=n_boot)
    return out


def _kd_arm(r: Mapping[str, Any]) -> bool:
    return str(r.get("mapper", "")).lower() in ("kd", "kd_only") or "kd" in str(r.get("arm", "")).lower()


def _find_kd_cells(runs_root: Path) -> list[dict[str, Any]]:
    cells = []
    for cell in discover_cells(runs_root, "audit3_K1"):
        cells.append(cell)
    for name in ("audit3_K3", "kd", "p1_kd_clean_mvp", "p1_kd"):
        cells.extend(discover_cells(runs_root, name))
    return cells


def _simple_arm_metrics(rows: Sequence[Mapping[str, Any]], *, seed: int) -> dict[str, Any]:
    if not rows:
        return {"n": 0}
    dual = [float(r["dual_correct"]) for r in rows]
    ecf = [float(r["E_CF"]) for r in rows]
    fam = [family_of(r) for r in rows]
    return {"n": len(rows), "dual": _with_sensitivity(dual, fam, seed=seed),
            "E_CF_mean": rnd(float(np.mean(ecf)) if ecf else None),
            "d_A": rnd(float(np.mean(_da)) if (_da := [float(r["correct_doc_A"]) for r in rows if r.get("correct_doc_A") is not None]) else None),
            "d_B": rnd(float(np.mean(_db)) if (_db := [float(r["correct_doc_B"]) for r in rows if r.get("correct_doc_B") is not None]) else None)}


def _k3_k4_reanalysis(archived_v3: Path, *, n_boot: int = N_BOOT) -> dict[str, Any]:
    """K3/K4：从归档 v3 E2 分数做锁定重分析；分层 seen(S-*)/unseen(U-*)；kd−affine dual gap。"""
    # 找归档 v3 scores
    score_files = sorted(archived_v3.rglob("scores.jsonl")) if archived_v3.is_dir() else [archived_v3]
    kd_rows: list[dict[str, Any]] = []; aff_rows: list[dict[str, Any]] = []
    for f in score_files:
        for r in load_rows(f):
            fam = family_of(r); seed = r.get("seed", 0)
            rec = {**r, "template_family": fam, "_seed": seed}
            if _kd_arm(r):
                kd_rows.append(rec)
            elif str(r.get("arm")) == "joint" or str(r.get("mapper", "")) in ("affine", "affine_per_head"):
                aff_rows.append(rec)
    def paired(rows_a, rows_b, filt):
        idx_a = {(r["pair_id"], r["_seed"]): r for r in rows_a if filt(r)}
        idx_b = {(r["pair_id"], r["_seed"]): r for r in rows_b if filt(r)}
        keys = sorted(set(idx_a) & set(idx_b))
        return [(idx_a[k], idx_b[k]) for k in keys]
    out: dict[str, Any] = {"source": str(archived_v3), "n_kd_rows": len(kd_rows), "n_affine_rows": len(aff_rows),
                           "note": "K3/K4 锁定重分析；仅重分析不调参；preliminary 除非按 v4.0 协议重跑。"}
    for label, filt in (("all", lambda r: True),
                        ("seen_skeleton_S", lambda r: family_of(r).startswith("S-")),
                        ("new_structure_U", lambda r: family_of(r).startswith("U-"))):
        pairs = paired(kd_rows, aff_rows, filt)
        if not pairs:
            out[label] = {"n": 0}; continue
        deltas = [float(k["dual_correct"]) - float(a["dual_correct"]) for k, a in pairs]
        fams = [family_of(k) for k, _ in pairs]
        out[label] = {"kd_minus_affine_dual_pp": _with_sensitivity([100 * d for d in deltas], fams, seed=0),
                      "n_families": len(set(fams))}
    return out


# ---------------------------------------------------------------------------
# E4
# ---------------------------------------------------------------------------

def build_e4(runs_root: Path, *, n_boot: int = N_BOOT) -> dict[str, Any]:
    """E4 密封集表：affine/kd 各 3 seed + 共享 Self 锚点；主端点 kd−affine；不 pool。"""
    cells = discover_cells(runs_root, "audit3_sealed")
    out: dict[str, Any] = {"cells": [], "self_anchor": None, "primary_kd_minus_affine": [],
                           "exploratory": True, "note": "E4；单次；不 pool seed；锚点只算一次在表中重复展示。"}
    kd_by_seed: dict[int, list[Mapping[str, Any]]] = {}
    aff_by_seed: dict[int, list[Mapping[str, Any]]] = {}
    self_anchor_rows: list[Mapping[str, Any]] = []
    seen_anchor = False
    for cell in cells:
        seed = _seed_of(cell); exp = _exp_config(cell)
        mapper = exp.get("mapper") or cell["rows"][0].get("mapper") if cell["rows"] else exp.get("mapper")
        m = cell_metrics(cell["rows"], seed=seed)
        out["cells"].append({"run_id": cell["run_id"], "seed": seed, "mapper": mapper, **m})
        joint = [r for r in cell["rows"] if r.get("arm") == "joint"]
        if str(mapper) == "kd_only":
            kd_by_seed[seed] = joint
        elif str(mapper) == "affine_per_head":
            aff_by_seed[seed] = joint
        if not seen_anchor:
            self_rows = [r for r in cell["rows"] if r.get("arm") == "self"]
            if self_rows:
                self_anchor_rows = self_rows; seen_anchor = True
    if self_anchor_rows:
        fams = [family_of(r) for r in self_anchor_rows]
        duals = [float(r["dual_correct"]) for r in self_anchor_rows]
        out["self_anchor"] = {"n": len(self_anchor_rows),
                              "self_dual": _with_sensitivity(duals, fams, seed=0),
                              "note": "Self 不依赖 mapper；只算一次，在表中重复展示。"}
    for seed in sorted(set(kd_by_seed) & set(aff_by_seed)):
        kd = {r["pair_id"]: r for r in kd_by_seed[seed]}
        aff = {r["pair_id"]: r for r in aff_by_seed[seed]}
        keys = sorted(set(kd) & set(aff))
        deltas = [float(kd[k]["dual_correct"]) - float(aff[k]["dual_correct"]) for k in keys]
        fams = [family_of(kd[k]) for k in keys]
        out["primary_kd_minus_affine"].append({"seed": seed, **_with_sensitivity([100 * d for d in deltas], fams, seed=seed)})
    n_fam = out["self_anchor"]["self_dual"]["n_families"] if out.get("self_anchor") else 0
    out["exploratory"] = n_fam < EXPLORATORY_MIN_FAMILIES
    return out


# ---------------------------------------------------------------------------
# E5
# ---------------------------------------------------------------------------

E5_VARIANTS = ("legacy_all", "drop_query", "drop_doc", "drop_entity", "drop_all")


def build_e5(runs_root: Path, *, n_boot: int = N_BOOT) -> dict[str, Any]:
    """E5 表：5 变体 Joint dual + L + 实际训练对数/族数；drop_entity 样本不足单列；不 pool。"""
    out: dict[str, Any] = {"table": [], "note": "E5 校准侧去泄漏；不 pool seed；不判定分支；"
                                                "V3/V4 <30 训练对 descriptive only。"}
    # 变体名映射：CLI --drop-overlap -> prereg V0..V4
    name_map = {"legacy_all": ("none", "legacy_all"), "drop_query": ("query", "drop_query"),
                "drop_doc": ("doc", "drop_doc"), "drop_entity": ("entity", "drop_entity"),
                "drop_all": ("all", "drop_all")}
    cells = discover_cells(runs_root, "audit3_E5")
    for cell in cells:
        seed = _seed_of(cell); exp = _exp_config(cell)
        rows = cell["rows"]; metrics = cell["metrics"]
        mode = exp.get("drop_overlap_mode") or exp.get("drop_overlap") or metrics.get("drop_overlap", {}).get("mode")
        variant = next((v for v, (mo, _n) in name_map.items() if mo == mode), str(mode))
        m = cell_metrics(rows, seed=seed)
        drop = metrics.get("drop_overlap", exp.get("drop_overlap", {}))
        n_train = int(rows[0].get("n_train_pairs")) if rows and rows[0].get("n_train_pairs") is not None else None
        n_families_train = None
        out["table"].append({
            "variant": variant, "drop_overlap_mode": mode, "run_id": cell["run_id"], "seed": seed,
            **m,
            "n_train_pairs_actual": n_train,
            "n_train_pairs_dropped": drop.get("n_drop_union"),
            "drop_counts": {"query": drop.get("n_drop_query"), "doc": drop.get("n_drop_doc"),
                            "entity": drop.get("n_drop_entity")},
            "n_train_families_actual": n_families_train,
            "sample_insufficient": bool(drop.get("sample_insufficient", False) or (n_train is not None and n_train < 30)),
            "descriptive_only": bool((n_train is not None and n_train < 30)),
        })
    # legacy_all 锚点对照（A00 复现 + clean A11 对照由调用方/审阅核对；此处不判定）
    out["n_cells"] = len(out["table"])
    return out


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def build_all(runs_root: Path, *, archived_v3: Path | None = None, n_boot: int = N_BOOT) -> dict[str, Any]:
    # schema 校验
    schema_problems: list[str] = []
    for prefix in ("audit3_",):
        for cell in discover_cells(runs_root, prefix):
            schema_problems.extend(f"{cell['run_id']}: {p}" for p in validate_schema(cell["rows"]))
    return {
        "protocol_version": "4.0-draft",
        "criteria_source": "configs/prereg/gpu_followup_v4.0.yaml (frozen; read-only)",
        "note": "从 scores.jsonl 重建；不手写数字；不做科学判定；不判定 §7 分支；逐 seed 不 pool。",
        "statistics": {"primary_interval": "template_family cluster bootstrap 95%", "n_resamples": n_boot,
                       "sensitivity": "pair-level interval", "exploratory_min_families": EXPLORATORY_MIN_FAMILIES},
        "schema_problems": schema_problems,
        "n_schema_problems": len(schema_problems),
        "E1_controls": build_e1(runs_root, n_boot=n_boot),
        "E2_mapper_ablation": build_e2(runs_root, n_boot=n_boot),
        "E3_kd_content_vs_template": build_e3(runs_root, archived_v3=archived_v3, n_boot=n_boot),
        "E4_sealed": build_e4(runs_root, n_boot=n_boot),
        "E5_calibration_deleak": build_e5(runs_root, n_boot=n_boot),
    }


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs-root", default=str(ROOT / "reports" / "runs"))
    p.add_argument("--out", default=str(ROOT / "reports" / "audit3_reanalysis.json"))
    p.add_argument("--archived-v3", default=None, help="E3 K3/K4：归档 v3 scores 目录/文件")
    p.add_argument("--n-boot", type=int, default=N_BOOT)
    args = p.parse_args(argv)
    result = build_all(Path(args.runs_root),
                       archived_v3=Path(args.archived_v3) if args.archived_v3 else None,
                       n_boot=args.n_boot)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out_path), "n_schema_problems": result["n_schema_problems"],
                      "n_E1_cells": result["E1_controls"]["n_cells"],
                      "n_E2_cells": len(result["E2_mapper_ablation"]["ablation_table"]),
                      "n_E4_cells": len(result["E4_sealed"]["cells"]),
                      "n_E5_cells": result["E5_calibration_deleak"]["n_cells"]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
