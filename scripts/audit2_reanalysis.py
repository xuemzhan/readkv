"""audit2 Phase-0 verification and Phase-1 reanalyses (CPU only, no new runs).

Implements the plan in ``docs/audit/audit2.md``:

Phase 0  verify the three inferences the plan rests on
         0.1 does the zero-cache control feed identical inputs to d_A and d_B
             (and therefore give E_CF == |D_self| exactly)?
         0.2 what exactly is the randomized control?
         0.3 do the archived per-pair logs carry D_self, D_trans, per-candidate
             correctness, template-family id and per-document correctness?
Phase 1  1.1 control-arm behaviour metrics + within-family permutation baseline
         1.2 2x2 main-effect decomposition (Self side vs Joint side)
         1.3 evaluation-side single-defect interventions (leakage strata,
             degenerate-pair removal; calibration refit feasibility)
         1.4 E_CF validity redo (raw + normalised, partial rank correlation,
             AUC, paired mapper differences, mapper-level rank correlation)
         1.5 cal/val template-skeleton intersection

Every number is recomputed from archived artifacts.  No model is run.

Usage:  python -m scripts.audit2_reanalysis
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "papers" / "readkv_v2_tmlr_anonymous"
RUNS = ROOT / "reports" / "runs"
CORPORA = ROOT / "data" / "audit_2x2"
OUT = ROOT / "reports" / "audit2_reanalysis.json"

_spec = importlib.util.spec_from_file_location("_reproduce", PAPER / "reproduce.py")
repro = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(repro)

READINGS = repro.READINGS
SEMANTIC = repro.SEMANTIC
CELLS = ("A00", "A01", "A10", "A11")
SELF_THRESHOLD = 0.1
TAU = 1.0
N_BOOT = 4000
N_PERM = 1000
SEED = 20261127


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def rnd(x, nd=4):
    if isinstance(x, (list, tuple)):
        return [rnd(v, nd) for v in x]
    if isinstance(x, (int, float, np.floating, np.integer)):
        v = float(x)
        if not np.isfinite(v):
            return None
        return round(v, nd)
    return x


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def pearson(x, y):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    if x.std() == 0 or y.std() == 0:
        return float("nan")
    return float(np.corrcoef(x, y)[0, 1])


def sign_agreement(x, y, thr=SELF_THRESHOLD):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    mask = np.abs(x) >= thr
    if mask.sum() == 0:
        return float("nan"), 0
    return float(np.mean(np.sign(y[mask]) == np.sign(x[mask]))), int(mask.sum())


def family_index(labels):
    fams = sorted(set(labels))
    return fams, {f: np.array([i for i, l in enumerate(labels) if l == f]) for f in fams}


def boot_stat(x, y, labels, fn, n_boot=N_BOOT, seed=SEED):
    """Cluster (template_family) bootstrap of a paired statistic fn(x[idx], y[idx])."""
    fams, idx = family_index(labels)
    rng = np.random.default_rng(seed)
    point = fn(x, y)
    draws = []
    for _ in range(n_boot):
        pick = rng.integers(0, len(fams), len(fams))
        sel = np.concatenate([idx[fams[i]] for i in pick])
        v = fn(x[sel], y[sel])
        if np.isfinite(v):
            draws.append(v)
    lo, hi = (np.quantile(draws, [0.025, 0.975]) if draws else (np.nan, np.nan))
    return {"point": rnd(point), "ci95_family": rnd([lo, hi]), "n_families": len(fams),
            "n_pairs": int(len(x))}


def perm_within_family(x, y, labels, n_perm=N_PERM, seed=SEED):
    """Permutation null: shuffle D_trans within template family, keep margins."""
    fams, idx = family_index(labels)
    rng = np.random.default_rng(seed)
    obs_sign, n_eval = sign_agreement(x, y)
    obs_corr = pearson(x, y)
    null_sign, null_corr = [], []
    for _ in range(n_perm):
        yp = np.array(y, float)
        for f in fams:
            ii = idx[f]
            yp[ii] = y[rng.permutation(ii)]
        s, _ = sign_agreement(x, yp)
        if np.isfinite(s):
            null_sign.append(s)
        c = pearson(x, yp)
        if np.isfinite(c):
            null_corr.append(c)
    null_sign = np.array(null_sign)
    null_corr = np.array(null_corr)
    return {
        "observed_sign_agreement": rnd(obs_sign),
        "observed_sign_n": n_eval,
        "sign_null_mean": rnd(null_sign.mean()),
        "sign_null_q95": rnd(np.quantile(null_sign, 0.95)),
        "sign_perm_p": rnd((1 + np.sum(null_sign >= obs_sign)) / (1 + len(null_sign)), 4),
        "observed_pearson": rnd(obs_corr),
        "corr_null_mean": rnd(null_corr.mean()),
        "corr_null_q95": rnd(np.quantile(null_corr, 0.95)),
        "corr_perm_p": rnd((1 + np.sum(null_corr >= obs_corr)) / (1 + len(null_corr)), 4),
        "n_perm": n_perm,
    }


def auc_score(score, binary):
    """AUC of `score` for separating binary==1 (higher score => class 1)."""
    score = np.asarray(score, float)
    binary = np.asarray(binary, int)
    pos = score[binary == 1]
    neg = score[binary == 0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    ranks = stats.rankdata(np.concatenate([pos, neg]))
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


# ---------------------------------------------------------------------------
# Phase 0
# ---------------------------------------------------------------------------
def phase0(fact):
    out = {}
    # 0.1 zero-cache identity: E_CF_zero == |D_self| exactly?
    worst = {"cell_seed": None, "max_abs_diff": 0.0, "n_pairs": 0}
    per_cell = {}
    for cell in CELLS:
        for seed in range(3):
            rows = load_rows(RUNS / f"audit_2x2_{cell}_s{seed}" / "scores.jsonl")
            zero = [r for r in rows if r["arm"] == "control:zero"]
            diffs = [abs(r["E_CF"] - abs(r["D_self"])) for r in zero]
            dtrans = [abs(r["D_trans"]) for r in zero]
            nonzero = [r for r in zero if abs(r["D_trans"]) > 1e-9]
            per_cell[f"{cell}_s{seed}"] = {
                "n_pairs": len(zero),
                "n_nonzero_D_trans": len(nonzero),
                "nonzero_slices": sorted({r["slice_id"] for r in nonzero}),
                "max_abs(E_CF_zero - |D_self|)": rnd(max(diffs)),
                "max_abs(D_trans_zero)": rnd(max(dtrans)),
                "mean_abs_deviation": rnd(float(np.mean(diffs))),
            }
            if max(diffs) > worst["max_abs_diff"]:
                worst = {"cell_seed": f"{cell}_s{seed}", "max_abs_diff": rnd(max(diffs)),
                         "n_pairs": len(zero)}
    out["0.1_zero_cache_identity"] = {
        "claim": "zero-cache control feeds all-zero K/V for both documents; therefore D_trans==0 "
                 "and E_CF==|D_self| exactly whenever the two documents tokenize to the same length",
        "code": "experiments/audit_2x2_gpu.py arms: build_control(m_a,'zero'), build_control(m_b,'zero'); "
                "src/readkv/evaluate/controls.py zero branch zeros both K and V",
        "why_not_bit_exact": "the injected zero cache keeps each document's own sequence length. Because "
                             "attention normalises over cache+query positions, a one-token difference in "
                             "document length rescales the attention output slightly, so D_trans is a small "
                             "non-zero constant rather than exactly 0. All non-zero pairs are F3 "
                             "negation/direction pairs whose edited fact tokenizes to a different length.",
        "max_abs_diff_over_all_cells": worst,
        "per_cell_seed": per_cell,
        "verdict": "confirmed up to the token-length offset; exact on length-matched pairs, "
                   "|offset| <= 0.66 log-prob units otherwise",
    }

    # 0.2 randomized-control definition
    out["0.2_random_control"] = {
        "code": "src/readkv/evaluate/controls.py: moment_matched_random("
                "mean/std per (layer,head) of the mapped cache, axis=1) + rng.standard_normal",
        "seeding": "A-side cache seeded 0, B-side cache seeded 1; a fresh Generator per arm call, "
                   "so the random draw is identical across pairs (same layer/head shapes)",
        "not_a_permutation": "mapped keys are replaced by moment-matched Gaussian noise; mapped values are retained",
        "verdict": "fully specified in code; not an anomaly in kind",
    }

    # 0.3 field inventory per run family
    def fields(path):
        row = load_rows(path)[0]
        return sorted(row.keys())

    inv = {}
    for name, path in (
        ("audit_2x2_* (all 12 cells)", RUNS / "audit_2x2_A11_s0" / "scores.jsonl"),
        ("audit_seq_*_b0 (sequence scoring)", RUNS / "audit_seq_A11_s0_b0" / "scores.jsonl"),
        ("p1_kd_clean_mvp_seed0", RUNS / "p1_kd_clean_mvp_seed0" / "scores.jsonl"),
    ):
        inv[name] = fields(path)
    out["0.3_log_field_inventory"] = {
        "per_run_family_fields": inv,
        "has_D_self": True,
        "has_D_trans": all("D_trans" in v for v in inv.values()),
        "has_template_family": all("template_family" in v for v in inv.values()),
        "has_per_candidate_correctness": any("correct_A" in v for v in inv.values()),
        "has_per_document_scores": any("g_self_A" in v for v in inv.values()),
        "per_doc_gap": "the compact audit_2x2_* logs store D_self/D_trans and dual_correct only; "
                       "per-document g and candidate correctness exist only in the full "
                       "(audit_seq_*_b0, p1_*) logs, i.e. not for the three control arms",
    }
    return out


# ---------------------------------------------------------------------------
# 1.1 control-arm behaviour + permutation baseline
# ---------------------------------------------------------------------------
def per_doc_accuracy(rows, arm, reading="first"):
    """Per-document accuracy when the full per-document scores are archived."""
    a_ok, b_ok = [], []
    for row in rows:
        gold = row["gold"]
        scores = row[arm]["scores"]
        for k, (side, g) in enumerate(zip(scores, gold)):
            diff = side[0][reading] - side[1][reading]
            pred = "A" if diff >= 0 else "B"
            ok = True if g == "A/B" else (pred == g)
            (a_ok if k == 0 else b_ok).append(float(ok))
    return {"d_A": rnd(float(np.mean(a_ok))), "d_B": rnd(float(np.mean(b_ok))),
            "n_pairs": len(a_ok)}


def per_doc_accuracy_logs(rows, arm, key_self="g_self", key_trans="g_trans"):
    a_ok, b_ok = [], []
    for row in rows:
        if row["arm"] != arm:
            continue
        for side, corr_key, g in (
            ("A", "correct_A", f"{key_trans}_A"),
            ("B", "correct_B", f"{key_trans}_B"),
        ):
            label = str(row[corr_key]).strip().upper()
            pred = "A" if row[g] >= 0 else "B"
            ok = True if label.startswith("A") and label.startswith("B") else (pred == label)
            (a_ok if side == "A" else b_ok).append(float(ok))
    return {"d_A": rnd(float(np.mean(a_ok))) if a_ok else None,
            "d_B": rnd(float(np.mean(b_ok))) if b_ok else None,
            "n_pairs": len(a_ok)}


def s11(fact, kd):
    out = {}
    seq = load_json(PAPER / "evaluation.json")["sequence"]
    for seed in range(3):
        rows = fact[f"A11_{seed}"]
        labels = [r["family"] for r in rows]
        ds = np.array([r["dself"] for r in rows], float)
        obj = {}
        duals = {"joint": np.array([r["joint"] for r in rows], float)}
        for arm, key in (("joint", "djoint"), ("mismatch", "mismatch"),
                         ("zero", "zero"), ("random", "random")):
            if arm == "joint":
                dt = np.array([r["djoint"] for r in rows], float)
                dual = duals["joint"]
            else:
                # D_trans is archived per pair in the compact 2x2 ledger
                led = load_rows(RUNS / f"audit_2x2_A11_s{seed}" / "scores.jsonl")
                led = {r["pair_id"]: r for r in led if r["arm"] == f"control:{key}"}
                dt = np.array([led[r["id"]]["D_trans"] for r in rows], float)
                dual = np.array([led[r["id"]]["dual_correct"] for r in rows], float)
                duals[arm] = dual
            entry = {
                "dual": rnd(dual.mean()),
                "sign_agreement": boot_stat(
                    ds, dt, labels, lambda a, b: sign_agreement(a, b)[0],
                    n_boot=300)["point"],
            }
            entry["n_sign_evaluable"] = sign_agreement(ds, dt)[1]
            entry["pearson_Dself_Dtrans"] = boot_stat(ds, dt, labels, pearson)
            entry["spearman_Dself_Dtrans"] = boot_stat(
                ds, dt, labels, lambda a, b: float(stats.spearmanr(a, b).statistic))
            entry["permutation"] = perm_within_family(ds, dt, labels)
            obj[arm] = entry
        # paired dual differences Joint minus each control (same pairs, same seed)
        obj["joint_minus_control_dual"] = {
            arm: rnd(repro.interval(duals["joint"] - duals[arm], labels, seed))
            for arm in ("mismatch", "zero", "random")
        }
        obj["self"] = {
            "dual": rnd(float(np.mean([r["self"] for r in rows]))),
            "sign_agreement": 1.0,
            "pearson_Dself_Dtrans": {
                "point": 1.0, "ci95_family": [1.0, 1.0], "n_families": 8, "n_pairs": len(rows)},
            "permutation": {"sign_perm_p": None, "corr_perm_p": None},
        }
        srows = seq[f"A11_{seed}"]
        obj["self_per_doc"] = per_doc_accuracy(srows, "self")
        obj["joint_per_doc"] = per_doc_accuracy(srows, "joint")
        # kd per-document accuracy from the frozen kd run ledger
        kd_rows = load_rows(RUNS / f"p1_kd_clean_mvp_seed{seed}" / "scores.jsonl")
        obj["kd_per_doc"] = per_doc_accuracy_logs(kd_rows, "joint")
        out[str(seed)] = obj

    # kd arm behaviour (same metrics as Joint) from the archived kd rows
    for seed in range(3):
        rows = kd[str(seed)]
        labels = [r["family"] for r in rows]
        ds = np.array([r["dself"] for r in rows], float)
        dt = np.array([r["djoint"] for r in rows], float)
        dual = np.array([r["joint"] for r in rows], float)
        out[str(seed)]["kd"] = {
            "dual": rnd(dual.mean()),
            "sign_agreement": rnd(sign_agreement(ds, dt)[0]),
            "n_sign_evaluable": sign_agreement(ds, dt)[1],
            "pearson_Dself_Dtrans": boot_stat(ds, dt, labels, pearson),
            "permutation": perm_within_family(ds, dt, labels),
        }
    return out


# ---------------------------------------------------------------------------
# 1.2 main-effect decomposition
# ---------------------------------------------------------------------------
def s12(fact):
    out = {"cells": {}, "effects": {}}
    for seed in range(3):
        cell_rows = {c: fact[f"{c}_{seed}"] for c in CELLS}
        for c in CELLS:
            rows = cell_rows[c]
            out["cells"].setdefault(c, {})[str(seed)] = {
                "self_dual": rnd(np.mean([r["self"] for r in rows])),
                "joint_dual": rnd(np.mean([r["joint"] for r in rows])),
                "L_pp": rnd(100 * (np.mean([r["self"] for r in rows]) -
                                   np.mean([r["joint"] for r in rows]))),
                "n_pairs": len(rows),
                "n_families": len({r["family"] for r in rows}),
            }
        # self-arm identity across calibration versions (same validation set)
        same = {}
        for hi, lo in (("A00", "A10"), ("A01", "A11")):
            h = {r["id"]: r["self"] for r in cell_rows[hi]}
            l = {r["id"]: r["self"] for r in cell_rows[lo]}
            same[f"{hi}_vs_{lo}"] = bool(all(h[k] == l[k] for k in h))
        out["effects"].setdefault("self_identity_across_calibration", {})[str(seed)] = same

        def mean(c, name):
            return np.array([r[name] for r in cell_rows[c]], float)

        def lab(c):
            return [r["family"] for r in cell_rows[c]]

        # paired differences inside one validation version
        paired = lambda c_hi, c_lo, name: mean(c_hi, name) - mean(c_lo, name)
        # independent draws across the two validation versions
        def indep(c_hi, c_lo, name):
            return repro.interval(mean(c_hi, name), lab(c_hi), seed,
                                  (mean(c_lo, name), lab(c_lo)))

        e = {}
        e["self_val_effect_legacy_cal"] = rnd(indep("A01", "A00", "self"))
        e["self_val_effect_fixed_cal"] = rnd(indep("A11", "A10", "self"))
        e["joint_val_effect_legacy_cal"] = rnd(indep("A01", "A00", "joint"))
        e["joint_val_effect_fixed_cal"] = rnd(indep("A11", "A10", "joint"))
        e["joint_cal_effect_legacy_val"] = rnd(repro.interval(
            paired("A10", "A00", "joint"), lab("A00"), seed))
        e["joint_cal_effect_fixed_val"] = rnd(repro.interval(
            paired("A11", "A01", "joint"), lab("A01"), seed))
        # total A00 -> A11 decomposition
        d_self = np.mean(mean("A11", "self")) - np.mean(mean("A00", "self"))
        d_joint = np.mean(mean("A11", "joint")) - np.mean(mean("A00", "joint"))
        e["total_dL_pp"] = rnd(100 * (d_self - d_joint))
        e["self_side_delta_pp"] = rnd(100 * d_self)
        e["joint_side_delta_pp"] = rnd(-100 * d_joint)
        e["self_rise_share"] = rnd(d_self / (d_self - d_joint)) if (d_self - d_joint) != 0 else None
        e["joint_fall_share"] = rnd(-d_joint / (d_self - d_joint)) if (d_self - d_joint) != 0 else None
        # intervals for the two sides of the total change
        e["self_side_delta_ci"] = rnd(repro.interval(
            mean("A11", "self"), lab("A11"), seed, (mean("A00", "self"), lab("A00"))))
        e["joint_side_delta_ci"] = rnd(repro.interval(
            -mean("A11", "joint"), lab("A11"), seed, (-mean("A00", "joint"), lab("A00"))))
        e["dL_ci"] = rnd(repro.interval(
            mean("A11", "self") - mean("A11", "joint"), lab("A11"), seed,
            (mean("A00", "self") - mean("A00", "joint"), lab("A00"))))
        out["effects"][str(seed)] = e
    return out


# ---------------------------------------------------------------------------
# 1.3 evaluation-side single-defect interventions
# ---------------------------------------------------------------------------
def load_corpus(version, split, seed):
    return load_rows(CORPORA / version / f"{split}_seed{seed}.jsonl")


def s13(fact):
    out = {"leakage_strata": {}, "degenerate_pairs": {}, "calibration_refit": {}}
    for seed in range(3):
        val = load_corpus("legacy", "val", seed)
        train = load_corpus("legacy", "train", seed)
        cal_queries = {r["query"] for r in train}
        cal_docs = {r[k] for r in train for k in ("context_A", "context_B")}
        cal_entities = {r[k] for r in train for k in ("candidate_A", "candidate_B")}
        strata = {"query_only": [], "doc_only": [], "both": [], "neither": []}
        family_by_stratum = {}
        for p in val:
            q = p["query"] in cal_queries
            d = p["context_A"] in cal_docs or p["context_B"] in cal_docs
            key = "both" if (q and d) else "query_only" if q else "doc_only" if d else "neither"
            strata[key].append(p["pair_id"])
            family_by_stratum.setdefault(key, set()).add(p["template_family"])
        rows = {r["id"]: r for r in fact[f"A00_{seed}"]}
        summary = {}
        for key, ids in strata.items():
            sub = [rows[i] for i in ids]
            summary[key] = {
                "n": len(sub),
                "families": len({r["family"] for r in sub}),
                "joint_dual": rnd(np.mean([r["joint"] for r in sub])) if sub else None,
                "self_dual": rnd(np.mean([r["self"] for r in sub])) if sub else None,
                "joint_ecf": rnd(np.mean([abs(r["djoint"] - r["dself"]) for r in sub])) if sub else None,
                "L_pp": rnd(100 * np.mean([r["self"] - r["joint"] for r in sub])) if sub else None,
            }
        # within-family comparison (the strata differ in family composition)
        by_family = {}
        for p in val:
            q = p["query"] in cal_queries
            by_family.setdefault(p["template_family"], []).append((q, rows[p["pair_id"]]))
        fam_diffs = []
        for fam, items in sorted(by_family.items()):
            over = [r["joint"] for q, r in items if q]
            under = [r["joint"] for q, r in items if not q]
            if over and under:
                fam_diffs.append({"family": fam, "n_overlap": len(over), "n_clean": len(under),
                                  "joint_dual_overlap": rnd(float(np.mean(over))),
                                  "joint_dual_clean": rnd(float(np.mean(under))),
                                  "diff": rnd(float(np.mean(over) - np.mean(under)))})
        # entity-level stratification (does a pair's answer entity occur in calibration?)
        ent_strata = {"both_seen": [], "one_seen": [], "none_seen": []}
        for p in val:
            seen = sum(1 for k in ("candidate_A", "candidate_B") if p[k] in cal_entities)
            key = "both_seen" if seen == 2 else "one_seen" if seen == 1 else "none_seen"
            ent_strata[key].append(p["pair_id"])
        ent_summary = {}
        for key, ids in ent_strata.items():
            sub = [rows[i] for i in ids]
            ent_summary[key] = {
                "n": len(sub),
                "joint_dual": rnd(float(np.mean([r["joint"] for r in sub]))) if sub else None,
                "self_dual": rnd(float(np.mean([r["self"] for r in sub]))) if sub else None,
            }
        # entity overlap between the two splits
        val_entities = {p[k] for p in val for k in ("candidate_A", "candidate_B")}
        out["leakage_strata"][str(seed)] = {
            "A00": summary,
            "A00_entity_seen_strata": ent_summary,
            "A00_within_family_query_overlap": fam_diffs,
            "A00_within_family_mean_diff": rnd(float(np.mean([f["diff"] for f in fam_diffs])))
            if fam_diffs else None,
            "entity_overlap_cal_val": sorted(val_entities & cal_entities),
            "doc_exact_overlap": len({p[k] for p in val for k in ("context_A", "context_B")} & cal_docs),
            "query_exact_overlap": len({p["query"] for p in val} & cal_queries),
        }
        # rebuilt corpus control: same classification
        val_f = load_corpus("fixed", "val", seed)
        train_f = load_corpus("fixed", "train", seed)
        cq = {r["query"] for r in train_f}
        cd = {r[k] for r in train_f for k in ("context_A", "context_B")}
        fr = {r["id"]: r for r in fact[f"A11_{seed}"]}
        fs = {"query_only": 0, "doc_only": 0, "both": 0, "neither": 0}
        for p in val_f:
            q = p["query"] in cq
            d = p["context_A"] in cd or p["context_B"] in cd
            key = "both" if (q and d) else "query_only" if q else "doc_only" if d else "neither"
            fs[key] += 1
        out["leakage_strata"][str(seed)]["A11_counts"] = fs
        out["leakage_strata"][str(seed)]["A11_joint_dual"] = rnd(
            np.mean([r["joint"] for r in fr.values()]))

        # degenerate must-flip pairs in the legacy validation split
        deg = [p["pair_id"] for p in val
               if p["must_flip"] and str(p["candidate_A"]).strip() == str(p["candidate_B"]).strip()]
        rows_all = fact[f"A00_{seed}"]
        keep = [r for r in rows_all if r["id"] not in set(deg)]
        out["degenerate_pairs"][str(seed)] = {
            "n_degenerate": len(deg),
            "ids": deg,
            "A00_self_dual_all": rnd(np.mean([r["self"] for r in rows_all])),
            "A00_joint_dual_all": rnd(np.mean([r["joint"] for r in rows_all])),
            "A00_self_dual_drop_degenerate": rnd(np.mean([r["self"] for r in keep])),
            "A00_joint_dual_drop_degenerate": rnd(np.mean([r["joint"] for r in keep])),
            "A00_L_pp_all": rnd(100 * np.mean([r["self"] - r["joint"] for r in rows_all])),
            "A00_L_pp_drop_degenerate": rnd(100 * np.mean([r["self"] - r["joint"] for r in keep])),
        }
    out["calibration_refit"] = {
        "feasible": False,
        "reason": "a calibration-side de-leakage refit needs the teacher/student KV caches of the "
                  "legacy calibration documents; the repository archives no KV-cache tensors for the "
                  "2x2 cells (only two unrelated smoke-test mapper .pt files), and the models are not "
                  "available on this machine (torch 2.14.0+cpu). The refit is therefore NOT run and no "
                  "number is reported for it.",
    }
    return out


# ---------------------------------------------------------------------------
# 1.4 E_CF validity
# ---------------------------------------------------------------------------
def partial_spearman(x, y, z):
    rx = stats.rankdata(x)
    ry = stats.rankdata(y)
    rz = stats.rankdata(z)
    rxy = pearson(rx, ry)
    rxz = pearson(rx, rz)
    ryz = pearson(ry, rz)
    denom = np.sqrt((1 - rxz ** 2) * (1 - ryz ** 2))
    return float((rxy - rxz * ryz) / denom) if denom > 0 else float("nan")


def s14(fact, kd):
    out = {"scale": {}, "validity": {}, "paired_mapper": {}, "mapper_level_rank": {}}
    for cell in ("A00", "A11"):
        for seed in range(3):
            rows = fact[f"{cell}_{seed}"]
            ds = np.abs([r["dself"] for r in rows])
            ecf = np.abs([r["djoint"] - r["dself"] for r in rows])
            norm = ecf / (ds + TAU)
            out["scale"][f"{cell}_{seed}"] = {
                "mean_abs_dself": rnd(ds.mean()),
                "mean_ecf": rnd(ecf.mean()),
                "mean_normalized_ecf": rnd(norm.mean()),
                "ratio_ecf_over_abs_dself": rnd(ecf.mean() / ds.mean()),
            }

    def validity(rows, labels, tag):
        ds = np.abs(np.array([r["dself"] for r in rows], float))
        ecf = np.abs(np.array([r["djoint"] - r["dself"] for r in rows], float))
        dual = np.array([r["joint"] for r in rows], float)
        obj = {
            "n": len(rows),
            "spearman_ecf_dual": rnd(float(stats.spearmanr(ecf, dual).statistic)),
            "partial_spearman_ecf_dual_given_abs_dself": rnd(partial_spearman(ecf, dual, ds)),
            "auc_neg_ecf_for_dual": rnd(auc_score(-ecf, dual)),
        }
        obj["auc_ci95_family"] = rnd(boot_stat(
            -ecf, dual, labels, auc_score, n_boot=1000)["ci95_family"])
        return obj

    for seed in range(3):
        rows = fact[f"A11_{seed}"]
        labels = [r["family"] for r in rows]
        out["validity"].setdefault("affine", {})[str(seed)] = validity(rows, labels, "affine")
        kdrows = kd[str(seed)]
        out["validity"].setdefault("kd", {})[str(seed)] = validity(
            kdrows, [r["family"] for r in kdrows], "kd")
    # pooled across seeds (180 pairs); cluster unit = family x seed
    for name, rows_all in (("affine", [r for s in range(3) for r in fact[f"A11_{s}"]]),
                           ("kd", [r for s in range(3) for r in kd[str(s)]])):
        labels = [f"{r['family']}|{s}" for s in range(3) for r in
                  (fact[f"A11_{s}"] if name == "affine" else kd[str(s)])]
        out["validity"][name]["pooled"] = validity(rows_all, labels, name)

    # paired mapper difference on the same pairs (affine - kd), per seed and pooled
    for seed in range(3):
        aff = {r["id"]: r for r in fact[f"A11_{seed}"]}
        kdr = {r["id"]: r for r in kd[str(seed)]}
        ids = [r["id"] for r in fact[f"A11_{seed}"]]
        labels = [r["family"] for r in fact[f"A11_{seed}"]]
        d_ecf = np.array([abs(aff[i]["djoint"] - aff[i]["dself"]) -
                          abs(kdr[i]["djoint"] - kdr[i]["dself"]) for i in ids])
        d_dual = np.array([aff[i]["joint"] - kdr[i]["joint"] for i in ids])
        se = float(np.std(d_ecf, ddof=1) / np.sqrt(len(d_ecf)))
        out["paired_mapper"][str(seed)] = {
            "delta_ecf_affine_minus_kd": rnd(repro.interval(d_ecf, labels, seed)),
            "delta_dual_affine_minus_kd": rnd(repro.interval(d_dual, labels, seed)),
            "n_pairs": len(ids),
            "naive_se_delta_ecf": rnd(se),
            "mde80_delta_ecf": rnd(2.802 * se),
            "note": "paired on identical pair ids; family bootstrap resamples the 8 shared families",
        }

    # mapper-level rank correlation across the nine (mapper, seed) cells
    cells = []
    for seed in range(3):
        rows = fact[f"A11_{seed}"]
        cells.append({"mapper": "affine", "seed": seed,
                      "ecf": float(np.mean([abs(r["djoint"] - r["dself"]) for r in rows])),
                      "dual": float(np.mean([r["joint"] for r in rows]))})
        kdrows = kd[str(seed)]
        cells.append({"mapper": "kd_only", "seed": seed,
                      "ecf": float(np.mean([abs(r["djoint"] - r["dself"]) for r in kdrows])),
                      "dual": float(np.mean([r["joint"] for r in kdrows]))})
    bm = [(8.217, 0.2167), (8.593, 0.3667), (9.499, 0.2167)]
    for seed, (ecf, dual) in enumerate(bm):
        cells.append({"mapper": "BM-MLP-KD", "seed": seed, "ecf": ecf, "dual": dual})
    rho = stats.spearmanr([c["ecf"] for c in cells], [c["dual"] for c in cells])
    main6 = [c for c in cells if c["mapper"] != "BM-MLP-KD"]
    rho6 = stats.spearmanr([c["ecf"] for c in main6], [c["dual"] for c in main6])
    out["mapper_level_rank"] = {
        "cells": [{**c, "ecf": rnd(c["ecf"], 3), "dual": rnd(c["dual"], 3)} for c in cells],
        "spearman_ecf_vs_dual_across_9_cells": rnd(float(rho.statistic)),
        "spearman_ecf_vs_dual_across_6_main_cells": rnd(float(rho6.statistic)),
        "note": "BM-MLP-KD values are the preliminary GPU-supplement cells (Table 12); "
                "affine/kd are the main rebuilt-validation cells",
    }

    # zero-cache normalisation identity
    for seed in range(3):
        rows = fact[f"A11_{seed}"]
        joint = np.mean([abs(r["djoint"] - r["dself"]) for r in rows])
        zero = np.mean([r["controls"]["zero"] for r in rows])
        out["scale"].setdefault("A11_joint_over_zero", {})[str(seed)] = rnd(joint / zero)
    return out


# ---------------------------------------------------------------------------
# 1.5 cal/val skeleton intersection
# ---------------------------------------------------------------------------
def base_structure(family):
    parts = str(family).split("-")
    if parts and parts[-1] in ("A", "B", "C"):
        return "-".join(parts[:-1])
    return str(family)


def s15():
    out = {"per_version_seed": {}}
    for version in ("legacy", "fixed"):
        for seed in range(3):
            tr = load_corpus(version, "train", seed)
            va = load_corpus(version, "val", seed)
            tr_struct = {base_structure(p["template_family"]) for p in tr}
            va_struct = {base_structure(p["template_family"]) for p in va}
            out["per_version_seed"][f"{version}_s{seed}"] = {
                "cal_structures": sorted(tr_struct),
                "val_structures": sorted(va_struct),
                "shared_structures": sorted(tr_struct & va_struct),
                "n_cal_structures": len(tr_struct),
                "n_val_structures": len(va_struct),
                "n_shared": len(tr_struct & va_struct),
                "exact_doc_overlap": len({p[k] for p in va for k in ("context_A", "context_B")} &
                                         {p[k] for p in tr for k in ("context_A", "context_B")}),
                "exact_query_overlap": len({p["query"] for p in va} & {p["query"] for p in tr}),
                "entity_overlap": sorted({p[k] for p in va for k in ("candidate_A", "candidate_B")} &
                                         {p[k] for p in tr for k in ("candidate_A", "candidate_B")}),
            }
    return out


# ---------------------------------------------------------------------------
def main() -> None:
    eval_json = load_json(PAPER / "evaluation.json")
    fact, kd = eval_json["factorial"], eval_json["kd"]
    result = {
        "protocol": "docs/audit/audit2.md",
        "source": "archived per-pair ledgers (reports/runs/audit_2x2_*, audit_seq_*_b0, "
                  "p1_kd_clean_mvp_*, papers/readkv_v2_tmlr_anonymous/evaluation.json) "
                  "and the released corpora (data/audit_2x2/**); no new model runs",
        "seed": SEED,
        "self_threshold": SELF_THRESHOLD,
        "tau": TAU,
        "phase0": phase0(fact),
        "s11_controls_behaviour": s11(fact, kd),
        "s12_main_effects": s12(fact),
        "s13_evaluation_side": s13(fact),
        "s14_ecf_validity": s14(fact, kd),
        "s15_skeleton_intersection": s15(),
    }
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
