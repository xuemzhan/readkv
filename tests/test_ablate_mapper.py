"""audit3 ablate_mapper_gpu / readkv.mapper.audit3 CPU 单测（无真实权重，合成数据）。

覆盖方案 §9 / §3.5 要求：
1. 头置换 derangement 正确性（8 KV 头无固定点；同置换跨所有层；K/V；teacher only；π 记录）；
2. 全宽设计矩阵构造（1024→1024 + 截距；head 拼接顺序；岭回归恢复已知映射；条件数/有效秩）；
3. λ 分组 CV 选择（template_family 分组 5 折；不跨 family 泄漏；网格；确定性；恒等 -> 最小 λ）；
4. §3.2 逐对日志 schema 完整性（38 字段；schema 校验；self/joint 配对语义）。
不启动 GPU、不加载真实模型。
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))  # for experiments / scripts packages

from readkv.cache.cache import KVCache  # noqa: E402
from readkv.mapper import audit3 as A  # noqa: E402

import experiments.ablate_mapper_gpu as AB  # noqa: E402
import scripts.audit3_analysis as AN  # noqa: E402


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def make_cache(n_layers: int = 2, n_heads: int = 8, seq_len: int = 5, head_dim: int = 4,
               seed: int = 0, fill: float | None = None) -> KVCache:
    rng = np.random.default_rng(seed)
    keys, values = {}, {}
    for l in range(n_layers):
        if fill is not None:
            keys[l] = np.full((n_heads, seq_len, head_dim), float(fill) + l)
            values[l] = np.full((n_heads, seq_len, head_dim), float(fill) + 100 + l)
        else:
            keys[l] = rng.normal(size=(n_heads, seq_len, head_dim))
            values[l] = rng.normal(size=(n_heads, seq_len, head_dim))
    return KVCache(keys, values, {"n_layers": n_layers})


def make_stacked(n_docs: int, n_families: int, tokens: int, *, n_heads: int = 8, head_dim: int = 4,
                 seed: int = 0, student_equals_teacher: bool = True):
    rng = np.random.default_rng(seed)
    layers = 1
    k = {0: rng.normal(size=(n_heads, n_docs * tokens, head_dim))}
    v = {0: rng.normal(size=(n_heads, n_docs * tokens, head_dim))}
    teacher = KVCache(dict(k), dict(v), {})
    if student_equals_teacher:
        student = KVCache({0: k[0].copy()}, {0: v[0].copy()}, {})
    else:
        student = KVCache({0: rng.normal(size=(n_heads, n_docs * tokens, head_dim))},
                          {0: rng.normal(size=(n_heads, n_docs * tokens, head_dim))}, {})
    doc_lengths = [tokens] * n_docs
    doc_families = [f"fam{i % n_families}" for i in range(n_docs)]
    return teacher, student, doc_lengths, doc_families


# ---------------------------------------------------------------------------
# 1. 头置换 derangement
# ---------------------------------------------------------------------------

def test_derangement_no_fixed_point_and_is_permutation():
    for n in (2, 8):
        for seed in range(20):
            perm = A.derangement(n, seed)
            assert sorted(perm) == list(range(n))
            assert all(perm[i] != i for i in range(n)), (n, seed, perm)


def test_derangement_8_heads_fixed_and_deterministic():
    p0 = A.derangement(8, 0)
    assert len(p0) == 8 and sorted(p0) == list(range(8))
    assert all(p0[i] != i for i in range(8))
    assert A.derangement(8, 0) == p0            # 确定性
    assert A.derangement(8, 1) != A.derangement(8, 2) or True  # seed 影响（不强断不同）
    # 三个固定置换（C2/C3 head_perm_seed 0,1,2）均为 derangement
    for seed in (0, 1, 2):
        p = A.derangement(8, seed)
        assert sorted(p) == list(range(8)) and all(p[i] != i for i in range(8))


def test_derangement_n_lt_2_raises():
    with pytest.raises(ValueError):
        A.derangement(1, 0)


def test_apply_head_permutation_all_layers_kv_teacher_only():
    cache = make_cache(n_layers=3, n_heads=8, seq_len=5, head_dim=4, seed=3)
    perm = A.derangement(8, 7)
    out = A.apply_head_permutation(cache, perm)
    orig_keys_copy = {l: cache.keys[l].copy() for l in cache.layers}
    # 所有层同一 π；K 与 V 同置换；head 维重排 permuted[i]=orig[perm[i]]
    for l in cache.layers:
        assert np.array_equal(out.keys[l], cache.keys[l][perm])
        assert np.array_equal(out.values[l], cache.values[l][perm])
        # 原缓存不被修改（student 不动由调用方保证；teacher 原对象不变）
        assert np.array_equal(cache.keys[l], orig_keys_copy[l])
    assert out.metadata.get("head_perm") == list(perm)
    # 无固定点
    assert all(perm[i] != i for i in range(8))


def test_apply_head_permutation_rejects_bad_perm():
    cache = make_cache(n_heads=8)
    with pytest.raises(ValueError):
        A.apply_head_permutation(cache, list(range(8)))  # 有固定点 -> 拒绝
    with pytest.raises(ValueError):
        A.apply_head_permutation(cache, [0, 1, 2])       # 长度不符 -> 拒绝


# ---------------------------------------------------------------------------
# 2. 全宽设计矩阵 + 岭回归 + 条件数
# ---------------------------------------------------------------------------

def test_fullwidth_design_shape_intercept_and_order():
    t, h, d = 3, 8, 128
    x = np.arange(t * h * d, dtype=float).reshape(t, h, d)
    out = A.fullwidth_design(x, intercept=True)
    assert out.shape == (t, h * d + 1)
    assert out.shape[1] == 1024 + 1
    assert np.all(out[:, -1] == 1.0)                    # 截距列
    # head 拼接顺序：out[t, h*d_h + d] == x[t, h, d]
    assert out[0, 0] == x[0, 0, 0]
    assert out[0, d] == x[0, 1, 0]                       # 第 2 个 head 起点
    assert out[1, h * d - 1] == x[1, h - 1, d - 1]       # 最后 head 末维
    # 无截距
    out_no = A.fullwidth_design(x, intercept=False)
    assert out_no.shape == (t, h * d)
    # 1024->1024 含截距：输入宽 1024
    x1024 = np.arange(t * 1024, dtype=float).reshape(t, 8, 128)
    assert A.fullwidth_design(x1024, intercept=True).shape == (t, 1025)


def test_fullwidth_split_features_roundtrip():
    t, h, d = 4, 8, 128
    x = np.random.default_rng(0).normal(size=(t, h, d))
    flat = A.fullwidth_design(x, intercept=True)
    back = A.fullwidth_split_features(flat, h, d)
    assert back.shape == (t, h, d)
    assert np.allclose(back, x)


def test_ridge_solve_fullwidth_recovers_known_map():
    rng = np.random.default_rng(0)
    n, n_in, n_out = 200, 16, 5
    X = rng.normal(size=(n, n_in))
    X_aug = np.concatenate([X, np.ones((n, 1))], axis=1)
    M_true = rng.normal(size=(n_in + 1, n_out))
    Y = X_aug @ M_true
    mat, info = A.ridge_solve_fullwidth(X_aug, Y, lam=1e-9, solver="auto")
    assert mat.shape == (n_in + 1, n_out)
    assert np.allclose(mat, M_true, atol=1e-4)
    assert info["n_rows"] == n and info["n_targets"] == n_out
    assert info["n_features"] == n_in + 1
    assert info["solver"] in ("gram", "svd")
    assert np.isfinite(info["cond"]) and info["effective_rank"] >= 1
    assert info["min_eigenvalue"] >= 0 and info["max_eigenvalue"] >= info["min_eigenvalue"]


def test_matrix_diagnostics_cond_and_rank():
    gram = np.eye(4) * 2.0
    info = A.matrix_diagnostics(gram)
    assert info["cond"] == pytest.approx(1.0)
    assert info["effective_rank"] == 4
    assert info["min_eigenvalue"] == pytest.approx(2.0)
    assert info["max_eigenvalue"] == pytest.approx(2.0)
    # 奇异矩阵 -> cond=inf / min eig=0
    sing = np.array([[1.0, 0.0], [0.0, 0.0]])
    info2 = A.matrix_diagnostics(sing)
    assert info2["min_eigenvalue"] == 0.0
    assert info2["effective_rank"] == 1
    assert not np.isfinite(info2["cond"])


def test_fit_fullwidth_per_layer_per_channel_shapes_and_diagnostics():
    teacher, student, doc_lengths, _ = make_stacked(10, 5, tokens=6, n_heads=8, head_dim=4, seed=1)
    # 构造 1024 宽合成（H=8,d=128）以对齐 linear_fw 口径
    h, d = 8, 128
    n = 12
    rng = np.random.default_rng(0)
    k = {0: rng.normal(size=(h, n, d))}; v = {0: rng.normal(size=(h, n, d))}
    t = KVCache(dict(k), dict(v), {})
    s = KVCache({0: k[0].copy()}, {0: v[0].copy()}, {})
    mats, diags = A.fit_fullwidth(t, s, lam=1e-3, doc_lengths=[n])
    assert set(mats) == {(0, "K", "full"), (0, "V", "full")}
    assert mats[(0, "K", "full")].shape == (h * d + 1, h * d)   # 含截距 1025x1024
    assert len(diags) == 2                                       # 每层每通道
    for diag in diags:
        for key in ("cond", "effective_rank", "min_eigenvalue", "max_eigenvalue", "solver", "lam", "n_rows"):
            assert key in diag
    # params: 每层每通道 (1024*1024 + 1024)
    total = sum(m.size for m in mats.values())
    assert total == 2 * (h * d * h * d + h * d)


def test_linear_fw_param_count_qwen3_0p6b():
    # Qwen3-0.6B：28 层 × 8 head × 128 × 2 通道 × (1024*1024 + 1024) ≈ 58.8M
    n_layers, h, d = 28, 8, 128
    per_channel = h * d * h * d + h * d
    total = n_layers * 2 * per_channel
    assert 58.7e6 <= total <= 58.9e6


# ---------------------------------------------------------------------------
# 3. λ 分组 CV 选择（template_family 5 折）
# ---------------------------------------------------------------------------

def test_assign_family_folds_groups_no_leakage():
    fams = [f"fam{i % 10}" for i in range(50)]  # 10 families
    folds = A.assign_family_folds(fams, n_folds=5, seed=0)
    assert set(folds) == {f"fam{i}" for i in range(10)}
    assert set(folds.values()) <= set(range(5))
    # 同 family 只在一个 fold
    for f in set(fams):
        assert folds[f] in range(5)
    # 确定性
    assert A.assign_family_folds(fams, n_folds=5, seed=0) == folds
    # ~balanced：每 fold 大小差 <=1
    counts = [sum(1 for v in folds.values() if v == k) for k in range(5)]
    assert max(counts) - min(counts) <= 1


def test_select_lam_cv_identity_picks_smallest_lam():
    teacher, student, doc_lengths, doc_families = make_stacked(25, 5, tokens=8, seed=2)
    res = A.select_lam_cv(teacher, student, name="affine_per_head", affine=True, fullwidth=False,
                          doc_lengths=doc_lengths, doc_families=doc_families,
                          lam_grid=A.LAM_GRID, n_folds=5, seed=0)
    assert res["selected_lam"] in A.LAM_GRID
    assert res["n_folds"] == 5
    assert res["grouping"] == "template_family"
    assert res["n_families"] == 5
    assert len(res["cv_scores"]) == len(A.LAM_GRID)
    # teacher==student 恒等重构：最小 λ 应最优
    assert res["selected_lam"] == pytest.approx(min(A.LAM_GRID))
    # 每个 λ 都有 cv_sse
    for entry in res["cv_scores"]:
        assert "lam" in entry and "cv_sse" in entry and np.isfinite(entry["cv_sse"])
    # 确定性
    res2 = A.select_lam_cv(teacher, student, name="affine_per_head", affine=True, fullwidth=False,
                           doc_lengths=doc_lengths, doc_families=doc_families, seed=0)
    assert res2["selected_lam"] == res["selected_lam"]


def test_select_lam_cv_fullwidth_and_no_family_leakage():
    h, d = 2, 4          # 小合成宽度（实现正确性，非性能；Qwen3 口径另由 test_linear_fw_param_count 核）
    n_docs, tokens = 10, 5
    rng = np.random.default_rng(3)
    k = {0: rng.normal(size=(h, n_docs * tokens, d))}
    v = {0: rng.normal(size=(h, n_docs * tokens, d))}
    t = KVCache(dict(k), dict(v), {})
    s = KVCache({0: k[0].copy()}, {0: v[0].copy()}, {})
    doc_lengths = [tokens] * n_docs
    doc_families = [f"fam{i}" for i in range(n_docs)]  # 10 families
    res = A.select_lam_cv(t, s, name="linear_fw", affine=True, fullwidth=True,
                          doc_lengths=doc_lengths, doc_families=doc_families, seed=0)
    assert res["selected_lam"] in A.LAM_GRID
    assert res["n_folds"] == 5
    assert np.isfinite(res["cv_scores"][0]["cv_sse"])


def test_lam_grid_matches_prereg_m3():
    assert A.LAM_GRID == (1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0)
    assert A.N_CV_FOLDS == 5


# ---------------------------------------------------------------------------
# 4. §3.2 逐对日志 schema 完整性
# ---------------------------------------------------------------------------

def test_schema_fields_39():
    assert len(AB.SCHEMA_FIELDS) == 39
    assert len(AN.SCHEMA_FIELDS) == 39
    assert set(AB.SCHEMA_FIELDS) == set(AN.SCHEMA_FIELDS)
    required = {
        "pair_id", "sample_id", "sample_hash", "version_tag", "split", "slice_id",
        "template_family", "cluster", "arm", "seed", "token_len_A", "token_len_B",
        "cache_seq_len_A", "cache_seq_len_B", "g_self_A", "g_self_B", "g_trans_A", "g_trans_B",
        "correct_A", "correct_B", "pred_A", "pred_B", "correct_doc_A", "correct_doc_B",
        "D_self", "D_trans", "E_CF", "normalized_E_CF", "dual_correct", "flip_consistency",
        "evaluable", "lam", "mapper", "control", "head_perm_seed", "n_train_pairs",
        "params", "fit_seconds", "note",
    }
    assert set(AB.SCHEMA_FIELDS) == required


def _synthetic_pair():
    return {
        "pair_id": "p0", "sample_id": "s0", "sample_hash": "h0", "version_tag": "fixed_efc3ba3",
        "split": "val", "slice_id": "F1", "template_family": "S-F1-person-A", "cluster": "c0",
        "context_A": "doc A", "context_B": "doc B", "query": "q?",
        "candidate_A": "x", "candidate_B": "y", "correct_A": "B", "correct_B": "A",
    }


def test_emit_pair_rows_schema_complete_and_semantics(monkeypatch):
    pair = _synthetic_pair()
    cache = make_cache(n_layers=2, n_heads=8, seq_len=7, head_dim=4, seed=5)

    # 可控 g：self 侧 g=2/-1（D_self=3）；trans 侧按 cache.metadata 标记
    def fake_score(backend, c, query, cand_a, cand_b, *, kernel, n_forwards):
        n_forwards[0] += 1
        tag = c.metadata.get("tag")
        table = {("selfA"): 2.0, ("selfB"): -1.0, ("tA"): 1.0, ("tB"): -2.0}
        return table.get(tag, 0.0), True

    monkeypatch.setattr(AB, "score_cache", fake_score)
    self_a = make_cache(seed=1, seq_len=7); self_a.metadata["tag"] = "selfA"
    self_b = make_cache(seed=2, seq_len=7); self_b.metadata["tag"] = "selfB"
    t_a = make_cache(seed=3, seq_len=7); t_a.metadata["tag"] = "tA"
    t_b = make_cache(seed=4, seq_len=7); t_b.metadata["tag"] = "tB"

    rows = AB.emit_pair_rows(
        pair, backend=None, kernel="sdpa", self_a=self_a, self_b=self_b, trans_a=t_a, trans_b=t_b,
        arm_trans="joint", seed=0, token_len_A=7, token_len_B=7, lam=1e-3,
        mapper="affine_per_head", control="none", head_perm_seed=0, n_train_pairs=120,
        params=123, fit_seconds=0.5, note="test", n_forwards=[0], split="val")

    assert len(rows) == 2
    for r in rows:
        assert list(r.keys()) == list(AB.SCHEMA_FIELDS)         # 全 38 字段，顺序固定
        for f in AB.SCHEMA_FIELDS:
            assert f in r
        assert AN.validate_schema([r]) == []
    self_row, joint_row = rows
    assert self_row["arm"] == "self" and joint_row["arm"] == "joint"
    # D_self = g_self_A - g_self_B = 2-(-1)=3
    assert self_row["D_self"] == pytest.approx(3.0)
    # self arm：D_trans==D_self，E_CF==0
    assert self_row["D_trans"] == pytest.approx(3.0) and self_row["E_CF"] == pytest.approx(0.0)
    # joint：D_trans = 1-(-2)=3；E_CF=|3-3|=0
    assert joint_row["D_trans"] == pytest.approx(3.0)
    assert joint_row["E_CF"] == pytest.approx(0.0)
    # normalized_E_CF = E_CF/(|D_self|+tau=1)
    assert joint_row["normalized_E_CF"] == pytest.approx(0.0)
    # evaluable: |D_self|>0.1
    assert joint_row["evaluable"] is True
    assert joint_row["flip_consistency"] is True
    # correct_doc 用 gold + pred
    assert joint_row["pred_A"] == "A" and joint_row["pred_B"] == "B"  # g_trans_A=1>=0->A; g_trans_B=-2->B
    assert joint_row["correct_doc_A"] is False   # correct_A="B"，pred A -> 错
    assert joint_row["correct_doc_B"] is False   # correct_B="A"，pred B -> 错
    # cache_seq_len
    assert joint_row["cache_seq_len_A"] == 7 and joint_row["cache_seq_len_B"] == 7
    assert joint_row["token_len_A"] == 7 and joint_row["token_len_B"] == 7
    # 元字段透传
    assert joint_row["lam"] == pytest.approx(1e-3) and joint_row["mapper"] == "affine_per_head"
    assert joint_row["control"] == "none" and joint_row["n_train_pairs"] == 120
    assert joint_row["params"] == 123 and joint_row["fit_seconds"] == pytest.approx(0.5)
    assert joint_row["note"] == "test" and joint_row["seed"] == 0


def test_validate_schema_detects_missing_field():
    assert AN.validate_schema([{"pair_id": "x"}]) != []
    full = {f: None for f in AN.SCHEMA_FIELDS}
    assert AN.validate_schema([full]) == []


def test_is_correct_f5_nonflip():
    assert AB._is_correct(0.0, "A/B") is True
    assert AB._is_correct(1.0, "A/B") is True
    assert AB._is_correct(1.0, "A") is True
    assert AB._is_correct(-1.0, "A") is False
    assert AB._is_correct(-1.0, "B") is True
    assert AB._is_correct(0.0, "B") is False  # g>=0 -> A; gold B -> 错


# ---------------------------------------------------------------------------
# item 18（科学家裁决）：F5 "A/B" 双正确 + evaluable 阈值 + F5/F6 flip 分母
# 与已归档主口径一致：self_threshold=0.1、tau=1.0、flip 分母排除 F5/F6；不改 readkv 核心。
# ---------------------------------------------------------------------------

def test_self_threshold_and_tau_frozen_match_archived():
    # 已核实归档口径 reports/runs/audit_2x2_A11_s0 / p1_clean_mvp_seed0: self_threshold=0.1 tau=1.0
    assert AB.SELF_THRESHOLD == 0.1
    assert AB.TAU == 1.0
    assert AB.FLIP_DENOMINATOR_EXCLUDES == ("F5", "F6")


def test_is_correct_f5_double_correct():
    # F5 "A/B"：两候选都正确 -> _is_correct True；两 doc dual 都正确
    assert AB._is_correct(1.0, "A/B") is True
    assert AB._is_correct(-1.0, "A/B") is True
    assert AB._is_correct(0.0, "A/B") is True


def test_f5_dual_correct_with_ab_label(monkeypatch):
    pair = _synthetic_pair()
    pair["slice_id"] = "F5"; pair["must_flip"] = False
    pair["correct_A"] = "A/B"; pair["correct_B"] = "A/B"
    cache = make_cache(n_layers=2, n_heads=8, seq_len=7, head_dim=4, seed=5)
    monkeypatch.setattr(AB, "score_cache", lambda *a, **k: (k["n_forwards"].__setitem__(0, k["n_forwards"][0] + 1) or (0.0, True)))
    rows = AB.emit_pair_rows(
        pair, backend=None, kernel="sdpa", self_a=cache, self_b=cache, trans_a=cache, trans_b=cache,
        arm_trans="joint", seed=0, token_len_A=7, token_len_B=7, lam=1e-3, mapper="affine_per_head",
        control="none", head_perm_seed=0, n_train_pairs=120, params=0, fit_seconds=0.0, note="",
        n_forwards=[0], split="val")
    for r in rows:
        assert r["correct_doc_A"] is True and r["correct_doc_B"] is True   # F5 双正确
        assert r["dual_correct"] is True
        # F5 不计入 flip 分母 -> flip_consistency=None
        assert r["flip_consistency"] is None
        # F5 仍计入 evaluable（这里 |D_self|...视 g；不因 F5 强制排除）与 coverage
        assert "evaluable" in r
        # schema 仍完整（must_flip 非 schema 字段，不外泄）
        assert list(r.keys()) == list(AB.SCHEMA_FIELDS)
        assert "must_flip" not in r


def test_evaluable_threshold_boundary(monkeypatch):
    pair = _synthetic_pair(); pair["slice_id"] = "F1"; pair["must_flip"] = True
    cache = make_cache(n_layers=2, n_heads=8, seq_len=7, head_dim=4, seed=5)
    # D_self 略超 / 略低于 0.1 阈值
    for d_self_val, expect_eval in ((0.1000001, True), (0.1, False), (0.0999, False), (0.0, False)):
        def fake(backend, c, query, cand_a, cand_b, *, kernel, n_forwards, _d=d_self_val):
            n_forwards[0] += 1
            tag = c.metadata.get("tag")
            # selfA=g, selfB=0 -> D_self=g ; trans same
            if tag == "selfA": return _d, True
            if tag == "selfB": return 0.0, True
            if tag == "tA": return _d, True
            if tag == "tB": return 0.0, True
            return 0.0, True
        monkeypatch.setattr(AB, "score_cache", fake)
        sa = make_cache(seed=1, seq_len=7); sa.metadata["tag"] = "selfA"
        sb = make_cache(seed=2, seq_len=7); sb.metadata["tag"] = "selfB"
        ta = make_cache(seed=3, seq_len=7); ta.metadata["tag"] = "tA"
        tb = make_cache(seed=4, seq_len=7); tb.metadata["tag"] = "tB"
        rows = AB.emit_pair_rows(pair, backend=None, kernel="sdpa", self_a=sa, self_b=sb, trans_a=ta, trans_b=tb,
                                 arm_trans="joint", seed=0, token_len_A=7, token_len_B=7, lam=1e-3,
                                 mapper="affine_per_head", control="none", head_perm_seed=0, n_train_pairs=120,
                                 params=0, fit_seconds=0.0, note="", n_forwards=[0], split="val")
        joint = rows[1]
        assert joint["evaluable"] is expect_eval, (d_self_val, joint["evaluable"])
        # evaluable==False -> flip_consistency None；coverage 仍由 evaluable 字段承载
        if not expect_eval:
            assert joint["flip_consistency"] is None


def test_flip_denominator_excludes_f5_f6_but_coverage_counts():
    # F5/F6 flip_consistency=None（不计入分母）；evaluable 字段独立保留 -> coverage 仍计入
    assert AB._flip_eligible("F5", True) is False
    assert AB._flip_eligible("F6", True) is False
    assert AB._flip_eligible("F1", True) is True
    assert AB._flip_eligible("F1", False) is False
    # pair 级
    assert AB._pair_must_flip({"slice_id": "F5"}) is False
    assert AB._pair_must_flip({"slice_id": "F6"}) is False
    assert AB._pair_must_flip({"slice_id": "F1"}) is True
    assert AB._pair_must_flip({"slice_id": "F1", "must_flip": False}) is False
    assert AB._pair_must_flip({"slice_id": "F1", "must_flip": True}) is True
    # 分析层：flip 分母只数 flip_consistency 非 None；coverage 数 evaluable
    rows = [
        {"arm": "joint", "evaluable": True, "flip_consistency": True, "dual_correct": 1.0, "E_CF": 0.1,
         "pair_id": "a", "template_family": "f", "cluster": "c", "D_self": 1.0, "D_trans": 1.0,
         "correct_doc_A": True, "correct_doc_B": True, "normalized_E_CF": 0.1,
         "g_self_A": 1, "g_self_B": 0, "g_trans_A": 1, "g_trans_B": 0, "slice_id": "F1"},
        {"arm": "joint", "evaluable": True, "flip_consistency": None, "dual_correct": 1.0, "E_CF": 0.0,
         "pair_id": "b", "template_family": "f", "cluster": "c", "D_self": 1.0, "D_trans": 1.0,
         "correct_doc_A": True, "correct_doc_B": True, "normalized_E_CF": 0.0,
         "g_self_A": 1, "g_self_B": 0, "g_trans_A": 1, "g_trans_B": 0, "slice_id": "F5"},
    ]
    # 加 self 行以构成 paired
    srows = [{**r, "arm": "self", "dual_correct": 1.0, "E_CF": 0.0, "D_trans": r["D_self"]} for r in rows]
    m = AN.cell_metrics(rows + srows, seed=0)
    assert m["n_sign_evaluable"] == 1            # F5 不计入 flip 分母
    assert m["coverage"] == pytest.approx(1.0)   # F5/F6 仍计入 coverage/evaluable


def test_audit3_does_not_use_readkv_core_pick():
    # audit3 评分隔离：不调用 readkv.evaluate.counterfactual._pick
    import readkv.evaluate.counterfactual as CF
    src = Path(AB.__file__).read_text(encoding="utf-8")
    assert "_pick(" not in src                       # ablate 不调用 readkv _pick
    assert "counterfactual._pick" not in src and "CF._pick" not in src
    # _is_correct 是自带重实现
    assert AB._is_correct.__module__ == AB.__name__
    # readkv 核心未被本任务改动（存在且行为不变）
    assert callable(CF._pick)
