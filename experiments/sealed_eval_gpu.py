"""audit3 E4 密封评测集 GPU 入口（protocol-v4.0 E4；**单次运行，不提供任何调参选项**）。

`docs/audit/GPU_experiment_plan_audit2.md` §4 E4 + §11 + prereg E4（prereg v4.0 **已冻结**，
2026-12-02，D10 + D11；判据正文逐字未动；`version` 仍为 `"4.0-draft"`，status=frozen；
本脚本产物 `protocol_version` 保留 `"4.0-draft"` 值）。PI 已书面批准 E4 纳入范围
（见 docs/decisions/audit3_gpu_scope_amendment_e4.md D11）；**但本任务只做实现准备，
不运行任何 GPU 实验或 smoke**，GPU 运行须**另行显式授权**。

只接受 `--manifest sealed/manifest.json`（E4 验收门自检 manifest，由
`scripts/build_sealed_set.py` 生成；manifest 哈希 + 样本文件 sha256 核对）+
`--prereg-hash <sha256>`（`configs/prereg/gpu_followup_v4.0.yaml` 文件 sha256；
**哈希不符即拒绝**）+ `--prereg` 路径 + `--teacher/--student` + `--mapper
{affine_per_head,kd_only}` + `--seed` + `--run-id` + `--train`（固定 train，**必须
在 `data/audit_2x2/fixed/` 下**；kd 的固定 train 来自 data/audit_2x2/fixed/）。

**不提供任何调参选项**：λ 固定 1e-3（affine）；kd_only `epochs=8, lr=1e-3`
（prereg 冻结）；n_train=120；dtype=bfloat16；kernel=sdpa；strict zero_re_prefill=true；
scoring=first_token（与已发表口径一致）；τ=1.0；self_threshold=0.1；**不读取 sealed
集做训练/调参**；单次运行、不可重看后重跑。

**共享 Self 锚点只算一次**：Self 不依赖 mapper；本 run 内每 pair 只 prefill+评分一次；
若 `<reports_root>/sealed_self_anchor.jsonl` 已存在（前一 cell 写入），直接复用、不重算；
arm=self 行在表中重复展示，但计算只发生一次。该 artifact 写入 run 目录 +
`<reports_root>/sealed_self_anchor.jsonl`。

**主端点**：Joint dual 的 **kd−affine** 差、template_family 簇级 95% CI（10,000 bootstrap，
由 `scripts/audit3_analysis.py` E4 从 scores.jsonl 重算）；本脚本不做科学判定。
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from readkv.cache.cache import KVCache
from readkv.mapper.representation import AffineMapper
from readkv.runtime import RunContext

from experiments.ablate_mapper_gpu import (
    N_RESAMPLES,
    SCHEMA_FIELDS,
    SELF_THRESHOLD,
    TAU,
    _jsonable,
    score_cache,
    sha256_file,
    sha256_tree,
)

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_VERSION = "4.0-draft"
SEALED_VERSION_TAG = "cf_pairs_sealed_v3"
RIDGE_LAM = 1e-3                     # 冻结；不提供调参
KD_EPOCHS = 8                        # 冻结；不提供调参
KD_LR = 1e-3                         # 冻结；不提供调参
N_TRAIN = 120                        # 冻结；kd/affine 固定 train
FIXED_TRAIN_DIR = ROOT / "data" / "audit_2x2" / "fixed"
DEFAULT_PREREG = ROOT / "configs" / "prereg" / "gpu_followup_v4.0.yaml"
DEFAULT_TEACHER = "/root/.cache/modelscope/models/Qwen--Qwen3-1.7B/snapshots/master"
DEFAULT_STUDENT = "/root/.cache/modelscope/models/Qwen--Qwen3-0.6B/snapshots/master"
ARM_SELF = "self"; ARM_JOINT = "joint"


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run-id", required=True)
    p.add_argument("--manifest", required=True, help="sealed/manifest.json（E4 验收门自检 manifest）")
    p.add_argument("--prereg", default=str(DEFAULT_PREREG), help="prereg v4.0 路径（hash 对象）")
    p.add_argument("--prereg-hash", required=True, help="prereg 文件 sha256；**不符即拒绝**")
    p.add_argument("--teacher", default=DEFAULT_TEACHER)
    p.add_argument("--student", default=DEFAULT_STUDENT)
    p.add_argument("--mapper", choices=("affine_per_head", "kd_only"), required=True)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--train", default=None,
                   help="固定 train JSONL；默认 data/audit_2x2/fixed/train_seed{seed}.jsonl；**必须在 data/audit_2x2/fixed/ 下**")
    p.add_argument("--device", default="cuda")
    p.add_argument("--out-dir", default=None, help="产物父目录；默认 reports/runs")
    # 固定：dtype=bfloat16 kernel=sdpa zero_re_prefill=true scoring=first_token；不暴露任何调参。
    return p.parse_args(argv)


def _norm(s: Any) -> str:
    return str(s or "").strip()


def verify_prereg_hash(prereg_path: str | Path, prereg_hash: str) -> None:
    actual = sha256_file(prereg_path)
    if actual != prereg_hash.strip().lower():
        raise ValueError(
            f"prereg hash mismatch: file sha256={actual} != --prereg-hash={prereg_hash}; "
            "拒绝运行（判据哈希不符）。prereg v4.0 已于 2026-12-02 冻结；哈希须与冻结文件逐字节一致。")


def verify_manifest(manifest_path: str | Path) -> tuple[dict[str, Any], list[dict[str, Any]], Path]:
    """核对 manifest + 样本文件 sha256 + 每条样本 hash + 验收门；返回 (manifest, pairs, samples_path)。"""
    mp = Path(manifest_path)
    manifest = json.loads(mp.read_text(encoding="utf-8"))
    if manifest.get("name") != SEALED_VERSION_TAG and manifest.get("version_tag") != SEALED_VERSION_TAG:
        raise ValueError(f"manifest is not {SEALED_VERSION_TAG}: {mp}")
    acc = manifest.get("acceptance", {})
    if acc and not acc.get("all_mandatory_pass", False):
        raise ValueError(f"sealed manifest acceptance gate not passed: {mp}")
    samples_name = next(iter(manifest.get("file_sha256", {})), None)
    samples_path = mp.parent / samples_name if samples_name else mp.parent / "cf_pairs_sealed_v3.jsonl"
    if not samples_path.exists():
        raise FileNotFoundError(samples_path)
    recorded = manifest.get("file_sha256", {}).get(samples_name or samples_path.name)
    if recorded and sha256_file(samples_path) != recorded:
        raise ValueError(f"sealed samples sha256 mismatch: {samples_path}")
    pairs = [json.loads(l) for l in samples_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    # 每条样本 hash 核对
    sample_hashes = manifest.get("sample_hashes", {})
    for p in pairs:
        rec = sample_hashes.get(p["pair_id"])
        if rec and rec != p.get("sample_hash"):
            raise ValueError(f"sample_hash mismatch for {p['pair_id']}")
    # per-structure >=10 & 24 families（若 manifest 声明，核对实际）
    fams = {p["template_family"] for p in pairs}
    if manifest.get("n_structures") and len(fams) != int(manifest["n_structures"]):
        raise ValueError(f"n_structures mismatch: manifest={manifest['n_structures']} actual={len(fams)}")
    return manifest, pairs, samples_path


def resolve_train(args, seed: int) -> Path:
    if args.train:
        p = Path(args.train)
    else:
        p = FIXED_TRAIN_DIR / f"train_seed{seed}.jsonl"
    rp = p.resolve()
    fixed = FIXED_TRAIN_DIR.resolve()
    if fixed not in rp.parents and rp.parent != fixed:
        raise ValueError(f"kd/affine fixed train must live under {fixed}; got {p}")
    if "test" in rp.name.lower() or "sealed" in rp.name.lower():
        raise ValueError(f"sealed set must not be used for training; got {p}")
    if not rp.exists():
        raise FileNotFoundError(rp)
    return rp


def _emit_row(base: Mapping[str, Any], *, arm: str, g_self_A: float, g_self_B: float,
              g_trans_A: float, g_trans_B: float, cache_seq_len_A: int, cache_seq_len_B: int,
              correct_A: Any, correct_B: Any, token_len_A: int, token_len_B: int) -> dict[str, Any]:
    from experiments.ablate_mapper_gpu import _is_correct
    d_self = g_self_A - g_self_B; d_trans = g_trans_A - g_trans_B
    e_cf = abs(d_trans - d_self); evaluable = abs(d_self) > SELF_THRESHOLD
    from experiments.ablate_mapper_gpu import _flip_eligible
    flip_eligible = _flip_eligible(base.get("slice_id"), base.get("must_flip"))
    row = dict(base)
    row.update({
        "arm": arm, "token_len_A": int(token_len_A), "token_len_B": int(token_len_B),
        "cache_seq_len_A": int(cache_seq_len_A), "cache_seq_len_B": int(cache_seq_len_B),
        "g_self_A": float(g_self_A), "g_self_B": float(g_self_B),
        "g_trans_A": float(g_trans_A), "g_trans_B": float(g_trans_B),
        "pred_A": "A" if g_trans_A >= 0 else "B", "pred_B": "A" if g_trans_B >= 0 else "B",
        "correct_doc_A": bool(_is_correct(g_trans_A, correct_A)),
        "correct_doc_B": bool(_is_correct(g_trans_B, correct_B)),
        "D_self": float(d_self), "D_trans": float(d_trans), "E_CF": float(e_cf),
        "normalized_E_CF": float(e_cf / (abs(d_self) + TAU)),
        "dual_correct": bool(_is_correct(g_trans_A, correct_A) and _is_correct(g_trans_B, correct_B)),
        "flip_consistency": (bool(np.sign(d_trans) == np.sign(d_self)) if (evaluable and flip_eligible) else None),
        "evaluable": bool(evaluable),
    })
    for f in SCHEMA_FIELDS:
        row.setdefault(f, None)
    return {f: row[f] for f in SCHEMA_FIELDS}


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    t0 = time.time()
    dtype = "bfloat16"; kernel = "sdpa"          # 固定；不暴露调参

    # ---- E4 门控：prereg hash + manifest hash + 验收门 ----
    verify_prereg_hash(args.prereg, args.prereg_hash)
    manifest, sealed, samples_path = verify_manifest(args.manifest)
    train_path = resolve_train(args, args.seed)

    # ---- GPU（本任务不运行；仅实现） ----
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from readkv.models.gpu_backend import GPUBackend
    from readkv.models.layer_map import LayerMap

    tok_t = AutoTokenizer.from_pretrained(args.teacher)
    tok_s = AutoTokenizer.from_pretrained(args.student)
    tm = AutoModelForCausalLM.from_pretrained(args.teacher, dtype=torch.bfloat16, attn_implementation=kernel).to(args.device)
    sm = AutoModelForCausalLM.from_pretrained(args.student, dtype=torch.bfloat16, attn_implementation=kernel).to(args.device)
    tm.eval(); sm.eval(); tm.config.use_cache = True; sm.config.use_cache = True
    for m in (tm, sm):
        for p in m.parameters():
            p.requires_grad_(False)
    n_s = int(sm.config.num_hidden_layers); n_t = int(tm.config.num_hidden_layers)
    if n_s != n_t:
        raise ValueError(f"protocol requires equal depth 28->28; got {n_t}/{n_s}")
    lmap = LayerMap(n_s, n_t, kind="identity")
    backend = GPUBackend(tm, sm, tok_t, tok_s, device=args.device, dtype=dtype, kernel=kernel, layer_map=lmap)

    trains = [json.loads(l) for l in train_path.read_text(encoding="utf-8").splitlines() if l.strip()]

    # ---- mapper（不提供调参；λ=1e-3；kd epochs=8 lr=1e-3；n_train=120） ----
    n_forwards = [0]
    if args.mapper == "affine_per_head":
        cal_docs = [{"doc_id": f"{p['pair_id']}-{s}", "text": p[f"context_{s}"]} for p in trains for s in ("A", "B")]
        from readkv.evaluate.pipeline import stack_caches
        ts = stack_caches(backend, cal_docs, "teacher"); ss = stack_caches(backend, cal_docs, "student")
        mapper: Any = AffineMapper(lam=RIDGE_LAM, channel="both").fit(ts, ss, layer_map=lmap)
        mapper_name = "affine_per_head"; params = sum(m.size for m in mapper.matrices.values())
    else:
        from readkv.data.build_cf_pairs import CFPair
        from readkv.train.kd_gpu import train_kd_gpu
        cal_pairs = [CFPair.from_record(p) for p in trains]
        mapper = train_kd_gpu(backend, cal_pairs, method="kd", epochs=KD_EPOCHS, lr=KD_LR, seed=args.seed)
        mapper_name = "kd_only"
        try:
            params = int(sum(np.asarray(v).size for v in mapper.module.state_dict_numpy().values()))  # type: ignore
        except Exception:
            params = 0

    # ---- run dir ----
    out_root = Path(args.out_dir) if args.out_dir else (ROOT / "reports" / "runs")
    shared_anchor_path = out_root / "sealed_self_anchor.jsonl"
    out_root.mkdir(parents=True, exist_ok=True)
    ctx = RunContext(
        args.run_id,
        {
            "stage": "audit3_sealed_e4", "protocol_version": PROTOCOL_VERSION,
            "criteria_source": "configs/prereg/gpu_followup_v4.0.yaml (frozen; read-only)",
            "backend": "gpu", "dtype": dtype, "kernel": kernel, "zero_re_prefill": True,
            "mapper": mapper_name, "seed": args.seed, "n_train": N_TRAIN,
            "ridge_lambda": RIDGE_LAM if mapper_name == "affine_per_head" else None,
            "kd_epochs": KD_EPOCHS if mapper_name == "kd_only" else None,
            "kd_lr": KD_LR if mapper_name == "kd_only" else None,
            "teacher": args.teacher, "student": args.student,
            "teacher_sha256": sha256_tree(args.teacher), "student_sha256": sha256_tree(args.student),
            "train": str(train_path), "train_sha256": sha256_file(train_path),
            "manifest": str(args.manifest), "manifest_sha256": sha256_file(args.manifest),
            "sealed_samples_sha256": sha256_file(samples_path),
            "prereg": str(args.prereg), "prereg_hash": args.prereg_hash.strip().lower(),
            "sealed_version_tag": SEALED_VERSION_TAG, "n_sealed_pairs": len(sealed),
            "n_structures": len({p["template_family"] for p in sealed}),
            "tau": TAU, "self_threshold": SELF_THRESHOLD, "scoring": "first_token",
            "n_resamples": N_RESAMPLES, "layer_map": lmap.to_dict(),
            "single_look": True, "tuning_options": [], "sealed_used_for_training": False,
            "exploratory": True,  # 除非外部注册完成，否则 exploratory；本脚本不声称 confirmatory
            "shared_self_anchor_once": True,
        },
        protocol_version=PROTOCOL_VERSION, seed=args.seed, device=args.device,
        dtype=dtype, kernel=kernel, zero_re_prefill=True, reports_root=out_root,
        metadata={"stage": "audit3_sealed_e4", "mapper": mapper_name, "single_look": True},
    )
    ctx.require_zero_re_prefill()

    # ---- 共享 Self 锚点：只算一次 ----
    anchor: dict[str, dict[str, float]] = {}
    if shared_anchor_path.exists():
        for line in shared_anchor_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                anchor[r["pair_id"]] = {"g_self_A": r["g_self_A"], "g_self_B": r["g_self_B"]}
    anchor_new: list[dict[str, Any]] = []

    rows: list[dict[str, Any]] = []
    for pair in sealed:
        query = str(pair["query"]); cand_a = str(pair["candidate_A"]); cand_b = str(pair["candidate_B"])
        correct_A = pair.get("correct_A", "A"); correct_B = pair.get("correct_B", "B")
        tok_len_A = len(backend.tok_s(pair["context_A"], add_special_tokens=False).input_ids)
        tok_len_B = len(backend.tok_s(pair["context_B"], add_special_tokens=False).input_ids)
        pid = pair["pair_id"]
        base = {
            "pair_id": pid, "sample_id": pair.get("sample_id", ""), "sample_hash": pair.get("sample_hash", ""),
            "version_tag": pair.get("version_tag", SEALED_VERSION_TAG), "split": pair.get("split", "test"),
            "slice_id": pair.get("slice_id", "F1"), "template_family": pair.get("template_family", ""),
            "cluster": pair.get("cluster", ""), "seed": args.seed,
            "correct_A": correct_A, "correct_B": correct_B,
            "lam": RIDGE_LAM if mapper_name == "affine_per_head" else None, "mapper": mapper_name,
            "control": "none", "head_perm_seed": None, "n_train_pairs": N_TRAIN,
            "params": params, "fit_seconds": 0.0, "note": "E4 sealed; single look; no tuning; zero_re_prefill=true",
        }
        # Self anchor（共享；只算一次）
        if pid in anchor:
            g_self_A = anchor[pid]["g_self_A"]; g_self_B = anchor[pid]["g_self_B"]
            self_cache_len_A = tok_len_A; self_cache_len_B = tok_len_B
        else:
            self_a = backend.pair_side_cache(pair, "A", "student")
            self_b = backend.pair_side_cache(pair, "B", "student")
            g_self_A, _ = score_cache(backend, self_a, query, cand_a, cand_b, kernel=kernel, n_forwards=n_forwards)
            g_self_B, _ = score_cache(backend, self_b, query, cand_a, cand_b, kernel=kernel, n_forwards=n_forwards)
            self_cache_len_A = self_a.seq_len; self_cache_len_B = self_b.seq_len
            anchor[pid] = {"g_self_A": g_self_A, "g_self_B": g_self_B}
            anchor_new.append({"pair_id": pid, "g_self_A": g_self_A, "g_self_B": g_self_B,
                               "correct_A": correct_A, "correct_B": correct_B,
                               "template_family": pair.get("template_family", ""), "seed": args.seed})
        # Self arm 行
        self_row = _emit_row(base, arm=ARM_SELF, g_self_A=g_self_A, g_self_B=g_self_B,
                             g_trans_A=g_self_A, g_trans_B=g_self_B,
                             cache_seq_len_A=self_cache_len_A, cache_seq_len_B=self_cache_len_B,
                             correct_A=correct_A, correct_B=correct_B, token_len_A=tok_len_A, token_len_B=tok_len_B)
        # Joint
        t_a = backend.pair_side_cache(pair, "A", "teacher"); t_b = backend.pair_side_cache(pair, "B", "teacher")
        m_a = mapper.transform(t_a); m_b = mapper.transform(t_b)
        g_trans_A, _ = score_cache(backend, m_a, query, cand_a, cand_b, kernel=kernel, n_forwards=n_forwards)
        g_trans_B, _ = score_cache(backend, m_b, query, cand_a, cand_b, kernel=kernel, n_forwards=n_forwards)
        joint_row = _emit_row(base, arm=ARM_JOINT, g_self_A=g_self_A, g_self_B=g_self_B,
                              g_trans_A=g_trans_A, g_trans_B=g_trans_B,
                              cache_seq_len_A=m_a.seq_len, cache_seq_len_B=m_b.seq_len,
                              correct_A=correct_A, correct_B=correct_B, token_len_A=tok_len_A, token_len_B=tok_len_B)
        rows.append(self_row); rows.append(joint_row)

    # 写共享锚点 artifact（run 目录 + shared root；若已存在不覆盖历史）
    (ctx.out_dir / "self_anchor.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in anchor_new) + ("\n" if anchor_new else ""), encoding="utf-8")
    if anchor_new and not shared_anchor_path.exists():
        shared_anchor_path.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in anchor_new) + "\n", encoding="utf-8")

    ctx.write_scores(rows)
    n_families = len({r["template_family"] for r in rows})
    metrics = {
        "run_id": args.run_id, "backend": "gpu", "protocol_version": PROTOCOL_VERSION,
        "mapper": mapper_name, "seed": args.seed, "dtype": dtype, "kernel": kernel, "zero_re_prefill": True,
        "n_sealed_pairs": len(sealed), "n_template_families": n_families,
        "exploratory": n_families < 24, "n_scores": len(rows), "n_forwards": n_forwards[0],
        "params": params, "single_look": True, "shared_self_anchor_once": True,
        "n_self_anchor_reused": len(sealed) - len(anchor_new),
        "primary_endpoint": "kd - affine Joint dual (family-cluster 95% CI); see scripts.audit3_analysis E4",
        "note": "E4 sealed；未外部注册 => exploratory；本脚本不做科学判定。",
        "elapsed_sec": round(time.time() - t0, 1),
    }
    ctx.write_metrics("metrics.json", metrics)
    ctx.finalize()
    print(json.dumps({"run_id": args.run_id, "mapper": mapper_name, "n_scores": len(rows),
                      "n_forwards": n_forwards[0], "zero_re_prefill": True,
                      "exploratory": n_families < 24}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
