"""audit3（protocol-v4.0-draft，E1/E2/E5）共享映射器工具。

实现方案 `docs/audit/GPU_experiment_plan_audit2.md` §4/§11 与 prereg
`configs/prereg/gpu_followup_v4.0.yaml`（**未冻结草案**，本模块只读不写）规定的
三个 mapper 族 + 控制变换 + λ 选择 + 重构诊断。纯 CPU/numpy，可单测。

- ``affine_per_head``：逐层逐头 K/V 仿射（128→128 + 截距），ridge λ；
- ``ridge_per_head``：逐层逐头 K/V 线性（128→128 **无截距**），ridge λ；
- ``linear_fw``：每层每通道 **全宽 1024→1024** 岭回归 **含截距**，
  λ 由 template_family 分组 5 折 CV 选（或显式给定）。

λ=cv：`LAM_GRID`（沿用 prereg M3 冻结网格 {1e-5..1}，不新增阈值），
**按 template_family 分组 5 折**；选择标准 = held-out 重构 SSE 最小。
此网格/判据为实现层对方案歧义的显式选择，须上报 PI/科学家复核，不视为冻结判据。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

import numpy as np

from readkv.cache.cache import KVCache
from readkv.mapper.base import affine_design, ridge_solve
from readkv.mapper.representation import AffineMapper, RidgeMapper

MAPPERS = ("affine_per_head", "ridge_per_head", "linear_fw")
CONTROLS = ("none", "identity", "head_perm", "layer_perm", "shuffled_target")
CHANNELS = ("K", "V")

# prereg M3 冻结 λ 网格；λ=cv 在此网格上做族分组 5 折选择。
LAM_GRID: tuple[float, ...] = (1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0)
N_CV_FOLDS = 5

# M5 shuffled_target 对齐规则：同长度类不足 10 对 -> 全局行打乱。
SHUFFLED_TARGET_MIN_LENGTH_CLASS = 10

# readkv KVCache key 空间；Qwen3 8 KV heads × 128 head_dim = 1024/通道。
def _as2d(a: np.ndarray) -> np.ndarray:
    return np.asarray(a, dtype=np.float64).reshape(-1, a.shape[-1])


# ---------------------------------------------------------------------------
# 控制变换（只作用于 teacher 缓存；student 不动）
# ---------------------------------------------------------------------------

def derangement(n: int, seed: int) -> list[int]:
    """长度 n 的固定 derangement（无固定点），seed 确定性生成。"""
    if n < 2:
        raise ValueError(f"derangement needs n>=2, got {n}")
    rng = np.random.default_rng(seed)
    while True:
        perm = rng.permutation(n)
        if not any(int(perm[i]) == i for i in range(n)):
            return [int(x) for x in perm]


def permutation(n: int, seed: int) -> list[int]:
    """长度 n 的固定置换（允许不动点；用于 layer_perm）。"""
    rng = np.random.default_rng(seed)
    perm = rng.permutation(n)
    return [int(x) for x in perm]


def apply_head_permutation(cache: KVCache, perm: Sequence[int]) -> KVCache:
    """固定头置换：permuted[i] = orig[perm[i]]；K/V 同置换；所有层同一 π；teacher only。"""
    n_heads = cache.layer(cache.layers[0])[0].shape[0]
    perm = [int(x) for x in perm]
    if sorted(perm) != list(range(n_heads)):
        raise ValueError(f"head permutation must be a permutation of 0..{n_heads - 1}, got {perm}")
    if any(perm[i] == i for i in range(n_heads)):
        raise ValueError(f"head_perm requires a derangement (no fixed point), got {perm}")
    keys = {l: np.ascontiguousarray(cache.keys[l][perm]) for l in cache.layers}
    values = {l: np.ascontiguousarray(cache.values[l][perm]) for l in cache.layers}
    meta = dict(cache.metadata)
    meta["head_perm"] = list(perm)
    return KVCache(keys, values, meta)


def apply_layer_permutation(cache: KVCache, perm: Sequence[int]) -> KVCache:
    """固定层置换：re-keyed[s] = orig[perm[s]]（M6 layer_perm；teacher only）。"""
    layers = cache.layers
    perm = [int(x) for x in perm]
    if sorted(perm) != list(range(len(layers))):
        raise ValueError(f"layer permutation must cover 0..{len(layers) - 1}, got {perm}")
    src = {l: layers[l] if isinstance(l, int) else l for l in layers}
    ordered = sorted(layers)
    keys: dict[int, np.ndarray] = {}
    values: dict[int, np.ndarray] = {}
    for s, orig_idx in enumerate(perm):
        orig_layer = ordered[orig_idx]
        keys[s] = cache.keys[orig_layer].copy()
        values[s] = cache.values[orig_layer].copy()
    meta = dict(cache.metadata)
    meta["layer_perm"] = list(perm)
    _ = src
    return KVCache(keys, values, meta)


# ---------------------------------------------------------------------------
# 全宽设计矩阵
# ---------------------------------------------------------------------------

def fullwidth_design(X_heads: np.ndarray, *, intercept: bool = True) -> np.ndarray:
    """(T, H, d) -> (T, H*d[+1])：把所有 head 拼成全宽输入；可追加常数列。"""
    x = np.asarray(X_heads, dtype=np.float64)
    if x.ndim != 3:
        raise ValueError(f"expected (T,H,d), got {x.shape}")
    t, h, d = x.shape
    flat = x.reshape(t, h * d)
    if intercept:
        return np.concatenate([flat, np.ones((t, 1))], axis=1)
    return flat


def fullwidth_split_features(X_flat: np.ndarray, n_heads: int, head_dim: int) -> np.ndarray:
    """全宽输入 (T, H*d[+1]) -> (T, H, d)，去掉截距列。"""
    x = np.asarray(X_flat, dtype=np.float64)
    core = x[..., : n_heads * head_dim]
    return core.reshape(core.shape[:-1] + (n_heads, head_dim))


# ---------------------------------------------------------------------------
# ridge 求解 + 条件数/有效秩诊断
# ---------------------------------------------------------------------------

def matrix_diagnostics(gram: np.ndarray) -> dict[str, float]:
    """X^T X 的条件数 / 有效秩 / 最小 / 最大特征值。"""
    g = np.asarray(gram, dtype=np.float64)
    eig = np.linalg.eigvalsh((g + g.T) / 2.0)
    eig = np.maximum(eig, 0.0)
    max_eig = float(eig.max()) if eig.size else 0.0
    min_eig = float(eig.min()) if eig.size else 0.0
    cond = float(max_eig / min_eig) if min_eig > 0 else float("inf")
    # effective rank: singular values > tol（对称 PSD 用 sqrt(eig)）
    svals = np.sqrt(eig)
    tol = (svals.max() if svals.size else 0.0) * max(g.shape) * np.finfo(float).eps
    eff_rank = int((svals > tol).sum())
    return {
        "cond": cond,
        "effective_rank": eff_rank,
        "min_eigenvalue": min_eig,
        "max_eigenvalue": max_eig,
        "n_features": int(g.shape[0]),
    }


def ridge_solve_fullwidth(
    X: np.ndarray, Y: np.ndarray, lam: float, *, solver: str = "auto"
) -> tuple[np.ndarray, dict[str, Any]]:
    """全宽岭回归：min ||X M − Y||² + λ||M||²；返回 (M, diagnostics)。

    solver: "gram" 显式解 (XᵀX+λI)；"svd" 对偶 SVD 形式；"auto"：
    cond(XᵀX) > 1e8 或 gram 求解失败时改用 SVD 并记录（方案 M1 要求注明求解方式）。
    截距列（全 1）同样计入岭惩罚（与 readkv.mapper.base.ridge_solve 一致）。
    """
    x = np.asarray(X, dtype=np.float64)
    y = np.asarray(Y, dtype=np.float64)
    if x.ndim != 2 or y.ndim != 2 or x.shape[0] != y.shape[0]:
        raise ValueError("X/Y must be 2-D with equal rows")
    n_feat = x.shape[1]
    gram = x.T @ x
    diag = matrix_diagnostics(gram)
    xty = x.T @ y
    reg = gram + float(lam) * np.eye(n_feat)
    chosen = solver
    if solver == "auto":
        chosen = "svd" if (not np.isfinite(diag["cond"]) or diag["cond"] > 1e8) else "gram"
    if chosen == "gram":
        try:
            mat = np.linalg.solve(reg, xty)
        except np.linalg.LinAlgError:
            chosen = "svd"
            mat = _svd_ridge_solve(x, y, float(lam))
    elif chosen == "svd":
        mat = _svd_ridge_solve(x, y, float(lam))
    else:
        raise ValueError(f"unknown solver {solver!r}")
    info = {**diag, "solver": chosen, "lam": float(lam),
            "n_rows": int(x.shape[0]), "n_targets": int(y.shape[1])}
    return mat, info


def _ridge_fw_solve_light(X: np.ndarray, Y: np.ndarray, lam: float) -> np.ndarray:
    """CV 内部：仅求解，不算 eigvalsh/SVD 诊断。"""
    n_feat = X.shape[1]
    gram = X.T @ X + float(lam) * np.eye(n_feat)
    xty = X.T @ Y
    try:
        return np.linalg.solve(gram, xty)
    except np.linalg.LinAlgError:
        return np.linalg.lstsq(gram, xty, rcond=None)[0]


def _svd_ridge_solve(X: np.ndarray, Y: np.ndarray, lam: float) -> np.ndarray:
    """对偶/主 SVD 岭：X=U S Vᵀ -> M = V (S/(S²+λ)) Uᵀ Y（无显式 λI 求逆）。"""
    u, s, vt = np.linalg.svd(X, full_matrices=False)
    s_inv_reg = s / (s * s + float(lam))
    return vt.T @ (s_inv_reg[:, None] * (u.T @ Y))


def reconstruction_r2_per_channel(X: np.ndarray, Y: np.ndarray, Yhat: np.ndarray) -> np.ndarray:
    """逐输出通道 R² = 1 − SS_res/SS_tot；返回 (n_outputs,)。"""
    y = np.asarray(Y, dtype=np.float64)
    yhat = np.asarray(Yhat, dtype=np.float64)
    ss_res = ((y - yhat) ** 2).sum(axis=0)
    ss_tot = ((y - y.mean(axis=0)) ** 2).sum(axis=0)
    out = np.ones(y.shape[1])
    nz = ss_tot > 0
    out[nz] = 1.0 - ss_res[nz] / ss_tot[nz]
    zero_tot = ~nz
    out[zero_tot] = np.where(ss_res[zero_tot] == 0, 1.0, 0.0)
    return out


# ---------------------------------------------------------------------------
# 映射器对象
# ---------------------------------------------------------------------------

@dataclass
class FittedMapper:
    """统一 transform 接口；matrix key = (layer, channel, head) 或 (layer, channel, 'full')。"""

    name: str
    lam: float
    matrices: dict[tuple[int, str, Any], np.ndarray] = field(default_factory=dict)
    affine: bool = True
    fullwidth: bool = False
    n_heads: int = 8
    head_dim: int = 128
    params: int = 0
    fit_seconds: float = 0.0
    diagnostics: dict[str, Any] = field(default_factory=dict)

    def transform(self, teacher: KVCache) -> KVCache:
        out_k: dict[int, np.ndarray] = {}
        out_v: dict[int, np.ndarray] = {}
        for layer in teacher.layers:
            k, v = teacher.layer(layer)
            out_k[layer] = self._apply(k, layer, "K")
            out_v[layer] = self._apply(v, layer, "V")
        meta = dict(teacher.metadata)
        meta["mapper"] = self.name
        return KVCache(out_k, out_v, meta)

    def _apply(self, arr: np.ndarray, layer: int, ch: str) -> np.ndarray:
        t_len = arr.shape[1]
        if self.fullwidth:
            mat = self.matrices.get((layer, ch, "full"))
            if mat is None:
                return arr
            t, h, d = arr.shape[1], arr.shape[0], arr.shape[2]
            # arr (H,T,d) -> (T,H,d)
            x = np.transpose(arr, (1, 0, 2))
            flat = fullwidth_design(x, intercept=self.affine)
            y = flat @ mat
            return np.transpose(y.reshape(t, h, d), (1, 0, 2))
        # per-head
        heads = []
        for head in range(arr.shape[0]):
            mat = self.matrices.get((layer, ch, head))
            x = arr[head]
            if mat is None:
                heads.append(x)
                continue
            if self.affine:
                x = affine_design(np.asarray(x, dtype=np.float64))
            heads.append(x @ mat)
        return np.stack(heads).astype(arr.dtype, copy=False)

    def state_dict(self) -> dict[str, np.ndarray]:
        out: dict[str, np.ndarray] = {}
        for (layer, ch, key), mat in self.matrices.items():
            out[f"{layer}_{ch}_{key}"] = np.asarray(mat)
        return out

    @classmethod
    def from_state_dict(cls, name: str, lam: float, state: Mapping[str, np.ndarray],
                        *, affine: bool, fullwidth: bool,
                        n_heads: int = 8, head_dim: int = 128) -> "FittedMapper":
        mats: dict[tuple[int, str, Any], np.ndarray] = {}
        for key, mat in state.items():
            layer_s, ch, k = key.split("_", 2)
            mats[(int(layer_s), ch, k if k == "full" else int(k))] = np.asarray(mat)
        params = int(sum(np.asarray(m).size for m in mats.values()))
        return cls(name=name, lam=lam, matrices=mats, affine=affine,
                   fullwidth=fullwidth, n_heads=n_heads, head_dim=head_dim, params=params)

    def save(self, path) -> None:
        np.savez(path, **self.state_dict())


# ---------------------------------------------------------------------------
# 校准集抽取
# ---------------------------------------------------------------------------

@dataclass
class CalibrationSet:
    teacher: KVCache
    student: KVCache
    doc_pair_ids: list[str]
    doc_families: list[str]
    doc_lengths: list[int]
    doc_sides: list[str]

    @property
    def n_docs(self) -> int:
        return len(self.doc_lengths)

    def doc_slices(self) -> list[tuple[int, int]]:
        out, start = [], 0
        for length in self.doc_lengths:
            out.append((start, start + length))
            start += length
        return out


def per_doc_slices(doc_lengths: Sequence[int]) -> list[tuple[int, int]]:
    out, start = [], 0
    for length in doc_lengths:
        out.append((start, start + int(length)))
        start += int(length)
    return out


# ---------------------------------------------------------------------------
# shuffled_target（M5）
# ---------------------------------------------------------------------------

@dataclass
class ShuffledTarget:
    teacher: KVCache      # 截断对齐后的 X 侧
    student: KVCache      # 重排/截断后的 Y 侧
    mode: str
    doc_lengths_out: list[int] = field(default_factory=list)


def shuffled_target_aligned(
    teacher: KVCache, student: KVCache, doc_lengths: Sequence[int], *, seed: int
) -> ShuffledTarget:
    """M5 完整实现：返回截断对齐后的 X/Y stacked + target_mode。

    - shuffled_doc：固定 derangement；逐文档截断到较短长度。
    - row_shuffle：全局行打乱（逐 layer/K/V 独立 seed）；行数不变。
    """
    n_docs = len(doc_lengths)
    if n_docs < 2:
        raise ValueError("shuffled_target needs >=2 documents in split")
    slices = per_doc_slices(doc_lengths)
    layers = teacher.layers
    counts: dict[int, int] = {}
    for length in doc_lengths:
        counts[int(length)] = counts.get(int(length), 0) + 1
    min_class = min(counts.values()) if counts else 0

    if min_class < SHUFFLED_TARGET_MIN_LENGTH_CLASS:
        return _row_shuffle_aligned(teacher, student, doc_lengths, seed=seed, slices=slices)

    # ---- shuffled_doc：固定 derangement + 逐文档截断 ----
    perm = derangement(n_docs, seed)
    t_slices_x = slices
    y_slices = [slices[perm[i]] for i in range(n_docs)]
    tk = {l: [] for l in layers}
    tv = {l: [] for l in layers}
    sk = {l: [] for l in layers}
    sv = {l: [] for l in layers}
    doc_lengths_out: list[int] = []
    for i, ((tx0, tx1), (ty0, ty1)) in enumerate(zip(t_slices_x, y_slices)):
        lx = min(tx1 - tx0, ty1 - ty0)
        doc_lengths_out.append(int(lx))
        for l in layers:
            tk[l].append(teacher.keys[l][:, tx0:tx0 + lx, :])
            tv[l].append(teacher.values[l][:, tx0:tx0 + lx, :])
            sk[l].append(student.keys[l][:, ty0:ty0 + lx, :])
            sv[l].append(student.values[l][:, ty0:ty0 + lx, :])
    t_out = KVCache({l: np.concatenate(tk[l], axis=1) for l in layers},
                    {l: np.concatenate(tv[l], axis=1) for l in layers}, dict(teacher.metadata))
    s_out = KVCache({l: np.concatenate(sk[l], axis=1) for l in layers},
                    {l: np.concatenate(sv[l], axis=1) for l in layers}, dict(student.metadata))
    return ShuffledTarget(teacher=t_out, student=s_out, mode="shuffled_doc", doc_lengths_out=doc_lengths_out)


def _row_shuffle_aligned(teacher: KVCache, student: KVCache, doc_lengths: Sequence[int],
                         *, seed: int, slices: list[tuple[int, int]]) -> ShuffledTarget:
    rng = np.random.default_rng(seed)
    layers = teacher.layers
    total = sum(int(x) for x in doc_lengths)
    sk: dict[int, np.ndarray] = {}
    sv: dict[int, np.ndarray] = {}
    for l in layers:
        kp = np.concatenate([student.keys[l][:, s:e, :] for s, e in slices], axis=1)
        vp = np.concatenate([student.values[l][:, s:e, :] for s, e in slices], axis=1)
        k_shuf = kp[:, rng.permutation(total), :]
        v_shuf = vp[:, rng.permutation(total), :]
        sk[l], sv[l] = k_shuf, v_shuf
    s_out = KVCache(sk, sv, dict(student.metadata))
    _ = teacher
    return ShuffledTarget(teacher=teacher, student=s_out, mode="row_shuffle",
                          doc_lengths_out=[int(x) for x in doc_lengths])


# ---------------------------------------------------------------------------
# 拟合
# ---------------------------------------------------------------------------

def _rows_for_docs(arr_per_layer: np.ndarray, doc_lengths: Sequence[int], doc_ids: Sequence[int]) -> np.ndarray:
    slices = per_doc_slices(doc_lengths)
    keep = np.concatenate([np.arange(slices[i][0], slices[i][1]) for i in sorted(doc_ids)]) \
        if doc_ids else np.zeros(0, dtype=int)
    return arr_per_layer[keep]


def fit_per_head(
    teacher: KVCache, student: KVCache, *, name: str, lam: float,
    affine: bool, layer_map=None, doc_lengths: Sequence[int] | None = None,
    fold_doc_ids: Sequence[int] | None = None, train_doc_ids: Sequence[int] | None = None,
) -> dict[tuple[int, str, int], np.ndarray]:
    """逐层逐头逐通道闭式岭；返回 (layer, ch, head) -> M。

    fold_doc_ids/train_doc_ids：CV 用——只用 train_doc_ids 的行拟合。
    """
    mats: dict[tuple[int, str, int], np.ndarray] = {}
    layers_s = student.layers
    n_total = teacher.seq_len
    dl = list(doc_lengths) if doc_lengths is not None else [n_total]
    slices = per_doc_slices(dl)
    if train_doc_ids is not None:
        keep = np.concatenate([np.arange(slices[i][0], slices[i][1]) for i in sorted(train_doc_ids)]) \
            if train_doc_ids else np.zeros(0, dtype=int)
    else:
        keep = np.arange(teacher.seq_len)
    _ = fold_doc_ids
    for s_layer in layers_s:
        t_layer = layer_map(s_layer) if layer_map is not None else s_layer
        if t_layer not in teacher.layers:
            continue
        tk, tv = teacher.layer(t_layer)
        sk, sv = student.layer(s_layer)
        n_heads = min(tk.shape[0], sk.shape[0])
        for head in range(n_heads):
            for ch in CHANNELS:
                x = (tk if ch == "K" else tv)[head][keep]
                y = (sk if ch == "K" else sv)[head][keep]
                if x.shape[0] == 0:
                    continue
                xd = affine_design(x) if affine else np.asarray(x, dtype=np.float64)
                mats[(s_layer, ch, head)] = ridge_solve(xd, np.asarray(y, dtype=np.float64), lam)
    return mats


def fit_fullwidth(
    teacher: KVCache, student: KVCache, *, lam: float,
    doc_lengths: Sequence[int] | None = None, train_doc_ids: Sequence[int] | None = None,
    solver: str = "auto", light: bool = False,
) -> tuple[dict[tuple[int, str, str], np.ndarray], list[dict[str, Any]]]:
    """每层每通道全宽 1024→1024 ridge + 截距；返回 mats + per-(layer,channel) 诊断。"""
    n_total = teacher.seq_len
    dl = list(doc_lengths) if doc_lengths is not None else [n_total]
    slices = per_doc_slices(dl)
    if train_doc_ids is not None:
        keep = np.concatenate([np.arange(slices[i][0], slices[i][1]) for i in sorted(train_doc_ids)]) \
            if train_doc_ids else np.zeros(0, dtype=int)
    else:
        keep = np.arange(teacher.seq_len)
    mats: dict[tuple[int, str, str], np.ndarray] = {}
    diags: list[dict[str, Any]] = []
    n_heads = teacher.layer(teacher.layers[0])[0].shape[0]
    head_dim = teacher.layer(teacher.layers[0])[0].shape[2]
    for layer in teacher.layers:
        tk, tv = teacher.layer(layer)
        sk, sv = student.layer(layer)
        for ch in CHANNELS:
            x_heads = (tk if ch == "K" else tv)  # (H,T,d)
            y_heads = (sk if ch == "K" else sv)
            # (T,H,d)
            x_t = np.transpose(x_heads, (1, 0, 2))[keep]
            y_t = np.transpose(y_heads, (1, 0, 2))[keep]
            X = fullwidth_design(x_t, intercept=True)
            Y = np.asarray(y_t, dtype=np.float64).reshape(y_t.shape[0], n_heads * head_dim)
            if light:
                mat = _ridge_fw_solve_light(X, Y, lam); info = {}
            else:
                mat, info = ridge_solve_fullwidth(X, Y, lam, solver=solver)
            mats[(layer, ch, "full")] = mat
            diags.append({"layer": int(layer), "channel": ch, **info})
    return mats, diags


# ---------------------------------------------------------------------------
# λ 选择：template_family 分组 5 折 CV（重构 SSE）
# ---------------------------------------------------------------------------

def assign_family_folds(families: Sequence[str], *, n_folds: int = N_CV_FOLDS, seed: int = 0) -> dict[str, int]:
    """family -> fold（确定性：family 排序后 seeded shuffle，round-robin 平衡）。"""
    uniq = sorted(set(families))
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(uniq))
    folds: dict[str, int] = {}
    for rank, idx in enumerate(order):
        folds[uniq[idx]] = int(rank % n_folds)
    return folds


def _sse_reconstruction(teacher: KVCache, student: KVCache, *, name: str, lam: float,
                        affine: bool, fullwidth: bool, doc_lengths: Sequence[int],
                        doc_families: Sequence[str], folds: Mapping[str, int],
                        fold: int) -> float:
    n_docs = len(doc_lengths)
    train_ids = [i for i in range(n_docs) if folds.get(doc_families[i], 0) != fold]
    eval_ids = [i for i in range(n_docs) if folds.get(doc_families[i], 0) == fold]
    if not eval_ids or not train_ids:
        return 0.0
    slices = per_doc_slices(doc_lengths)
    layers = teacher.layers
    if fullwidth:
        mats, _ = fit_fullwidth(teacher, student, lam=lam, doc_lengths=doc_lengths,
                                train_doc_ids=train_ids, light=True)
        mapper = FittedMapper(name=name, lam=lam, matrices=mats, affine=True, fullwidth=True)
    else:
        mats = fit_per_head(teacher, student, name=name, lam=lam, affine=affine,
                            doc_lengths=doc_lengths, train_doc_ids=train_ids)
        mapper = FittedMapper(name=name, lam=lam, matrices=mats, affine=affine, fullwidth=False)
    eval_keep = np.concatenate([np.arange(slices[i][0], slices[i][1]) for i in eval_ids])
    sse = 0.0
    for l in layers:
        tk, tv = teacher.layer(l)
        sk, sv = student.layer(l)
        t_teacher = KVCache({l: tk[:, eval_keep, :]}, {l: tv[:, eval_keep, :]}, {})
        mapped = mapper.transform(t_teacher).layer(l)
        for j, ch in enumerate(CHANNELS):
            y = (sk if ch == "K" else sv)[ :, eval_keep, :]
            yhat = mapped[j]
            # per-head + fullwidth both output (H,T,d); compare per head
            sse += float(((np.transpose(y, (1, 0, 2)) - np.transpose(yhat, (1, 0, 2))) ** 2).sum())
    return sse


def select_lam_cv(
    teacher: KVCache, student: KVCache, *, name: str, affine: bool, fullwidth: bool,
    doc_lengths: Sequence[int], doc_families: Sequence[str],
    lam_grid: Sequence[float] = LAM_GRID, n_folds: int = N_CV_FOLDS, seed: int = 0,
) -> dict[str, Any]:
    """λ=cv：template_family 分组 5 折，选 held-out 重构 SSE 最小的 λ。"""
    n_docs = len(doc_lengths)
    folds = assign_family_folds(doc_families, n_folds=n_folds, seed=seed)
    n_used_folds = len(set(folds.values()))
    cv_scores: list[dict[str, float]] = []
    for lam in lam_grid:
        total = 0.0
        for fold in range(n_used_folds):
            total += _sse_reconstruction(teacher, student, name=name, lam=float(lam),
                                         affine=affine, fullwidth=fullwidth,
                                         doc_lengths=doc_lengths, doc_families=doc_families,
                                         folds=folds, fold=fold)
        cv_scores.append({"lam": float(lam), "cv_sse": total})
    best = min(cv_scores, key=lambda r: (r["cv_sse"], r["lam"]))
    return {
        "selected_lam": float(best["lam"]),
        "cv_scores": cv_scores,
        "n_folds": int(n_used_folds),
        "n_families": len(set(doc_families)),
        "grouping": "template_family",
        "selection_metric": "heldout_reconstruction_sse",
        "n_docs": n_docs,
    }


# ---------------------------------------------------------------------------
# R² + params
# ---------------------------------------------------------------------------

def _stacked_pairs(teacher: KVCache, student: KVCache, layer_map=None):
    layers = student.layers
    n_heads = teacher.layer(teacher.layers[0])[0].shape[0]
    head_dim = teacher.layer(teacher.layers[0])[0].shape[2]
    for l in layers:
        t_layer = layer_map(l) if layer_map is not None else l
        if t_layer not in teacher.layers:
            continue
        tk, tv = teacher.layer(t_layer)
        sk, sv = student.layer(l)
        yield l, n_heads, head_dim, tk, tv, sk, sv


def reconstruction_r2(mapper: FittedMapper, teacher: KVCache, student: KVCache,
                      *, layer_map=None) -> dict[str, Any]:
    """逐层逐通道 R²（K 与 V 分别；教师 head 数 = 学生 head 数）。"""
    per_layer: dict[int, dict[str, float]] = {}
    all_r2: list[float] = []          # per-layer per-channel scalars
    all_dims: list[float] = []        # per-output-dim
    for l, n_heads, head_dim, tk, tv, sk, sv in _stacked_pairs(teacher, student, layer_map):
        t_teacher = KVCache({l: tk}, {l: tv}, {})
        mapped = mapper.transform(t_teacher).layer(l)
        entry: dict[str, float] = {}
        for j, ch in enumerate(CHANNELS):
            y = np.transpose((sk if ch == "K" else sv), (1, 0, 2)).reshape(-1, n_heads * head_dim)
            yhat = np.transpose(mapped[j], (1, 0, 2)).reshape(-1, n_heads * head_dim)
            r2 = reconstruction_r2_per_channel(y, y, yhat)  # per output dim
            entry[ch] = float(np.median(r2))
            entry[f"{ch}_min"] = float(r2.min())
            all_r2.append(float(np.median(r2)))
            all_dims.extend(r2.tolist())
        per_layer[int(l)] = entry
    scalars = np.asarray(all_r2, dtype=np.float64)
    dims = np.asarray(all_dims, dtype=np.float64)
    return {
        "per_layer": per_layer,
        # 方案口径：逐层逐通道 R²，报中位数与最小值（scalar per layer×channel）
        "median_r2": float(np.median(scalars)) if scalars.size else None,
        "min_r2": float(scalars.min()) if scalars.size else None,
        "n_channels_counted": int(scalars.size),
        "median_r2_per_output_dim": float(np.median(dims)) if dims.size else None,
        "min_r2_per_output_dim": float(dims.min()) if dims.size else None,
    }


def build_mapper(
    name: str, teacher: KVCache, student: KVCache, *, lam: float,
    doc_lengths: Sequence[int], doc_families: Sequence[str],
    layer_map=None, seed: int = 0, solver: str = "auto",
) -> tuple[FittedMapper, dict[str, Any]]:
    """统一拟合入口；返回 (mapper, fit_info)。lam 已由调用方解析（不含 'cv'）。"""
    import time as _time

    t0 = _time.time()
    n_heads = teacher.layer(teacher.layers[0])[0].shape[0]
    head_dim = teacher.layer(teacher.layers[0])[0].shape[2]
    info: dict[str, Any] = {"lam": float(lam)}
    if name == "affine_per_head":
        mats = fit_per_head(teacher, student, name=name, lam=lam, affine=True, layer_map=layer_map,
                            doc_lengths=doc_lengths)
        full = FittedMapper(name=name, lam=lam, matrices=mats, affine=True, fullwidth=False,
                            n_heads=n_heads, head_dim=head_dim)
    elif name == "ridge_per_head":
        mats = fit_per_head(teacher, student, name=name, lam=lam, affine=False, layer_map=layer_map,
                            doc_lengths=doc_lengths)
        full = FittedMapper(name=name, lam=lam, matrices=mats, affine=False, fullwidth=False,
                            n_heads=n_heads, head_dim=head_dim)
    elif name == "linear_fw":
        mats, diags = fit_fullwidth(teacher, student, lam=lam, doc_lengths=doc_lengths, solver=solver)
        full = FittedMapper(name=name, lam=lam, matrices=mats, affine=True, fullwidth=True,
                            n_heads=n_heads, head_dim=head_dim)
        info["fullwidth_diagnostics"] = diags
        info["cond_over_1e8"] = [d for d in diags if not np.isfinite(d["cond"]) or d["cond"] > 1e8]
    else:
        raise ValueError(f"unknown mapper {name!r}")
    full.params = int(sum(m.size for m in full.matrices.values()))
    full.fit_seconds = _time.time() - t0
    full.diagnostics = info
    info["params"] = full.params
    info["fit_seconds"] = full.fit_seconds
    return full, info


def identity_deviation(mapper: FittedMapper) -> dict[str, Any]:
    """§6 E2 诊断：per-head 映射矩阵与恒等的偏离（||M−I||_F；仿射含截距单独报）。"""
    out: list[dict[str, Any]] = []
    for (layer, ch, key), mat in sorted(mapper.matrices.items(), key=lambda kv: (kv[0][0], kv[0][1], str(kv[0][2]))):
        m = np.asarray(mat, dtype=np.float64)
        if mapper.fullwidth or key == "full":
            continue  # 全宽不在 per-head 恒等偏离口径内
        n_in = m.shape[0] - (1 if mapper.affine else 0)
        n_out = m.shape[1]
        core = m[:n_in]
        k = min(n_in, n_out)
        ident = np.eye(k)
        dev = float(np.linalg.norm(core[:k, :k] - ident, ord="fro")) if k else 0.0
        off = core.copy()
        if k:
            off[:k, :k] = off[:k, :k] - ident
        off_diag = float(np.linalg.norm(off, ord="fro"))
        intercept_norm = float(np.linalg.norm(m[n_in], ord=2)) if mapper.affine else 0.0
        zero_norm = float(np.linalg.norm(m, ord="fro"))
        out.append({"layer": int(layer), "channel": ch, "head": int(key),
                    "identity_deviation_fro": dev, "off_identity_block_fro": off_diag,
                    "intercept_l2": intercept_norm, "matrix_fro": zero_norm,
                    "near_identity": dev < 1e-2, "near_zero": zero_norm < 1e-3})
    return {"per_head": out,
            "median_identity_deviation": float(np.median([e["identity_deviation_fro"] for e in out])) if out else None,
            "n_near_identity": sum(e["near_identity"] for e in out),
            "n_near_zero": sum(e["near_zero"] for e in out)}


def cross_head_r2_matrix(mapper: FittedMapper, teacher: KVCache, student: KVCache,
                         *, channel: str = "V") -> dict[str, Any]:
    """§6 E2 诊断：跨头预测 R² 矩阵（教师头 i -> 学生头 j）。

    逐层：把 teacher head i 经其 per-head 映射，与 student head j 比；返回每层 (H,H)。
    fullwidth 映射不适用（返回空）。"""
    if mapper.fullwidth:
        return {"applicable": False, "note": "linear_fw 全宽映射无 per-head 恒等/跨头口径"}
    per_layer: dict[int, list[list[float]]] = {}
    n_heads = teacher.layer(teacher.layers[0])[0].shape[0]
    for l in teacher.layers:
        tk, tv = teacher.layer(l)
        sk, sv = student.layer(l)
        x = (tk if channel == "K" else tv)      # (H,T,d)
        y = (sk if channel == "K" else sv)
        mat = np.zeros((n_heads, n_heads))
        for i in range(n_heads):
            m = mapper.matrices.get((l, channel, i))
            xi = x[i]
            if m is not None:
                xd = affine_design(xi) if mapper.affine else xi
                mapped_i = np.asarray(xd @ m, dtype=np.float64)   # (T,d) student-head-i output
            else:
                mapped_i = np.asarray(xi, dtype=np.float64)
            for j in range(n_heads):
                yj = np.asarray(y[j], dtype=np.float64)
                ss_res = float(((yj - mapped_i) ** 2).sum())
                ss_tot = float(((yj - yj.mean(0)) ** 2).sum())
                mat[i, j] = 1.0 - ss_res / ss_tot if ss_tot > 0 else (1.0 if ss_res == 0 else 0.0)
        per_layer[int(l)] = mat.tolist()
    return {"applicable": True, "channel": channel, "n_heads": n_heads, "per_layer": per_layer,
            "note": "R2 reconstructing student head j from teacher head i under fitted per-head map; "
                    "diagonal=i->i; off-diagonal tests cross-head leakage."}
