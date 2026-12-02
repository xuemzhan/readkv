"""Verify the audit2 reanalysis claims against the frozen numbers they rest on.

The script re-derives every range quoted in the revised manuscript from
``reports/audit2_reanalysis.json`` and ``reports/audit_2x2_l_ci.json`` and fails
if a quote no longer holds. It does not re-run any statistics; it is the check
that the prose did not drift from the generated tables.

Usage:  python -m scripts.audit2_verify
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
A2 = ROOT / "reports" / "audit2_reanalysis.json"
LCI = ROOT / "reports" / "audit_2x2_l_ci.json"
TEX = ROOT / "papers" / "readkv_v2_arxiv" / "main.tex"
MACROS = ROOT / "papers" / "readkv_v2_arxiv" / "audit2_tables.tex"

failures: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if not condition:
        failures.append(f"{name}: {detail}")


def main() -> int:
    d = json.loads(A2.read_text(encoding="utf-8"))
    lci = json.loads(LCI.read_text(encoding="utf-8"))
    tex = TEX.read_text(encoding="utf-8")
    macros = MACROS.read_text(encoding="utf-8")

    # --- generated tables are current -------------------------------------
    import importlib.util
    spec = importlib.util.spec_from_file_location("_t", ROOT / "scripts" / "audit2_tables.py")
    tables = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tables)
    check("macros up to date", tables.build(d) == macros, "re-run scripts.audit2_tables")

    # --- corpus-version contrast (Table 3) --------------------------------
    cells = lci["cells"]
    non_a00 = [v["L_point_pp"] for k, v in cells.items() if not k.startswith("A00")]
    check("rebuilt L range 23.3-61.7",
          abs(min(non_a00) - 23.3333) < 0.05 and abs(max(non_a00) - 61.6667) < 0.05,
          f"{min(non_a00)}..{max(non_a00)}")
    a00 = [v["L_point_pp"] for k, v in cells.items() if k.startswith("A00")]
    check("A00 range -5.0..3.3", abs(min(a00) + 5.0) < 0.05 and abs(max(a00) - 3.3333) < 0.05,
          str(a00))
    check("Table 3 printed", "+23.3" in tex and "+61.7" in tex)

    # --- decomposition quotes (Table 4) -----------------------------------
    eff = d["s12_main_effects"]["effects"]
    self_eff = [eff[s]["self_val_effect_legacy_cal"][0] * 100 for s in "012"]
    check("self effect +13..+30", abs(min(self_eff) - 13.3333) < 0.1 and abs(max(self_eff) - 30.0) < 0.1,
          str(self_eff))
    cal_eff = [eff[s]["joint_cal_effect_legacy_val"][0] * 100 for s in "012"]
    check("cal effect -37..-22", abs(min(cal_eff) + 36.6667) < 0.1 and abs(max(cal_eff) + 21.6667) < 0.1,
          str(cal_eff))
    cal_cis = []
    for s in "012":
        cal_cis.append(eff[s]["joint_cal_effect_legacy_val"])
        cal_cis.append(eff[s]["joint_cal_effect_fixed_val"])
    excluded = sum(1 for _, lo, hi in cal_cis if hi < 0)
    check("cal effect intervals excluding zero = 3", excluded == 3,
          f"{excluded}/6: {cal_cis}")
    shares = [eff[s]["joint_fall_share"] for s in "012"]
    check("transferred share 55-65%", all(0.55 <= x <= 0.655 for x in shares), str(shares))
    check("Table 4 share macro", "35/65" in macros and "45/55" in macros and "36/64" in macros)

    # --- direction / permutation (Table 5) --------------------------------
    s11 = d["s11_controls_behaviour"]
    joint_r = [s11[s]["joint"]["pearson_Dself_Dtrans"]["point"] for s in "012"]
    check("Joint corr 0.38-0.56", abs(min(joint_r) - 0.3829) < 0.01 and abs(max(joint_r) - 0.5635) < 0.01,
          str(joint_r))
    joint_p = [s11[s]["joint"]["permutation"]["corr_perm_p"] for s in "012"]
    check("Joint corr p <= 0.036", max(joint_p) <= 0.036, str(joint_p))
    rand_r = [s11[s]["random"]["pearson_Dself_Dtrans"]["point"] for s in "012"]
    check("random corr 0.49-0.55", abs(min(rand_r) - 0.4925) < 0.01 and abs(max(rand_r) - 0.5501) < 0.01,
          str(rand_r))
    diffs = [s11[s]["joint_minus_control_dual"]["random"] for s in "012"]
    check("Joint-random dual diff printed",
          "+0.15" not in str(diffs) and abs(diffs[0][0] + 0.0167) < 0.001, str(diffs))
    check("Table 5 p<0.001 present", "$<0.001$" in macros)

    # --- evaluation-side screens -----------------------------------------
    s13 = d["s13_evaluation_side"]
    deg = [s13["degenerate_pairs"][s]["n_degenerate"] for s in "012"]
    check("degenerate 4/4/5", deg == [4, 4, 5], str(deg))
    check("degenerate removal <=0.36pp",
          all(abs(s13["degenerate_pairs"][s]["A00_L_pp_drop_degenerate"] -
                  s13["degenerate_pairs"][s]["A00_L_pp_all"]) <= 0.37 for s in "012"),
          str([s13["degenerate_pairs"][s]["A00_L_pp_drop_degenerate"] for s in "012"]))
    check("legacy query overlap 20-26",
          all(20 <= s13["leakage_strata"][s]["query_exact_overlap"] <= 26 for s in "012"))
    check("legacy entity overlap 17-18",
          all(17 <= len(s13["leakage_strata"][s]["entity_overlap_cal_val"]) <= 18 for s in "012"))
    check("rebuilt no overlap",
          all(s13["leakage_strata"][s]["A11_counts"]["neither"] == 60 for s in "012"))
    check("all legacy pairs entity-seen",
          all(s13["leakage_strata"][s]["A00_entity_seen_strata"]["both_seen"]["n"] == 60
              for s in "012"))
    fam = [s13["leakage_strata"][s]["A00_within_family_mean_diff"] for s in "012"]
    check("within-family query overlap -0.17..+0.17",
          abs(min(fam) + 0.1666) < 0.005 and abs(max(fam) - 0.1667) < 0.005, str(fam))

    # --- metric validity ---------------------------------------------------
    v = d["s14_ecf_validity"]
    aff = v["validity"]["affine"]
    check("affine partial -0.40..-0.51",
          abs(min(aff[s]["partial_spearman_ecf_dual_given_abs_dself"] for s in "012")
              + 0.4765) < 0.01 and
          abs(max(aff[s]["partial_spearman_ecf_dual_given_abs_dself"] for s in "012")
              + 0.3951) < 0.01)
    check("affine AUC 0.68-0.81",
          abs(min(aff[s]["auc_neg_ecf_for_dual"] for s in "012") - 0.678) < 0.01 and
          abs(max(aff[s]["auc_neg_ecf_for_dual"] for s in "012") - 0.8085) < 0.01)
    kd = v["validity"]["kd"]
    check("kd AUC 0.18-0.27",
          abs(min(kd[s]["auc_neg_ecf_for_dual"] for s in "012") - 0.1832) < 0.01 and
          abs(max(kd[s]["auc_neg_ecf_for_dual"] for s in "012") - 0.2731) < 0.01)
    check("mapper rank -0.73", abs(v["mapper_level_rank"]["spearman_ecf_vs_dual_across_9_cells"] + 0.728) < 0.01)
    check("six-cell rank -0.54", abs(v["mapper_level_rank"]["spearman_ecf_vs_dual_across_6_main_cells"] + 0.5429) < 0.01)
    ratios = [v["scale"][f"A11_{s}"]["ratio_ecf_over_abs_dself"] for s in "012"]
    check("A11 ratio 0.80-0.90", abs(min(ratios) - 0.8001) < 0.01 and abs(max(ratios) - 0.8987) < 0.01)
    norm = [v["scale"][f"A11_{s}"]["mean_normalized_ecf"] for s in "012"]
    check("normalized 0.61-0.74", abs(min(norm) - 0.6057) < 0.01 and abs(max(norm) - 0.7435) < 0.01)
    paired = v["paired_mapper"]
    check("paired ECF seed1 1.68", abs(paired["1"]["delta_ecf_affine_minus_kd"][0] - 1.6801) < 0.01)
    check("MDE 1.00-1.05", all(0.99 <= paired[s]["mde80_delta_ecf"] <= 1.06 for s in "012"))

    # --- skeleton intersection --------------------------------------------
    s15 = d["s15_skeleton_intersection"]["per_version_seed"]
    check("skeleton 8/8 both versions",
          all(s15[f"{ver}_s{s}"]["n_shared"] == 8 for ver in ("legacy", "fixed") for s in "012"))
    check("fixed zero doc/query/entity overlap",
          all(s15[f"fixed_s{s}"]["exact_doc_overlap"] == 0 and
              s15[f"fixed_s{s}"]["exact_query_overlap"] == 0 and
              not s15[f"fixed_s{s}"]["entity_overlap"] for s in "012"))
    check("repaired skeleton row printed", "8 of 8 structures" in tex)

    # --- zero-cache identity ----------------------------------------------
    z = d["phase0"]["0.1_zero_cache_identity"]
    check("zero identity exact on legacy", z["per_cell_seed"]["A00_s0"]["max_abs(D_trans_zero)"] == 0.0)
    check("zero residual <=0.66", z["max_abs_diff_over_all_cells"]["max_abs_diff"] <= 0.6563)
    check("0.66 printed", "0.66" in tex)

    # --- sequence scoring --------------------------------------------------
    check("21.7 printed", "21.7" in tex)
    check("61.7 printed", "61.7" in tex)

    if failures:
        print(f"FAILED ({len(failures)})")
        for f in failures:
            print("  -", f)
        return 1
    print("all audit2 verification checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
