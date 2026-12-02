"""E4 sealed_eval_gpu / build_sealed_set CPU 单测（合成数据，不加载真实权重，不跑 GPU）。"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from scripts import build_sealed_set as BSS  # noqa: E402
import experiments.sealed_eval_gpu as SEV  # noqa: E402


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_sealed_set_24_structures_10_pairs_and_acceptance(tmp_path):
    manifest = BSS.build_sealed_set(tmp_path / "sealed", structures=24, pairs_per_structure=10, seed=2027)
    assert manifest["n_structures"] == 24
    assert manifest["n_families"] == 24
    assert manifest["n_pairs"] == 240
    assert manifest["pairs_per_structure_min"] >= 10
    acc = manifest["acceptance"]
    assert acc["all_mandatory_pass"] is True
    assert acc["skeleton_intersection_empty"] is True
    assert acc["verbatim_doc_overlap_empty"] is True
    assert acc["query_overlap_empty"] is True
    assert acc["entity_overlap_empty"] is True
    assert acc["candidate_distinctness"] is True
    assert acc["gold_audit"]["passed"] is True
    assert acc["n_pairs_per_structure_ok"] is True
    # 24 个全新句式结构，不与 S-*/U-* 重叠
    samples = [json.loads(l) for l in (tmp_path / "sealed" / "cf_pairs_sealed_v3.jsonl").read_text().splitlines() if l.strip()]
    fams = {p["template_family"] for p in samples}
    assert len(fams) == 24
    assert all(f.startswith("X-SEALED-") for f in fams)
    assert not any(f.startswith("S-") or f.startswith("U-") for f in fams)
    # 不改动既有 data/
    assert (ROOT / "data" / "audit_2x2" / "fixed" / "train_seed0.jsonl").exists()
    # per-sample hash + file sha256 in manifest
    assert len(manifest["sample_hashes"]) == 240
    assert manifest["file_sha256"]["cf_pairs_sealed_v3.jsonl"] == _sha(tmp_path / "sealed" / "cf_pairs_sealed_v3.jsonl")


def test_sealed_set_deterministic_seed(tmp_path):
    a = BSS.build_sealed_set(tmp_path / "a", seed=2027)
    b = BSS.build_sealed_set(tmp_path / "b", seed=2027)
    sa = (tmp_path / "a" / "cf_pairs_sealed_v3.jsonl").read_bytes()
    sb = (tmp_path / "b" / "cf_pairs_sealed_v3.jsonl").read_bytes()
    assert sa == sb
    assert a["file_sha256"] == b["file_sha256"]


def test_sealed_set_does_not_modify_v21(tmp_path):
    v21 = ROOT / "data" / "tasks" / "cf_pairs.jsonl"
    before = _sha(v21)
    BSS.build_sealed_set(tmp_path / "sealed", seed=2027)
    assert _sha(v21) == before


def test_audit_gold_hook():
    good = [{"pair_id": "x", "candidate_A": "a", "candidate_B": "b", "correct_A": "A",
             "correct_B": "B", "context_A": "1", "context_B": "2", "must_flip": True}]
    assert BSS.audit_gold(good)["passed"] is True
    assert BSS.gold_audit_hook(good) is True
    bad = [{"pair_id": "x", "candidate_A": "a", "candidate_B": "a", "correct_A": "A",
            "correct_B": "B", "context_A": "1", "context_B": "2", "must_flip": True}]
    assert BSS.audit_gold(bad)["passed"] is False
    assert BSS.gold_audit_hook(bad) is False


def test_skeleton_hash_masks_entities_and_numbers():
    e = ["SN-001", "SN-002"]
    s1 = BSS.skeleton_signature("name SN-001 on 2027-01-01 ref 42", e)
    s2 = BSS.skeleton_signature("name SN-002 on 2033-05-05 ref 99", e)
    assert s1 == s2  # 实体/日期/数字掩码后结构相同
    assert BSS.skeleton_hash("name SN-001 on 2027-01-01 ref 42", e) == BSS.skeleton_hash("name SN-002 on 2033-05-05 ref 99", e)


def test_verify_prereg_hash_rejects_mismatch(tmp_path):
    prereg = tmp_path / "prereg.yaml"
    prereg.write_text("version: 4.0-draft\nfrozen: false\n", encoding="utf-8")
    good = _sha(prereg)
    SEV.verify_prereg_hash(prereg, good)  # 不抛
    with pytest.raises(ValueError):
        SEV.verify_prereg_hash(prereg, "0" * 64)


def test_verify_manifest_hash_and_acceptance(tmp_path):
    manifest = BSS.build_sealed_set(tmp_path / "sealed", seed=2027)
    mp = tmp_path / "sealed" / "manifest.json"
    m, pairs, samples = SEV.verify_manifest(mp)
    assert len(pairs) == 240
    assert m["acceptance"]["all_mandatory_pass"] is True
    # 篡改样本文件 -> 拒绝
    txt = samples.read_text(encoding="utf-8").splitlines()
    txt[0] = json.dumps({**json.loads(txt[0]), "query": "tampered"}, ensure_ascii=False)
    samples.write_text("\n".join(txt) + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        SEV.verify_manifest(mp)


def test_sealed_cli_no_tuning_options():
    # 单次运行，不提供任何调参选项
    actions = {a.dest for a in SEV.parse_args([
        "--run-id", "audit3_sealed_affine_s0", "--manifest", "m.json", "--prereg-hash", "x",
        "--mapper", "affine_per_head", "--seed", "0"]).__dict__.items()} if False else None
    ns = SEV.parse_args(["--run-id", "audit3_sealed_affine_s0", "--manifest", "m.json",
                         "--prereg-hash", "x", "--mapper", "affine_per_head", "--seed", "0"])
    forbidden = {"lam", "n_train", "drop_overlap", "head_perm_seed", "control", "kd_epochs", "lr",
                 "kd_lr", "huber_delta", "n_resamples", "dtype", "kernel", "lam_grid", "n-train"}
    assert not (set(vars(ns)) & forbidden)
    assert ns.mapper in ("affine_per_head", "kd_only")


def test_resolve_train_requires_fixed_dir(tmp_path):
    class A:  # minimal args
        train = str(tmp_path / "evil.jsonl")
    (tmp_path / "evil.jsonl").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        SEV.resolve_train(A(), 0)
    # sealed 不得用于训练
    class B:
        train = None
    # 默认路径在 data/audit_2x2/fixed/
    p = SEV.resolve_train(B(), 0)
    assert p.parent == SEV.FIXED_TRAIN_DIR and p.exists()
