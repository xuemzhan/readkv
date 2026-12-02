"""Contract tests for the audit2 reanalysis artifacts (CPU only).

These tests do not re-run statistics; they check that the generated JSON and the
generated LaTeX macros exist, agree with each other, and that the manuscript's
verification gate passes. They are skipped when the artifacts are absent.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "reports" / "audit2_reanalysis.json"
MACROS = ROOT / "papers" / "readkv_v2_arxiv" / "audit2_tables.tex"

pytestmark = pytest.mark.skipif(
    not DATA.exists() or not MACROS.exists(),
    reason="audit2 artifacts not generated (run scripts.audit2_reanalysis and scripts.audit2_tables)",
)


def test_zero_cache_identity_contract():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    z = d["phase0"]["0.1_zero_cache_identity"]["per_cell_seed"]
    assert z["A00_s0"]["max_abs(D_trans_zero)"] == 0.0
    assert z["A10_s1"]["max_abs(D_trans_zero)"] == 0.0
    assert d["phase0"]["0.1_zero_cache_identity"]["max_abs_diff_over_all_cells"]["max_abs_diff"] <= 0.6563


def test_direction_contract():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    s = d["s11_controls_behaviour"]
    for seed in "012":
        assert s[seed]["joint"]["permutation"]["corr_perm_p"] <= 0.036
        # the statistics-only control must retain comparable alignment
        assert s[seed]["random"]["pearson_Dself_Dtrans"]["point"] > 0.4
        # Joint must not beat the random control on dual correctness
        assert s[seed]["joint_minus_control_dual"]["random"][0] <= 0.0


def test_skeleton_contract():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    cells = d["s15_skeleton_intersection"]["per_version_seed"]
    for version in ("legacy", "fixed"):
        for seed in "012":
            assert cells[f"{version}_s{seed}"]["n_shared"] == 8
    for seed in "012":
        assert not cells[f"fixed_s{seed}"]["entity_overlap"]


def test_manuscript_gate():
    import importlib.util

    spec = importlib.util.spec_from_file_location("_verify", ROOT / "scripts" / "audit2_verify.py")
    verify = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verify)
    assert verify.main() == 0
