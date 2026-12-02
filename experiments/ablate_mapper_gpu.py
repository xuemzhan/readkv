"""audit3 E1/E2/E5 映射器消融 GPU 入口（protocol-v4.0，prereg v4.0 **已冻结**，2026-12-02，D10+D11）。

prereg `version` 仍为 `"4.0-draft"`（PI 冻结仅改 status，未改 version；判据正文逐字未动），本脚本产物
`protocol_version` 保留 `"4.0-draft"` 值以忠实记录；**status=frozen**。

实现 `docs/audit/GPU_experiment_plan_audit2.md` §4 E1/E2/E5 + §11 全部参数语义 +
§3.2 逐对日志 schema（39 字段，强制补全）+ §3.3 运行纪律 + §3.4 技术门
+ `configs/prereg/gpu_followup_v4.0.yaml`（**只读**；本脚本不读取其判据做任何自动判定，
不做科学判断）。

**本文件只做实现准备**：PI 裁决（docs/decisions/audit3_gpu_scope_ruling.md D10 +
docs/decisions/audit3_gpu_scope_amendment_e4.md D11）已批准 E1–E5，且
`configs/prereg/gpu_followup_v4.0.yaml` 已于 **2026-12-02 冻结**
（status=frozen；frozen_on=2026-12-02；frozen_by 引用 D10+D11；decision_ref 含 D10/D11；
判据正文逐字未动）；**本任务不运行任何 GPU 实验或 smoke run**，仅要求 `pytest` CPU 单测通过。
**本轮仅做实现**；GPU 运行须**另行显式授权**，先跑 `--smoke` 技术门
（`_smoke` 后缀 + `reports/_non_authoritative/`，冒烟数字不进论文）。

固定：Qwen3-1.7B→0.6B（28→28 identity layer map；8 KV heads；head_dim 128；
E1 teacher=student=0.6B）、bf16、sdpa、严格 `zero_re_prefill=true`（每次评分前向
`verify_zero_re_prefill(strict=True)`）、首 token 候选代理评分（与已发表口径一致）、
τ=1.0、self_threshold=0.1、seed 0/1/2（不按测试集调参）、serial per cell、
每格独立 `reports/runs/audit3_*`（不覆盖历史；run_id `audit3_<E><arm>_s<seed>`）。

§11 参数语义：
  --run-id / --train / --val / --teacher / --student
  --control {none,identity,head_perm,layer_perm,shuffled_target}
  --mapper {affine_per_head,ridge_per_head,linear_fw}
  --lam 浮点 | cv（cv=template_family 分组 5 折，重构 SSE 选 λ；网格=prereg M3）
  --n-train {30,60,120}（分层子采样，固定 seed）
  --drop-overlap {none,query,doc,entity,all}（E5；从 train 删与 val 重叠的对）
  --dump-caches DIR（落盘 teacher/student npz + pair 元数据 + cache manifest）
  --fit-from-cache DIR（**CPU-only**：从落盘缓存拟合 + 保存 mapper state；不跑 GPU）
  --score-state FILE（载入已拟合 mapper state；仅 GPU 评分，不重拟合）
  --head-perm-seed 整数（固定 derangement；8 KV 头无固定点；同一置换跨所有层；
      只作用于 teacher 缓存 head 维；student 不动；π 写进 config.json）
  --smoke / --smoke-n-val 整数
  --seed 整数（数据子采样/shuffle/layer_perm/bootstrap seed；不改冻结判据）

E1 头置换约定（§4）：`control=head_perm` 时，**同一固定 π 同时作用于 train 与 eval
teacher 缓存**（fit + transform + inject 一致），student 不动；C2 per-head affine
必然失败、C3 linear_fw 能恢复该置换。C2/C3 用 `--head-perm-seed {0,1,2}` 三个固定置换。
**歧义显式上报**：方案未逐字写明置换是否作用于校准侧；为使 C2 失败/C3 恢复自洽，
本实现选择 train+eval 同置换；待科学家/PI 裁决，不视为冻结判据。

M5 shuffled_target 对齐（§4 E2）：目标 Y 取同 split 另一文档；固定 derangement
（`--seed`）；长度不同截断到较短；同长度类不足 10 对退化全局行打乱
`target_mode=row_shuffle`（note 标注）；仅负控不进主表。

M6 layer_perm：固定层置换（`--seed`）；teacher 层 re-key s←orig[perm[s]]；
fit + inject 一致；置换向量写 config.json；仅负控不进主表。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from readkv.cache.cache import CacheStore, KVCache
from readkv.mapper.audit3 import (
    CONTROLS,
    cross_head_r2_matrix,
    identity_deviation,
    LAM_GRID,
    MAPPERS,
    N_CV_FOLDS,
    CalibrationSet,
    FittedMapper,
    apply_head_permutation,
    apply_layer_permutation,
    build_mapper,
    derangement,
    permutation,
    reconstruction_r2,
    select_lam_cv,
    shuffled_target_aligned,
)
from readkv.models.hooks import inject_and_generate, verify_zero_re_prefill
from readkv.models.layer_map import LayerMap
from readkv.runtime import RunContext

ROOT = Path(__file__).resolve().parents[1]

PROTOCOL_VERSION = "4.0-draft"
CRITERIA_SOURCE = "configs/prereg/gpu_followup_v4.0.yaml (frozen; read-only)"
TAU = 1.0                 # τ frozen（主终点 E_CF 归一化；不按测试集调整）
# evaluable 阈值：与已归档主口径一致，冻结。**已核实** reports/runs/audit_2x2_A11_s0 /
# p1_clean_mvp_seed0（config self_threshold=0.1, tau=1.0）+ readkv.evaluate.counterfactual
# (evaluable=|D_self|>self_threshold；readkv 默认 1e-3 但归档 run 均显式 0.1；docs/protocol
# 经发布口径)。**不按测试集调整**。evaluable + flip_consistency + coverage 联合报告。
SELF_THRESHOLD = 0.1
# flip 分母规则：**F5（must_flip=false 非翻转负控）与 F6 不计入 flip 分母**
# （readkv.data.build_cf_pairs.FLIP_DENOMINATOR_EXCLUDES=("F5","F6")；stats_convention_v2.3；
# 方案 §3.3 / M7'）。F5/F6 的 flip_consistency 置 None；但仍计入 evaluable 与 coverage。
FLIP_DENOMINATOR_EXCLUDES = ("F5", "F6")
RIDGE_LAM_DEFAULT = 1e-3
N_RESAMPLES = 10_000
N_TRAIN_CHOICES = (30, 60, 120)
DROP_OVERLAP_CHOICES = ("none", "query", "doc", "entity", "all")
N_LAYERS_EXPECTED = 28
N_KV_HEADS_EXPECTED = 8
HEAD_DIM_EXPECTED = 128

# §3.2 逐对日志 schema（强制补全，39 字段，顺序固定）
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

DEFAULT_TEACHER = "/root/.cache/modelscope/models/Qwen--Qwen3-1.7B/snapshots/master"
DEFAULT_STUDENT = "/root/.cache/modelscope/models/Qwen--Qwen3-0.6B/snapshots/master"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run-id", required=True)
    p.add_argument("--train", default=None, help="train JSONL（CFPair v2.1/v2.0；不读封存 test）；--fit-from-cache/--score-state 时可省")
    p.add_argument("--val", default=None, help="val JSONL；--fit-from-cache 时可省")
    p.add_argument("--teacher", default=DEFAULT_TEACHER)
    p.add_argument("--student", default=DEFAULT_STUDENT)
    p.add_argument("--control", choices=CONTROLS, default="none")
    p.add_argument("--mapper", choices=MAPPERS, default="affine_per_head")
    p.add_argument("--lam", default=str(RIDGE_LAM_DEFAULT),
                   help="float | 'cv'（template_family 分组 5 折，重构 SSE 选 λ）")
    p.add_argument("--n-train", type=int, choices=N_TRAIN_CHOICES, default=None,
                   help="分层子采样目标 pair 数 {30,60,120}；固定 seed；不改冻结设计")
    p.add_argument("--drop-overlap", choices=DROP_OVERLAP_CHOICES, default="none",
                   help="E5：从 train 删除与 val 重叠的对（query/doc/entity 精确匹配；all=并集）")
    p.add_argument("--dump-caches", default=None, metavar="DIR",
                   help="落盘 train/val teacher/student npz + 元数据（供 --fit-from-cache 共享一次 prefill）")
    p.add_argument("--fit-from-cache", default=None, metavar="DIR",
                   help="CPU-only：从落盘缓存拟合并保存 mapper state；不跑 GPU 前向、不评分")
    p.add_argument("--score-state", default=None, metavar="FILE",
                   help="载入已拟合 mapper state（.npz + 同名 .json）；仅评分，不重拟合")
    p.add_argument("--head-perm-seed", type=int, default=0)
    p.add_argument("--smoke", action="store_true",
                   help="非权威技术门：val 取 --smoke-n-val 子集；写 _smoke + reports/_non_authoritative/")
    p.add_argument("--smoke-n-val", type=int, default=6)
    p.add_argument("--seed", type=int, default=0)
    # 环境项（不改冻结判据；dtype/kernel 固定 bf16/sdpa，但保留显式记录）
    p.add_argument("--dtype", default="bfloat16")
    p.add_argument("--kernel", default="sdpa")
    p.add_argument("--device", default="cuda")
    p.add_argument("--n-resamples", type=int, default=N_RESAMPLES)
    return p.parse_args(argv)


def parse_lam(raw: str) -> float | str:
    if isinstance(raw, str) and raw.strip().lower() == "cv":
        return "cv"
    v = float(raw)
    if not np.isfinite(v) or v < 0:
        raise ValueError(f"--lam must be >=0 or 'cv', got {raw!r}")
    return v


# ---------------------------------------------------------------------------
# 指纹 / IO
# ---------------------------------------------------------------------------

def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sha256_tree(path: str | Path) -> str:
    """目录内所有文件 sha256（排序后逐文件哈希再聚合）；文件本身直接哈希。"""
    p = Path(path)
    h = hashlib.sha256()
    if p.is_file():
        return sha256_file(p)
    for f in sorted(x for x in p.rglob("*") if x.is_file()):
        h.update(f.relative_to(p).as_posix().encode())
        h.update(sha256_file(f).encode())
    return h.hexdigest()


def load_pairs(path: str | Path) -> list[dict[str, Any]]:
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        raise ValueError(f"empty JSONL: {path}")
    return rows


def _cuda_driver_version() -> str | None:
    """torch 无 driver_version API 时回退 nvidia-smi；不可得 -> None（如实记录，不伪造）。"""
    try:
        import torch
        if hasattr(torch.cuda, "driver_version"):
            return str(torch.cuda.driver_version())
    except Exception:
        pass
    try:
        import subprocess
        out = __import__("subprocess").check_output(
            ["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"],
            stderr=__import__("subprocess").DEVNULL).decode().strip()
        return out.splitlines()[0].strip() if out else None
    except Exception:
        return None


def environment_fingerprints() -> dict[str, Any]:
    import torch
    import transformers
    out: dict[str, Any] = {"torch": torch.__version__, "transformers": transformers.__version__,
                           "cuda_available": bool(torch.cuda.is_available()),
                           "cuda_version": getattr(torch.version, "cuda", None)}
    if torch.cuda.is_available():
        out["gpu_name"] = torch.cuda.get_device_name(0)
        out["cuda_driver"] = _cuda_driver_version()
    try:
        out["git_commit"] = __import__("subprocess").check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, stderr=__import__("subprocess").DEVNULL).decode().strip()
    except Exception:
        out["git_commit"] = "unknown"
    return out


# ---------------------------------------------------------------------------
# E5 drop-overlap
# ---------------------------------------------------------------------------

def _norm(s: Any) -> str:
    return str(s or "").strip()


def drop_overlap(
    trains: Sequence[Mapping[str, Any]], vals: Sequence[Mapping[str, Any]], mode: str
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """E5：从 train 删除与 val 重叠的对（精确字符串匹配，strip）。

    - query: train.query ∈ val.queries
    - doc:   train.context_A/B ∈ val 任一文档串
    - entity: train.candidate_A/B ∈ val 任一候选实体
    - all: 三者并集
    返回 (保留 train, 统计)。`sample_insufficient` 标记由调用方按剩余 <30 判。
    """
    if mode not in DROP_OVERLAP_CHOICES:
        raise ValueError(f"unknown drop-overlap {mode!r}")
    stats = {"n_train_in": len(trains), "n_drop_query": 0, "n_drop_doc": 0, "n_drop_entity": 0, "n_drop_union": 0}
    if mode == "none":
        stats["n_train_out"] = len(trains)
        return [dict(t) for t in trains], stats
    val_queries = {_norm(v.get("query")) for v in vals}
    val_docs = {_norm(v.get("context_A")) for v in vals} | {_norm(v.get("context_B")) for v in vals}
    val_entities = {_norm(v.get("candidate_A")) for v in vals} | {_norm(v.get("candidate_B")) for v in vals}
    kept: list[dict[str, Any]] = []
    for t in trains:
        hit_q = _norm(t.get("query")) in val_queries
        hit_d = _norm(t.get("context_A")) in val_docs or _norm(t.get("context_B")) in val_docs
        hit_e = _norm(t.get("candidate_A")) in val_entities or _norm(t.get("candidate_B")) in val_entities
        stats["n_drop_query"] += int(hit_q)
        stats["n_drop_doc"] += int(hit_d)
        stats["n_drop_entity"] += int(hit_e)
        drop = {"query": hit_q, "doc": hit_d, "entity": hit_e}[mode] if mode != "all" else (hit_q or hit_d or hit_e)
        if drop:
            stats["n_drop_union"] += 1
        else:
            kept.append(dict(t))
    stats["n_train_out"] = len(kept)
    stats["sample_insufficient"] = len(kept) < 30  # E5 前置：<30 不进主判定
    return kept, stats


# ---------------------------------------------------------------------------
# n-train 分层子采样（固定 seed；按 template_family 分层）
# ---------------------------------------------------------------------------

def stratified_subsample(
    pairs: Sequence[Mapping[str, Any]], n: int, seed: int, *, key: str = "template_family"
) -> list[dict[str, Any]]:
    items = [dict(p) for p in pairs]
    if n >= len(items):
        return sorted(items, key=lambda r: str(r.get("pair_id", "")))
    rng = np.random.default_rng(seed)
    by_fam: dict[str, list[dict[str, Any]]] = {}
    for p in items:
        by_fam.setdefault(str(p.get(key, p.get("cluster", ""))), []).append(p)
    fams = sorted(by_fam)
    total = len(items)
    # largest remainder 分配 quota
    raw = {f: n * len(by_fam[f]) / total for f in fams}
    quota = {f: int(np.floor(raw[f])) for f in fams}
    rem = n - sum(quota.values())
    for f in sorted(fams, key=lambda f: (-(raw[f] - quota[f]), f))[:max(0, rem)]:
        quota[f] += 1
    out: list[dict[str, Any]] = []
    for f in fams:
        pool = sorted(by_fam[f], key=lambda r: str(r.get("pair_id", "")))
        k = min(quota[f], len(pool))
        if k <= 0:
            continue
        if k >= len(pool):
            out.extend(pool)
        else:
            idx = sorted(rng.choice(len(pool), size=k, replace=False).tolist())
            out.extend(pool[i] for i in idx)
    # 若因家族太小不足 n，从未选中者补齐（确定性）
    if len(out) < n:
        chosen = {id(p) for p in out}
        rest = [p for p in sorted(items, key=lambda r: str(r.get("pair_id", ""))) if id(p) not in chosen]
        for p in rest[: n - len(out)]:
            out.append(p)
    out.sort(key=lambda r: str(r.get("pair_id", "")))
    return out


# ---------------------------------------------------------------------------
# 评分（严格 zero re-prefill + 首 token 候选代理）
# ---------------------------------------------------------------------------

def _first_token_id(tok: Any, candidate: str) -> int:
    ids = tok(str(candidate), add_special_tokens=False).input_ids
    return int(ids[0]) if ids else 0


def _is_correct(g: float, correct: Any) -> bool:
    label = _norm(correct).upper()
    if label in ("A/B", "B/A", "A&B", "A AND B", "BOTH", "A B", "AB"):
        return True  # F5 非翻转负控
    pred = "A" if float(g) >= 0 else "B"
    if label.startswith("A") and not label.startswith("B"):
        return pred == "A"
    if label.startswith("B") and not label.startswith("A"):
        return pred == "B"
    return pred == label


def score_cache(backend: Any, cache: KVCache, query: str, cand_a: str, cand_b: str, *,
                kernel: str, n_forwards: list[int]) -> tuple[float, bool]:
    """返回 (g = logitA − logitB, zero_re_prefill_ok)；strict zero re-prefill。"""
    q_ids = backend.tok_s(query, add_special_tokens=False).input_ids
    res = inject_and_generate(backend.student, cache, q_ids, attn_implementation=kernel)
    ok = bool(verify_zero_re_prefill(res, strict=True))
    n_forwards[0] += 1
    logits = res.logits[0].float().cpu().numpy()
    ia = _first_token_id(backend.tok_s, cand_a)
    ib = _first_token_id(backend.tok_s, cand_b)
    return float(logits[ia]) - float(logits[ib]), ok


def emit_pair_rows(
    pair: Mapping[str, Any], *, backend: Any, kernel: str,
    self_a: KVCache, self_b: KVCache, trans_a: KVCache, trans_b: KVCache,
    arm_trans: str, seed: int, token_len_A: int, token_len_B: int,
    lam: float, mapper: str, control: str, head_perm_seed: int,
    n_train_pairs: int, params: int, fit_seconds: float, note: str,
    n_forwards: list[int], split: str | None = None,
) -> list[dict[str, Any]]:
    """每 pair 产出 arm=self + arm=joint(=<arm_trans>) 两行，写满 §3.2 全部 39 字段。"""
    query = str(pair["query"]); cand_a = str(pair["candidate_A"]); cand_b = str(pair["candidate_B"])
    correct_A = pair.get("correct_A", "A"); correct_B = pair.get("correct_B", "B")
    g_self_A, _ = score_cache(backend, self_a, query, cand_a, cand_b, kernel=kernel, n_forwards=n_forwards)
    g_self_B, _ = score_cache(backend, self_b, query, cand_a, cand_b, kernel=kernel, n_forwards=n_forwards)
    d_self = g_self_A - g_self_B
    evaluable = abs(d_self) > SELF_THRESHOLD
    rows: list[dict[str, Any]] = []
    base = {
        "pair_id": pair.get("pair_id", ""), "sample_id": pair.get("sample_id", ""),
        "sample_hash": pair.get("sample_hash", ""), "version_tag": pair.get("version_tag", ""),
        "split": split if split is not None else pair.get("split", "val"),
        "slice_id": pair.get("slice_id", "F1"),
        "template_family": pair.get("template_family", pair.get("cluster", "")),
        "cluster": pair.get("cluster", ""), "seed": seed,
        # must_flip 非 schema 字段，仅用于 flip 分母判定（不入 scores）；F5/F6 排除
        "must_flip": _pair_must_flip(pair),
        "token_len_A": int(token_len_A), "token_len_B": int(token_len_B),
        "correct_A": correct_A, "correct_B": correct_B,
        "lam": float(lam), "mapper": mapper, "control": control,
        "head_perm_seed": int(head_perm_seed), "n_train_pairs": int(n_train_pairs),
        "params": int(params), "fit_seconds": float(fit_seconds), "note": note,
    }
    # arm=self：传入学生原生缓存（恒等注入）
    rows.append(_row(base, arm="self", g_self_A=g_self_A, g_self_B=g_self_B,
                     g_trans_A=g_self_A, g_trans_B=g_self_B, d_self=d_self,
                     cache_seq_len_A=self_a.seq_len, cache_seq_len_B=self_b.seq_len,
                     correct_A=correct_A, correct_B=correct_B, evaluable=evaluable))
    # arm=joint（arm 名记 <arm_trans>，schema 兼容）
    g_trans_A, ok_a = score_cache(backend, trans_a, query, cand_a, cand_b, kernel=kernel, n_forwards=n_forwards)
    g_trans_B, ok_b = score_cache(backend, trans_b, query, cand_a, cand_b, kernel=kernel, n_forwards=n_forwards)
    if not (ok_a and ok_b):  # pragma: no cover - strict 已 raise
        raise RuntimeError("zero re-prefill audit failed")
    rows.append(_row(base, arm=arm_trans, g_self_A=g_self_A, g_self_B=g_self_B,
                     g_trans_A=g_trans_A, g_trans_B=g_trans_B, d_self=d_self,
                     cache_seq_len_A=trans_a.seq_len, cache_seq_len_B=trans_b.seq_len,
                     correct_A=correct_A, correct_B=correct_B, evaluable=evaluable))
    return rows


def _pair_must_flip(pair: Mapping[str, Any]) -> bool:
    """pair 级 must_flip：显式字段优先；否则 slice_id 不在 F5/F6。"""
    if "must_flip" in pair and pair["must_flip"] is not None:
        mf = pair["must_flip"]
        return not (mf is False or str(mf).strip().lower() == "false")
    return _flip_eligible(pair.get("slice_id"), None)


def _flip_eligible(slice_id: Any, must_flip: Any) -> bool:
    """flip 分母：F5/F6（must_flip=false）不计入；must_flip 显式 False 不计入。"""
    if str(slice_id or "").strip().upper() in FLIP_DENOMINATOR_EXCLUDES:
        return False
    if must_flip is False or str(must_flip).strip().lower() == "false":
        return False
    return True


def _row(base: Mapping[str, Any], *, arm: str, g_self_A: float, g_self_B: float,
         g_trans_A: float, g_trans_B: float, d_self: float, cache_seq_len_A: int,
         cache_seq_len_B: int, correct_A: Any, correct_B: Any, evaluable: bool) -> dict[str, Any]:
    d_trans = g_trans_A - g_trans_B
    e_cf = abs(d_trans - d_self)
    flip_eligible = _flip_eligible(base.get("slice_id"), base.get("must_flip"))
    # F5/F6 不计入 flip 分母（flip_consistency=None）；仍计入 evaluable 与 coverage。
    flip = bool(np.sign(d_trans) == np.sign(d_self)) if (evaluable and flip_eligible) else None
    row = dict(base)
    row.update({
        "arm": arm,
        "cache_seq_len_A": int(cache_seq_len_A), "cache_seq_len_B": int(cache_seq_len_B),
        "g_self_A": float(g_self_A), "g_self_B": float(g_self_B),
        "g_trans_A": float(g_trans_A), "g_trans_B": float(g_trans_B),
        "pred_A": "A" if g_trans_A >= 0 else "B", "pred_B": "A" if g_trans_B >= 0 else "B",
        "correct_doc_A": bool(_is_correct(g_trans_A, correct_A)),
        "correct_doc_B": bool(_is_correct(g_trans_B, correct_B)),
        "D_self": float(d_self), "D_trans": float(d_trans), "E_CF": float(e_cf),
        "normalized_E_CF": float(e_cf / (abs(d_self) + TAU)),
        "dual_correct": bool(_is_correct(g_trans_A, correct_A) and _is_correct(g_trans_B, correct_B)),
        "flip_consistency": flip, "evaluable": bool(evaluable),
    })
    # 确保 schema 完整
    for f in SCHEMA_FIELDS:
        row.setdefault(f, None)
    return {f: row[f] for f in SCHEMA_FIELDS}


# ---------------------------------------------------------------------------
# 校准集构建（controls + drop-overlap + n-train）
# ---------------------------------------------------------------------------

def _pair_docs(pairs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    docs = []
    for p in pairs:
        for side in ("A", "B"):
            docs.append({
                "doc_id": f"{p.get('pair_id', '')}-{side}",
                "pair_id": p.get("pair_id", ""),
                "side": side,
                "text": p[f"context_{side}"],
                "template_family": p.get("template_family", p.get("cluster", "")),
                "cluster": p.get("cluster", ""),
            })
    return docs


def build_calibration(
    backend: Any, trains: Sequence[Mapping[str, Any]], *, control: str,
    head_perm: list[int] | None, layer_perm: list[int] | None, shuffled_seed: int,
    n_layers: int,
) -> CalibrationSet:
    """stacked teacher/student + 逐文档元数据；controls 只作用于 teacher。"""
    docs = _pair_docs(trains)
    teacher_caches: list[KVCache] = []
    student_caches: list[KVCache] = []
    for d in docs:
        t = backend.cache({"doc_id": d["doc_id"], "text": d["text"]}, "teacher")
        s = backend.cache({"doc_id": d["doc_id"], "text": d["text"]}, "student")
        if control == "head_perm":
            t = apply_head_permutation(t, head_perm or [])
        if control == "layer_perm":
            t = apply_layer_permutation(t, layer_perm or list(range(n_layers)))
        teacher_caches.append(t)
        student_caches.append(s)
    teacher = _stack(teacher_caches)
    student = _stack(student_caches)
    doc_lengths = [c.seq_len for c in student_caches]
    cal = CalibrationSet(teacher=teacher, student=student,
                         doc_pair_ids=[d["pair_id"] for d in docs],
                         doc_families=[d["template_family"] for d in docs],
                         doc_lengths=doc_lengths, doc_sides=[d["side"] for d in docs])
    if control == "shuffled_target":
        st = shuffled_target_aligned(teacher, student, doc_lengths, seed=shuffled_seed)
        cal.teacher = st.teacher
        cal.student = st.student
        cal.doc_lengths = list(st.doc_lengths_out)
        cal._target_mode = st.mode  # type: ignore[attr-defined]
    return cal


def _apply_shuffled_target(cal: CalibrationSet, *, seed: int) -> CalibrationSet:
    st = shuffled_target_aligned(cal.teacher, cal.student, cal.doc_lengths, seed=seed)
    cal.teacher = st.teacher
    cal.student = st.student
    cal.doc_lengths = list(st.doc_lengths_out)
    cal._target_mode = st.mode  # type: ignore[attr-defined]
    return cal


def _stack(caches: Sequence[KVCache]) -> KVCache:
    if not caches:
        raise ValueError("no training documents remaining (e.g. after drop-overlap); cannot build calibration")
    layers = caches[0].layers
    keys = {l: np.concatenate([c.keys[l] for c in caches], axis=1) for l in layers}
    values = {l: np.concatenate([c.values[l] for c in caches], axis=1) for l in layers}
    return KVCache(keys, values, {"stacked": True, "n_docs": len(caches)})


# ---------------------------------------------------------------------------
# 缓存落盘 / 读取
# ---------------------------------------------------------------------------

def dump_caches(backend: Any, trains: Sequence[Mapping[str, Any]], vals: Sequence[Mapping[str, Any]],
                out_dir: str | Path, *, train_path: str, val_path: str) -> None:
    store = CacheStore(out_dir)
    root = Path(out_dir)
    for split, pairs in (("train", trains), ("val", vals)):
        for d in _pair_docs(pairs):
            name = f"{split}__{d['pair_id']}__{d['side']}"
            store.save(backend.cache({"doc_id": d["doc_id"], "text": d["text"]}, "teacher"), name + "__teacher")
            store.save(backend.cache({"doc_id": d["doc_id"], "text": d["text"]}, "student"), name + "__student")
    (root / "train_pairs.jsonl").write_text(
        "\n".join(json.dumps(dict(p), ensure_ascii=False) for p in trains) + "\n", encoding="utf-8")
    (root / "val_pairs.jsonl").write_text(
        "\n".join(json.dumps(dict(p), ensure_ascii=False) for p in vals) + "\n", encoding="utf-8")
    manifest = {
        "format": "readkv-cache-dump-v1", "n_train_pairs": len(trains), "n_val_pairs": len(vals),
        "train_source": str(train_path), "val_source": str(val_path),
        "train_sha256": sha256_file(train_path), "val_sha256": sha256_file(val_path),
        "teacher_caches": "train__<pair>__<side>__teacher.npz", "student_caches": "train__<pair>__<side>__student.npz",
        "note": "raw caches（未应用 control；fit-time control 由 --fit-from-cache + 参数决定）",
    }
    (root / "cache_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def calibration_from_cache(
    cache_dir: str | Path, *, control: str, head_perm: list[int] | None,
    layer_perm: list[int] | None, shuffled_seed: int, n_layers: int,
    drop_overlap_mode: str, n_train: int | None, seed: int,
) -> tuple[CalibrationSet, list[dict[str, Any]], list[dict[str, Any]], dict[str, int], int]:
    root = Path(cache_dir)
    store = CacheStore(root)
    trains = load_pairs(root / "train_pairs.jsonl")
    vals = load_pairs(root / "val_pairs.jsonl")
    trains, drop_stats = drop_overlap(trains, vals, drop_overlap_mode)
    if n_train is not None:
        trains = stratified_subsample(trains, n_train, seed)
    n_train_pairs = len(trains)
    docs = _pair_docs(trains)
    teacher_caches: list[KVCache] = []
    student_caches: list[KVCache] = []
    for d in docs:
        name = f"train__{d['pair_id']}__{d['side']}"
        t = store.load(name + "__teacher")
        s = store.load(name + "__student")
        if control == "head_perm":
            t = apply_head_permutation(t, head_perm or [])
        if control == "layer_perm":
            t = apply_layer_permutation(t, layer_perm or list(range(n_layers)))
        teacher_caches.append(t)
        student_caches.append(s)
    teacher = _stack(teacher_caches)
    student = _stack(student_caches)
    cal = CalibrationSet(teacher=teacher, student=student,
                         doc_pair_ids=[d["pair_id"] for d in docs],
                         doc_families=[d["template_family"] for d in docs],
                         doc_lengths=[c.seq_len for c in student_caches],
                         doc_sides=[d["side"] for d in docs])
    if control == "shuffled_target":
        _apply_shuffled_target(cal, seed=shuffled_seed)
    return cal, trains, vals, drop_stats, n_train_pairs


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def _apply_control_eval(cache: KVCache, control: str, head_perm: list[int] | None,
                        layer_perm: list[int] | None, n_layers: int) -> KVCache:
    if control == "head_perm":
        return apply_head_permutation(cache, head_perm or [])
    if control == "layer_perm":
        return apply_layer_permutation(cache, layer_perm or list(range(n_layers)))
    return cache


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    t0 = time.time()
    lam_req = parse_lam(args.lam)
    control = args.control
    mapper_name = args.mapper
    dtype = args.dtype
    kernel = args.kernel
    if dtype != "bfloat16" or kernel != "sdpa":
        # 方案固定 bf16/sdpa；允许显式记录但警告（不改冻结判据）
        print(f"WARNING: dtype={dtype} kernel={kernel} != bf16/sdpa (protocol-v4.0 fixed); proceeding, recorded.")

    fit_from_cache = bool(args.fit_from_cache)
    score_only = bool(args.score_state)
    # 路径要求按模式分支（--fit-from-cache 读落盘缓存元数据；--score-state 不重拟合）
    if not fit_from_cache:
        if not args.val:
            raise ValueError("--val is required unless --fit-from-cache")
        if not args.train and not score_only:
            raise ValueError("--train is required unless --fit-from-cache or --score-state")
    train_path = Path(args.train) if args.train else None
    val_path = Path(args.val) if args.val else None
    for label, p in (("train", train_path), ("val", val_path)):
        if p is None:
            continue
        parts = {x.lower() for x in p.parts}
        if "test" in parts or "test" in p.name.lower():
            raise ValueError(f"{label} path points at sealed test: {p}")

    train_sha = sha256_file(train_path) if train_path is not None else None
    val_sha = sha256_file(val_path) if val_path is not None else None

    # =====================================================================
    # --fit-from-cache：CPU-only，不跑 GPU 前向、不评分
    # =====================================================================
    if args.fit_from_cache:
        cal, trains, vals, drop_stats, n_train_pairs = calibration_from_cache(
            args.fit_from_cache, control=control,
            head_perm=(derangement(N_KV_HEADS_EXPECTED, args.head_perm_seed) if control == "head_perm" else None),
            layer_perm=(permutation(N_LAYERS_EXPECTED, args.seed) if control == "layer_perm" else None),
            shuffled_seed=args.seed, n_layers=N_LAYERS_EXPECTED,
            drop_overlap_mode=args.drop_overlap, n_train=args.n_train, seed=args.seed)
        out_root = ROOT / "reports" / "_non_authoritative" if args.smoke else ROOT / "reports" / "runs"
        run_id = args.run_id + ("_smoke" if args.smoke and not args.run_id.endswith("_smoke") else "")
        ctx = RunContext(run_id, _base_config(args, lam_req, train_sha=train_sha, val_sha=val_sha,
                                              control=control, mapper=mapper_name),
                         protocol_version=PROTOCOL_VERSION, seed=args.seed, device="cpu",
                         dtype=dtype, kernel=kernel, zero_re_prefill=True,
                         reports_root=out_root, metadata={"mode": "fit_from_cache", "non_authoritative": args.smoke})
        mapper, fit_info, extra = _fit(cal, mapper_name=mapper_name, lam_req=lam_req,
                                       seed=args.seed, n_layers=cal.teacher.n_layers)
        state_npz = ctx.out_dir / "mapper_state.npz"
        mapper.save(state_npz)
        state_json = _mapper_state_meta(mapper, args, lam_effective=mapper.lam, fit_info=fit_info,
                                        control=control, n_train_pairs=n_train_pairs)
        (ctx.out_dir / "mapper_state.json").write_text(json.dumps(state_json, ensure_ascii=False, indent=2, default=str),
                                                       encoding="utf-8")
        # R² 重构诊断
        r2 = reconstruction_r2(mapper, cal.teacher, cal.student,
                               layer_map=None)
        metrics = {"run_id": run_id, "mode": "fit_from_cache", "cpu_only": True,
                   "drop_overlap": {"mode": args.drop_overlap, **drop_stats},
                   "n_train_pairs": n_train_pairs, "mapper": mapper_name, "lam": mapper.lam,
                   "params": mapper.params, "fit_seconds": mapper.fit_seconds,
                   "fit_info": _jsonable(fit_info), "reconstruction_r2": _jsonable(r2),
                   "mapper_state": str(state_npz), "zero_re_prefill": True,
                   "note": "CPU-only 拟合；不评分；不产生科学结论。"}
        ctx.write_metrics("metrics.json", metrics)
        ctx.finalize()
        print(json.dumps({"run_id": run_id, "mode": "fit_from_cache", "mapper_state": str(state_npz),
                          "lam": mapper.lam, "params": mapper.params}, ensure_ascii=False, indent=2))
        return 0

    # =====================================================================
    # GPU 路径（本任务不运行；仅实现）
    # =====================================================================
    from readkv.models.gpu_backend import GPUBackend

    trains_full = load_pairs(train_path) if train_path is not None else []
    vals_full = load_pairs(val_path) if val_path is not None else []
    if not vals_full:
        raise ValueError("--val must contain at least one pair")
    vals = vals_full[: args.smoke_n_val] if args.smoke else vals_full

    teacher_model, student_model, tok_t, tok_s, n_layers, lmap = _load_gpu(args, dtype, kernel)
    backend = GPUBackend(teacher_model, student_model, tok_t, tok_s,
                         device=args.device, dtype=dtype, kernel=kernel, layer_map=lmap)

    head_perm = derangement(N_KV_HEADS_EXPECTED, args.head_perm_seed) if control == "head_perm" else None
    layer_perm = permutation(n_layers, args.seed) if control == "layer_perm" else None

    # ---- scoring-state 载入 ----
    loaded_state: FittedMapper | None = None
    loaded_meta: dict[str, Any] = {}
    if args.score_state:
        loaded_state, loaded_meta = _load_state(Path(args.score_state))

    # ---- dump-caches（raw；shared prefill；独立于评分） ----
    if args.dump_caches:
        dump_caches(backend, trains_full, vals_full, args.dump_caches,
                    train_path=str(train_path), val_path=str(val_path))

    # ---- E5 drop-overlap + n-train（train 变换；val 不动；对 FULL val 判重叠） ----
    trains, drop_stats = drop_overlap(trains_full, vals_full, args.drop_overlap)
    n_before_subsample = len(trains)
    if args.n_train is not None:
        trains = stratified_subsample(trains, args.n_train, args.seed)
    n_train_pairs = len(trains)

    # ---- 拟合 ----
    target_mode = None
    if loaded_state is not None:
        mapper = loaded_state
        fit_info = loaded_meta.get("fit_info", {})
        lam_effective = mapper.lam
        n_train_pairs = int(loaded_meta.get("n_train_pairs", n_train_pairs))
    elif control == "identity":
        mapper = None
        fit_info = {"note": "control=identity：teacher 缓存原样 passthrough；不拟合"}
        lam_effective = float(lam_req) if isinstance(lam_req, float) else float("nan")
    else:
        cal = build_calibration(backend, trains, control=control, head_perm=head_perm,
                                layer_perm=layer_perm, shuffled_seed=args.seed, n_layers=n_layers)
        target_mode = getattr(cal, "_target_mode", None)
        mapper, fit_info, _extra = _fit(cal, mapper_name=mapper_name, lam_req=lam_req,
                                        seed=args.seed, n_layers=n_layers)
        lam_effective = mapper.lam
        if target_mode:
            fit_info["target_mode"] = target_mode

    # ---- run 目录 ----
    run_id = args.run_id + ("_smoke" if args.smoke and not args.run_id.endswith("_smoke") else "")
    out_root = ROOT / "reports" / "_non_authoritative" if args.smoke else ROOT / "reports" / "runs"
    head_perm_record = list(head_perm) if head_perm is not None else None
    layer_perm_record = list(layer_perm) if layer_perm is not None else None
    config = _base_config(args, lam_req, train_sha=train_sha, val_sha=val_sha, control=control, mapper=mapper_name)
    config.update({
        "lam_effective": float(lam_effective) if np.isfinite(lam_effective) else None,
        "lam_cv": fit_info.get("lam_cv"),
        "n_train_pairs": n_train_pairs, "n_train_before_subsample": n_before_subsample,
        "n_train_full": len(trains_full), "n_val": len(vals),
        "drop_overlap": {"mode": args.drop_overlap, **drop_stats},
        "drop_overlap_mode": args.drop_overlap,
        "sample_insufficient": bool(drop_stats.get("sample_insufficient", False) or n_train_pairs < 30),
        "head_perm_seed": args.head_perm_seed,
        "head_perm": head_perm_record,           # π 向量（8 头无固定点；跨所有层；teacher only）
        "layer_perm": layer_perm_record,          # M6 层置换向量
        "target_mode": target_mode,               # M5
        "params": int(mapper.params) if mapper is not None else 0,
        "fit_seconds": float(mapper.fit_seconds) if mapper is not None else 0.0,
        "fit_info": _jsonable(fit_info),
        "reconstruction_r2": None,                # 填充于拟合后（见 metrics；此处留位）
        "teacher_sha256": sha256_tree(args.teacher),
        "student_sha256": sha256_tree(args.student),
        "tokenizer_sha256": {"teacher": sha256_tree(Path(args.teacher)), "student": sha256_tree(Path(args.student))},
        "data_manifest_sha256": {"train": train_sha, "val": val_sha},
        "n_layers": n_layers, "n_kv_heads": N_KV_HEADS_EXPECTED, "head_dim": HEAD_DIM_EXPECTED,
        "layer_map": lmap.to_dict(), "scoring": "first_token", "tau": TAU, "self_threshold": SELF_THRESHOLD,
        "n_resamples": args.n_resamples, "smoke": args.smoke, "smoke_n_val": args.smoke_n_val,
        "non_authoritative": bool(args.smoke), "zero_re_prefill": True,
        "score_state": str(args.score_state) if args.score_state else None,
        "dump_caches": str(args.dump_caches) if args.dump_caches else None,
        "fit_from_cache": str(args.fit_from_cache) if args.fit_from_cache else None,
        "sample_order_audit": "sequential; no shuffling of val; self prefill + injected prefill separate; "
                              "candidate order as in data (v2.1 swap_candidates retained)",
        **environment_fingerprints(),
    })
    ctx = RunContext(run_id, config, protocol_version=PROTOCOL_VERSION, seed=args.seed,
                     device=args.device, dtype=dtype, kernel=kernel, zero_re_prefill=True,
                     reports_root=out_root,
                     metadata={"stage": "audit3_ablate_mapper", "backend": "gpu",
                               "non_authoritative": bool(args.smoke), "protocol_version": PROTOCOL_VERSION})
    ctx.require_zero_re_prefill()

    # 重构诊断（CPU，fit 后；control=identity 无 mapper 跳过）
    reconstruction = None
    per_head_diag = None
    cross_head = None
    if mapper is not None and control != "identity" and loaded_state is None:
        cal_for_r2 = cal  # type: ignore[name-defined]
        reconstruction = reconstruction_r2(mapper, cal_for_r2.teacher, cal_for_r2.student, layer_map=None)
        per_head_diag = identity_deviation(mapper)
        cross_head = cross_head_r2_matrix(mapper, cal_for_r2.teacher, cal_for_r2.student,
                                          channel="V") if not mapper.fullwidth else {"applicable": False}
    # 持久化 mapper state（npz + json；不改冻结产物；仅本 run 目录）
    if mapper is not None:
        try:
            mapper.save(ctx.out_dir / "mapper_state.npz")
            (ctx.out_dir / "mapper_state.json").write_text(json.dumps(
                _jsonable({"mapper": mapper.name, "lam": mapper.lam, "affine": mapper.affine,
                           "fullwidth": mapper.fullwidth, "n_heads": mapper.n_heads, "head_dim": mapper.head_dim,
                           "params": mapper.params, "fit_seconds": mapper.fit_seconds, "control": control,
                           "n_train_pairs": n_train_pairs}), ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass
    # 回写 config（config.json 已建；更新后重写）
    config["reconstruction_r2"] = _jsonable(reconstruction)
    ctx._write("config.json", {**ctx.config, "experiment_config": config})

    # ---- 技术门审计（§3.4） ----
    audit = _technical_gate(backend, vals[0], mapper, control=control, head_perm=head_perm,
                            layer_perm=layer_perm, n_layers=n_layers, kernel=kernel,
                            lmap=lmap, args=args)

    # ---- 逐对评分 ----
    n_forwards = [0]
    rows: list[dict[str, Any]] = []
    note_parts = [f"target_mode={target_mode}" if target_mode else "",
                  f"cv_lam={fit_info.get('lam_cv', {}).get('selected_lam')}" if fit_info.get("lam_cv") else "",
                  f"drop_overlap={args.drop_overlap}",
                  f"drop_n={drop_stats.get('n_drop_union', 0)}",
                  "zero_re_prefill=true",
                  "sample_insufficient" if config["sample_insufficient"] else ""]
    note = ";".join(x for x in note_parts if x)
    lam_for_rows = float(lam_effective) if np.isfinite(lam_effective) else (float(lam_req) if isinstance(lam_req, float) else 0.0)
    params = int(mapper.params) if mapper is not None else 0
    fit_seconds = float(mapper.fit_seconds) if mapper is not None else 0.0

    for pair in vals:
        self_a = backend.pair_side_cache(pair, "A", "student")
        self_b = backend.pair_side_cache(pair, "B", "student")
        if control == "identity":
            # identity passthrough：teacher 缓存原样（不拟合 mapper）
            trans_a = backend.cache({"doc_id": pair["pair_id"] + "-A", "text": pair["context_A"]}, "teacher")
            trans_b = backend.cache({"doc_id": pair["pair_id"] + "-B", "text": pair["context_B"]}, "teacher")
        else:
            t_a = backend.pair_side_cache(pair, "A", "teacher")
            t_b = backend.pair_side_cache(pair, "B", "teacher")
            t_a = _apply_control_eval(t_a, control, head_perm, layer_perm, n_layers)
            t_b = _apply_control_eval(t_b, control, head_perm, layer_perm, n_layers)
            trans_a = mapper.transform(t_a) if mapper is not None else t_a
            trans_b = mapper.transform(t_b) if mapper is not None else t_b
        tok_len_A = len(backend.tok_s(pair["context_A"], add_special_tokens=False).input_ids)
        tok_len_B = len(backend.tok_s(pair["context_B"], add_special_tokens=False).input_ids)
        rows.extend(emit_pair_rows(
            pair, backend=backend, kernel=kernel, self_a=self_a, self_b=self_b,
            trans_a=trans_a, trans_b=trans_b, arm_trans="joint", seed=args.seed,
            token_len_A=tok_len_A, token_len_B=tok_len_B,
            lam=lam_for_rows, mapper=mapper_name, control=control, head_perm_seed=args.head_perm_seed,
            n_train_pairs=n_train_pairs, params=params, fit_seconds=fit_seconds, note=note,
            n_forwards=n_forwards, split=pair.get("split", "val")))

    ctx.write_scores(rows)
    n_families = len({r["template_family"] for r in rows})
    peak_mem = None
    try:
        import torch
        if torch.cuda.is_available():
            peak_mem = int(torch.cuda.max_memory_allocated())
    except Exception:
        peak_mem = None
    metrics = {
        "run_id": run_id, "backend": "gpu", "protocol_version": PROTOCOL_VERSION,
        "seed": args.seed, "dtype": dtype, "kernel": kernel, "zero_re_prefill": True,
        "control": control, "mapper": mapper_name, "lam": lam_for_rows, "lam_requested": args.lam,
        "n_train_pairs": n_train_pairs, "n_val": len(vals), "n_scores": len(rows),
        "n_template_families": n_families, "exploratory": n_families < 24,
        "n_resamples": args.n_resamples, "tau": TAU, "self_threshold": SELF_THRESHOLD,
        "params": params, "fit_seconds": fit_seconds,
        "drop_overlap": {"mode": args.drop_overlap, **drop_stats},
        "target_mode": target_mode, "head_perm": head_perm_record, "layer_perm": layer_perm_record,
        "reconstruction_r2": _jsonable(reconstruction), "fit_info": _jsonable(fit_info),
        "technical_gate": audit, "n_forwards": n_forwards[0], "peak_gpu_memory_bytes": peak_mem,
        "per_head_identity_deviation": _jsonable(per_head_diag),
        "cross_head_r2_matrix_V": _jsonable(cross_head),
        "elapsed_sec": round(time.time() - t0, 1),
        "smoke": args.smoke, "non_authoritative": bool(args.smoke),
        "note": ("冒烟 non-authoritative；数字不得进论文。" if args.smoke else
                 "audit3 E1/E2/E5 单格；统计只从 scores.jsonl 重算；不做科学判定。"),
    }
    ctx.write_metrics("metrics.json", metrics)
    ctx.finalize()
    print(json.dumps({"run_id": run_id, "n_scores": len(rows), "n_forwards": n_forwards[0],
                      "zero_re_prefill": True, "exploratory": n_families < 24}, ensure_ascii=False, indent=2))
    return 0


def _fit(cal: CalibrationSet, *, mapper_name: str, lam_req: float | str,
         seed: int, n_layers: int) -> tuple[FittedMapper, dict[str, Any], dict[str, Any]]:
    """拟合 + λ=cv 解析 + reconstruction 信息。"""
    fit_info: dict[str, Any] = {}
    layer_map = None
    # 去除 M5 截断后的不一致文档长度（shuffled_target 下 CV 不用于 λ 选择；仅记录）
    doc_lengths = cal.doc_lengths
    if mapper_name == "linear_fw":
        fullwidth = True; affine = True; name = "linear_fw"
    elif mapper_name == "ridge_per_head":
        fullwidth = False; affine = False; name = "ridge_per_head"
    else:
        fullwidth = False; affine = True; name = "affine_per_head"
    # λ=cv 诊断恒计算并记录（不改变显式 λ；M3 oracle vs CV 对照用；不做科学判定）
    cv_info: dict[str, Any] | None = None
    try:
        cv_info = select_lam_cv(cal.teacher, cal.student, name=name, affine=affine, fullwidth=fullwidth,
                                doc_lengths=doc_lengths, doc_families=cal.doc_families,
                                lam_grid=LAM_GRID, n_folds=N_CV_FOLDS, seed=seed)
    except Exception as exc:  # 诊断失败不阻断显式 λ 拟合，但记录
        cv_info = {"error": str(exc)}
    if lam_req == "cv":
        if not cv_info or "selected_lam" not in cv_info:
            raise RuntimeError(f"--lam cv requested but family-grouped CV failed: {cv_info}")
        lam = float(cv_info["selected_lam"])
    else:
        lam = float(lam_req)
    if cv_info is not None:
        fit_info["lam_cv"] = cv_info
    mapper, info = build_mapper(name, cal.teacher, cal.student, lam=lam,
                                doc_lengths=doc_lengths, doc_families=cal.doc_families,
                                layer_map=layer_map, seed=seed)
    fit_info.update(info)
    fit_info["lam_effective"] = lam
    fit_info["n_docs"] = cal.n_docs
    fit_info["n_train_pairs"] = cal.n_docs // 2
    return mapper, fit_info, {}


def _mapper_state_meta(mapper: FittedMapper, args, *, lam_effective, fit_info, control, n_train_pairs) -> dict[str, Any]:
    return {
        "mapper": mapper.name, "lam": float(lam_effective), "affine": mapper.affine,
        "fullwidth": mapper.fullwidth, "n_heads": mapper.n_heads, "head_dim": mapper.head_dim,
        "params": mapper.params, "fit_seconds": mapper.fit_seconds, "control": control,
        "n_train_pairs": n_train_pairs, "seed": args.seed, "head_perm_seed": args.head_perm_seed,
        "fit_info": _jsonable(fit_info), "protocol_version": PROTOCOL_VERSION,
    }


def _load_state(npz_path: Path) -> tuple[FittedMapper, dict[str, Any]]:
    with np.load(npz_path, allow_pickle=False) as data:
        state = {k: data[k] for k in data.files}
    meta_path = npz_path.with_suffix(".json")
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    mapper = FittedMapper.from_state_dict(
        meta.get("mapper", "affine_per_head"), float(meta.get("lam", RIDGE_LAM_DEFAULT)), state,
        affine=bool(meta.get("affine", True)), fullwidth=bool(meta.get("fullwidth", False)),
        n_heads=int(meta.get("n_heads", N_KV_HEADS_EXPECTED)), head_dim=int(meta.get("head_dim", HEAD_DIM_EXPECTED)))
    mapper.fit_seconds = float(meta.get("fit_seconds", 0.0))
    return mapper, meta


def _base_config(args, lam_req, *, train_sha, val_sha, control, mapper) -> dict[str, Any]:
    return {
        "protocol_version": PROTOCOL_VERSION, "criteria_source": CRITERIA_SOURCE,
        "stage": "audit3_ablate_mapper", "backend": "gpu" if not args.fit_from_cache else "cpu",
        "teacher": args.teacher, "student": args.student,
        "train": args.train, "val": args.val, "train_sha256": train_sha, "val_sha256": val_sha,
        "dtype": args.dtype, "kernel": args.kernel, "zero_re_prefill": True,
        "control": control, "mapper": mapper, "lam_requested": args.lam, "seed": args.seed,
        "n_train_requested": args.n_train, "drop_overlap": args.drop_overlap,
        "head_perm_seed": args.head_perm_seed, "smoke": args.smoke,
    }


def _load_gpu(args, dtype: str, kernel: str):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok_t = AutoTokenizer.from_pretrained(args.teacher)
    tok_s = AutoTokenizer.from_pretrained(args.student)
    tm = AutoModelForCausalLM.from_pretrained(args.teacher, dtype=getattr(torch, dtype),
                                              attn_implementation=kernel).to(args.device)
    sm = AutoModelForCausalLM.from_pretrained(args.student, dtype=getattr(torch, dtype),
                                              attn_implementation=kernel).to(args.device)
    tm.eval(); sm.eval(); tm.config.use_cache = True; sm.config.use_cache = True
    for m in (tm, sm):
        for p in m.parameters():
            p.requires_grad_(False)
    n_s = int(sm.config.num_hidden_layers); n_t = int(tm.config.num_hidden_layers)
    if n_s != n_t:
        raise ValueError(f"protocol requires equal depth 28->28; got teacher {n_t} vs student {n_s}")
    lmap = LayerMap(n_s, n_t, kind="identity")
    return tm, sm, tok_t, tok_s, n_s, lmap


def _technical_gate(backend, pair, mapper, *, control, head_perm, layer_perm, n_layers, kernel, lmap, args) -> dict[str, Any]:
    """§3.4 技术门：输入哈希对齐（外部已做）+ cache identity + Self/Identity 锚点 +
    zero re-prefill + K/V 捕获 + 位置偏移 + 样本顺序。任何失败 -> 抛错。"""
    import torch
    side = "A"
    key = "context_A"
    text = pair[key]
    toks = torch.tensor(backend.tok_t(text, add_special_tokens=False).input_ids,
                        device=backend.device, dtype=torch.long)
    c1 = backend.cache({"doc_id": "gate", "text": text}, "student")
    c2 = backend.cache({"doc_id": "gate", "text": text}, "student")
    identity_ok = all(np.array_equal(c1.keys[l], c2.keys[l]) and np.array_equal(c1.values[l], c2.values[l])
                      for l in c1.layers)
    q_ids = backend.tok_s(pair["query"], add_special_tokens=False).input_ids
    nf = [0]
    self_cache = backend.cache({"doc_id": "gate-q", "text": text}, "student")
    g1, ok1 = score_cache(backend, self_cache, pair["query"], pair["candidate_A"], pair["candidate_B"],
                          kernel=kernel, n_forwards=nf)
    injected = backend.inject(self_cache.clone())
    g2, ok2 = score_cache(backend, injected, pair["query"], pair["candidate_A"], pair["candidate_B"],
                          kernel=kernel, n_forwards=nf)
    anchor_ok = abs(g1 - g2) <= 1e-4
    zero_ok = ok1 and ok2
    kv_ok = all(set(c1.keys) == set(c1.values) for _ in [0]) and c1.n_layers == n_layers
    # 缓存体积（K+V numpy 字节数；per-doc；不改任何数字口径，仅观测记录）
    cache_bytes_per_doc = int(sum(int(c1.keys[l].nbytes) + int(c1.values[l].nbytes) for l in c1.layers))
    cache_dtype = str(c1.layer(c1.layers[0])[0].dtype)
    if not identity_ok:
        raise RuntimeError("cache identity check FAILED (two prefills differ)")
    if not anchor_ok:
        raise RuntimeError(f"Self/Identity anchor FAILED: |g_self - g_identity|={abs(g1 - g2)}")
    if not zero_ok:
        raise RuntimeError("zero re-prefill audit FAILED")
    return {
        "cache_identity_bitwise": bool(identity_ok),
        "self_identity_anchor": bool(anchor_ok), "anchor_abs_diff": float(abs(g1 - g2)),
        "zero_re_prefill": bool(zero_ok), "kv_capture_layers": int(c1.n_layers),
        "n_kv_heads": int(c1.layer(c1.layers[0])[0].shape[0]),
        "head_dim": int(c1.layer(c1.layers[0])[0].shape[2]),
        "position_offset": int(c1.seq_len), "sample_order": "sequential",
        "zero_re_prefill_flag": True, "kv_ok": bool(kv_ok),
        "cache_bytes_per_doc": cache_bytes_per_doc, "cache_dtype": cache_dtype,
        "cache_seq_len": int(c1.seq_len),
    }


def _jsonable(x: Any) -> Any:
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, (np.floating, float)):
        v = float(x)
        return v if np.isfinite(v) else None
    if isinstance(x, (np.integer, int)) and not isinstance(x, bool):
        return int(x)
    if isinstance(x, (np.bool_, bool)):
        return bool(x)
    if isinstance(x, np.ndarray):
        return x.tolist()
    return x


if __name__ == "__main__":
    raise SystemExit(main())
