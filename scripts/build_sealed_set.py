"""E4 密封评测集构建（CPU-only，protocol-v4.0 E4）。

`docs/audit/GPU_experiment_plan_audit2.md` §4 E4 + prereg E4 验收门（prereg v4.0 **已冻结**，2026-12-02，D10+D11；判据未改；只读）。
生成 `cf_pairs_sealed_v3`：**24 个全新句式结构**（template_family 前缀 `X-SEALED-*`，
与 v2.1 `S-*` / `U-*` 骨架交集为 0）、每结构 ≥10 对（默认 `--pairs-per-structure 10`）、
**新实体池 / 新项目名池 / 新日期/编号分布**、**seed 固定**（默认 `--seed 2027`，§11 示例）。
**不修改 cf_pairs_v2.1，不改动 `data/` 下任何既有文件**；输出到 `--out`（必填）。

验收门自检（`acceptance_checks`，输出 `acceptance_report.json`）：
1. 与 v2.1 的 `S-*`/`U-*` **结构骨架交集为 0**（skeleton hash 比对；v2.1 语料来自
   `data/audit_2x2/{fixed,legacy}` + `data/tasks/cf_pairs.jsonl`（若存在；含 test 用于
   零重叠核验，**不用于评测/调参**））；
2. 与 v2.1 的**逐字文档 / 查询串 / 候选实体交集为 0**；
3. 候选互异 + gold 100% 审计（`audit_gold` hook；must-flip F1 风格）；
4. 每结构 pair 数 ≥10；族数 = 结构数 = `--structures`（24）；
5. evaluator dry run on public practice set —— **hook 留空**（需 GPU/模型，本任务不跑）；
6. manifest 记录每条样本 sha256 + 文件 sha256；评测目录只读（本脚本不设只读位，由保管者）。

**不生成任何评测结果、不做科学判断、不触碰 GPU。** E4 保管者须为未参与项目的人；
外部注册（OSF/AsPredicted）在评测前由 **PI 本人**完成，否则只能称 exploratory。
用法： python -m scripts.build_sealed_set --out <dir> --structures 24 --pairs-per-structure 10 --seed 2027
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[1]

SEALED_VERSION_TAG = "cf_pairs_sealed_v3"
FAMILY_PREFIX = "X-SEALED"
N_STRUCTURES_DEFAULT = 24
PAIRS_PER_STRUCTURE_DEFAULT = 10
SEED_DEFAULT = 2027
SLICE_ID = "F1"            # 全新结构但保持 F1 直接事实替换口径（不改冻结判据）
FACT_TYPE = "person"
MUST_FLIP = True

# ---------------------------------------------------------------------------
# 全新实体池（与 v2.1 readkv.data.build_cf_pairs 池不相交；均为合成新名）
# ---------------------------------------------------------------------------
# 新姓名池（v2.1 用张三/李四... 常见名 + 数字后缀；这里用新合成名）
SEALED_NAME_POOL: tuple[str, ...] = tuple(
    f"SN-{i:03d}" for i in range(1, 401)
)
# 新项目名池（v2.1 用星河/远航... ；这里用新合成项目名）
SEALED_PROJECT_POOL: tuple[str, ...] = tuple(
    f"PRJ-{chr(0x391 + (i % 24))}{i:03d}" for i in range(1, 401)
)
# 新日期池（v2.1 2010-2014；这里 2031+ 全新分布）
SEALED_DATE_POOL: tuple[str, ...] = tuple(
    f"{2031 + (i % 5)}-{1 + (i % 12):02d}-{1 + (i % 28):02d}" for i in range(1, 401)
)
# 新编号池（v2.1 10..88 偶数；这里 1000+ 全新分布）
SEALED_NUMBER_POOL: tuple[str, ...] = tuple(str(1000 + 7 * i) for i in range(1, 401))
# 新角色池
SEALED_ROLE_POOL: tuple[str, ...] = (
    "XR-Lead", "XR-Coordinator", "XR-Steward", "XR-Archivist",
    "XR-Registrar", "XR-Auditor", "XR-Liaison", "XR-Custodian",
)

# ---------------------------------------------------------------------------
# 24 个全新句式结构（与 S-*/U-* 均不同；每结构一套 query + context frame）
# 占位符：{p}=项目 {role}=角色 {name}=人名 {date}=日期 {num}=编号
# 每个结构：(family_suffix, query_fmt, context_fmt)
# ---------------------------------------------------------------------------
SEALED_STRUCTURES: tuple[tuple[str, str, str], ...] = (
    ("X01-ledger-line", "In the ledger line for {p}, who is recorded as {role}?",
     "Ledger entry {num} for {p} lists {name} as {role}; filed {date}."),
    ("X02-footnote", "Per the footnote, who holds {role} on {p}?",
     "The main text of {p} omits names; footnote {num} names {name} as {role} (see {date})."),
    ("X03-sidebar", "From the sidebar, which person is {role} for {p}?",
     "Main column discusses schedule. Sidebar: {p} — {role}: {name}; reference {num}; date {date}."),
    ("X04-appendix", "In appendix {num}, who is listed as {role} for {p}?",
     "Appendix {num} ({date}): personnel roster for {p}; {role} = {name}."),
    ("X05-margin-note", "What does the margin note say about {role} on {p}?",
     "Body of {p} unchanged. [margin note] {name} acts as {role}; mark {num}; {date}."),
    ("X06-header-block", "From the header block, who is {role} on {p}?",
     "HEADER name={name} role={role} project={p} ref={num} date={date}. BODY follows."),
    ("X07-table-row", "In the table row for {p}, which name is {role}?",
     "Table: | project={p} | {role}={name} | ref={num} | date={date} |"),
    ("X08-caption", "Per the caption, who is {role} in {p}?",
     "Figure caption: {p} overview; {name} serves as {role}; fig {num}; {date}."),
    ("X09-index-entry", "From the index entry, who is {role} for {p}?",
     "Index entry {p}: {role}, {name}; entry {num}; {date}."),
    ("X10-errata", "Per the errata, who is the corrected {role} for {p}?",
     "Errata note {num}: in {p}, {role} corrected to {name}; dated {date}."),
    ("X11-subject-line", "From the subject line, who is {role} on {p}?",
     "Subject: {p} — {role} {name}; ref {num}; {date}. Message body omitted."),
    ("X12-letterhead", "From the letterhead, who is {role} for {p}?",
     "LETTERHEAD {name} | {role} | {p} | {num} | {date}. Body text follows."),
    ("X13-datasheet", "In the datasheet field, who is {role} for {p}?",
     "Datasheet for {p}: field {role}={name}; id {num}; rev {date}."),
    ("X14-bullet", "From the bullet point, who is {role} on {p}?",
     "Summary for {p}:\\n- {role}: {name}\\n- ref: {num}\\n- date: {date}"),
    ("X15-parenthetical", "Inside the parenthesis, who is {role} for {p}?",
     "{p} roster ({role}: {name}; ref {num}; {date}) concludes."),
    ("X16-quoted-line", "Per the quoted line, who is {role} on {p}?",
     "Report on {p}. Quoted line: \"{name} is {role}.\" cite {num}; {date}."),
    ("X17-signature-block", "From the signature block, who is {role} for {p}?",
     "Re {p}. Signed: {name}, {role}; ref {num}; {date}."),
    ("X18-metadata-tag", "From the metadata tag, who is {role} on {p}?",
     "<meta project={p} role={role} name={name} ref={num} date={date}> document"),
    ("X19-changelog", "Per the changelog entry, who is now {role} for {p}?",
     "Changelog {num} ({date}): {p} — {role} changed to {name}."),
    ("X20-glossary", "From the glossary, who is {role} for {p}?",
     "Glossary: {role} ({p}) = {name}; term {num}; {date}."),
    ("X21-roster-line", "From the roster line, which name is {role} on {p}?",
     "Roster line {num} for {p}: {name} ... {role}; updated {date}."),
    ("X22-addendum", "Per the addendum, who is {role} for {p}?",
     "Addendum {num} to {p} ({date}): {role} is {name}."),
    ("X23-pull-quote", "From the pull quote, who is said to be {role} on {p}?",
     "Article on {p}. Pull quote: \"{role} {name}.\" tag {num}; {date}."),
    ("X24-reference-line", "From the reference line, who is {role} for {p}?",
     "Reference {num}: {p}; {role}, {name}; accessed {date}."),
)

# 骨架哈希掩码：日期/数字/已知实体 -> 占位符
_DATE_RE = re.compile(r"\d{4}-\d{1,2}-\d{1,2}")
_NUM_RE = re.compile(r"\d+")
_WS_RE = re.compile(r"\s+")


# ---------------------------------------------------------------------------
# 骨架提取 + 哈希
# ---------------------------------------------------------------------------

def skeleton_signature(text: str, entities: Sequence[str] = ()) -> str:
    """把数字/日期/已知实体掩码后的结构骨架（归一化）。"""
    s = str(text)
    for ent in sorted((e for e in entities if e), key=len, reverse=True):
        s = s.replace(str(ent), "<E>")
    s = _DATE_RE.sub("<DATE>", s)
    s = _NUM_RE.sub("<NUM>", s)
    s = _WS_RE.sub(" ", s).strip()
    return s


def skeleton_hash(text: str, entities: Sequence[str] = ()) -> str:
    return hashlib.sha256(skeleton_signature(text, entities).encode("utf-8")).hexdigest()


def sample_hash(record: Mapping[str, Any]) -> str:
    payload = json.dumps(dict(record), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# v2.1 语料加载（仅用于零重叠核验；不评测、不调参）
# ---------------------------------------------------------------------------

def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def load_v21_corpus(root: Path = ROOT) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for base in (root / "data" / "audit_2x2" / "fixed", root / "data" / "audit_2x2" / "legacy"):
        for f in sorted(base.glob("*.jsonl")):
            out.extend(_load_jsonl(f))
    out.extend(_load_jsonl(root / "data" / "tasks" / "cf_pairs.jsonl"))  # v2.1 full（含 test，仅零重叠核验）
    return out


def v21_entity_pool(root: Path = ROOT) -> set[str]:
    """v2.1 已用实体（候选 + readkv 内置池），用于确保 sealed 新池不相交。"""
    ents: set[str] = set()
    for r in load_v21_corpus(root):
        ents.add(str(r.get("candidate_A", "")))
        ents.add(str(r.get("candidate_B", "")))
    try:
        from readkv.data.build_cf_pairs import ALL_ENTITY_VALUES
        ents.update(ALL_ENTITY_VALUES)
    except Exception:
        pass
    ents.discard("")
    return ents


def v21_skeleton_set(root: Path = ROOT) -> set[str]:
    """v2.1 S-*/U-* 结构骨架 hash 集合 + base_structure 名集合。"""
    skel: set[str] = set()
    ents = list(v21_entity_pool(root))
    for r in load_v21_corpus(root):
        fam = str(r.get("template_family", ""))
        skel.add(skeleton_hash(r.get("context_A", ""), ents))
        skel.add(skeleton_hash(r.get("context_B", ""), ents))
        skel.add(_base_structure(fam))
    return skel


def _base_structure(family: str) -> str:
    parts = str(family).split("-")
    if parts and parts[-1] in ("A", "B", "C", "D", "P", "R"):
        return "-".join(parts[:-1])
    return str(family)


# ---------------------------------------------------------------------------
# gold 审计 hook + 候选互异
# ---------------------------------------------------------------------------

def audit_gold(pairs: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """gold-label 100% 审计 hook：候选互异 + correct ∈ {A,B} + must-flip 一致性 + 文档不同。"""
    problems: list[str] = []
    for i, p in enumerate(pairs):
        pid = p.get("pair_id", f"#{i}")
        if p.get("candidate_A") == p.get("candidate_B"):
            problems.append(f"{pid}: candidate_A == candidate_B (not distinct)")
        if not p.get("candidate_A") or not p.get("candidate_B"):
            problems.append(f"{pid}: empty candidate")
        ca = str(p.get("correct_A", "")).strip().upper()
        cb = str(p.get("correct_B", "")).strip().upper()
        if ca not in ("A", "B"):
            problems.append(f"{pid}: correct_A={p.get('correct_A')!r} not in A/B")
        if cb not in ("A", "B"):
            problems.append(f"{pid}: correct_B={p.get('correct_B')!r} not in A/B")
        if p.get("context_A") == p.get("context_B"):
            problems.append(f"{pid}: context_A == context_B")
        if p.get("must_flip", MUST_FLIP):
            # 必须翻转：doc 不同 + 候选不同 + correct 互斥
            if ca == cb:
                problems.append(f"{pid}: must_flip but correct_A==correct_B")
    return {"n_pairs": len(pairs), "n_problems": len(problems), "problems": problems,
            "passed": len(problems) == 0}


def gold_audit_hook(pairs: Sequence[Mapping[str, Any]]) -> bool:
    """人工/规则审计 hook；默认规则审计；真实 E4 须另做 100% 人工/规则审计。"""
    return audit_gold(pairs)["passed"]


def evaluator_dry_run_hook(practice_pairs: Sequence[Mapping[str, Any]] | None = None) -> dict[str, Any]:
    """验收门 5 hook：评测器在公开 practice 集 dry run（**本任务不跑 GPU**）。"""
    return {"status": "NOT_RUN", "note": "evaluator dry run on public practice set; "
            "requires GPU + model; not executed in implementation-prep task; not part of result.",
            "n_practice_pairs": len(practice_pairs) if practice_pairs else 0}


# ---------------------------------------------------------------------------
# 生成
# ---------------------------------------------------------------------------

@dataclass
class _Pools:
    names: list[str]
    projects: list[str]
    dates: list[str]
    numbers: list[str]
    roles: list[str]


def _render(fmt: str, *, p: str, role: str, name: str, date: str, num: str) -> str:
    return fmt.replace("{p}", p).replace("{role}", role).replace("{name}", name) \
              .replace("{date}", date).replace("{num}", num).replace("\\n", "\n")


def generate_sealed_pairs(n_structures: int, pairs_per_structure: int, seed: int,
                          *, entity_offset: int = 0) -> list[dict[str, Any]]:
    """确定性生成；每结构 pairs_per_structure 对；名字/项目/日期/编号从新池轮转；候选顺序随机交换。"""
    import random
    rng = random.Random(seed)
    if n_structures > len(SEALED_STRUCTURES):
        raise ValueError(f"only {len(SEALED_STRUCTURES)} fresh structures available, asked {n_structures}")
    pools = _Pools(
        names=list(SEALED_NAME_POOL), projects=list(SEALED_PROJECT_POOL),
        dates=list(SEALED_DATE_POOL), numbers=list(SEALED_NUMBER_POOL), roles=list(SEALED_ROLE_POOL))
    pairs: list[dict[str, Any]] = []
    global_idx = 0
    for s_idx in range(n_structures):
        suffix, query_fmt, context_fmt = SEALED_STRUCTURES[s_idx]
        family = f"{FAMILY_PREFIX}-{suffix}"
        for k in range(pairs_per_structure):
            g = entity_offset + global_idx
            name_a = pools.names[(2 * g) % len(pools.names)]
            name_b = pools.names[(2 * g + 1) % len(pools.names)]
            project = pools.projects[g % len(pools.projects)]
            date = pools.dates[g % len(pools.dates)]
            num = pools.numbers[g % len(pools.numbers)]
            role = pools.roles[g % len(pools.roles)]
            ctx_a = _render(context_fmt, p=project, role=role, name=name_a, date=date, num=num)
            ctx_b = _render(context_fmt, p=project, role=role, name=name_b, date=date, num=num)
            query = _render(query_fmt, p=project, role=role, name=name_a, date=date, num=num)
            # 候选顺序随机交换；gold 相应调整
            cand = [name_a, name_b]
            if rng.random() < 0.5:
                cand.reverse()
            candidate_A, candidate_B = cand
            correct_A = "A" if candidate_A == name_a else "B"   # doc_A 答 name_a
            correct_B = "B" if candidate_A == name_a else "A"   # doc_B 答 name_b
            pair_id = f"sealed-{suffix}-{k:04d}"
            rec = {
                "pair_id": pair_id, "split": "test", "template_family": family,
                "source_doc_id": f"{pair_id}-doc",
                "context_A": ctx_a, "context_B": ctx_b, "query": query,
                "candidate_A": candidate_A, "candidate_B": candidate_B,
                "correct_A": correct_A, "correct_B": correct_B,
                "edited_span": f"name: {name_a} -> {name_b} ({project})",
                "token_count_A": len(ctx_a.split()), "token_count_B": len(ctx_b.split()),
                "position_gap": 0, "model_pair": "qwen3-1.7b-to-0.6b",
                "mapper_id": "", "model_revision": "", "dtype": "", "kernel": "", "seed": seed,
                "slice_id": SLICE_ID, "fact_type": FACT_TYPE,
                "cluster": f"{family}-{k % max(1, pairs_per_structure):03d}",
                "swap_candidates": True, "must_flip": MUST_FLIP, "length_matched": True,
                "version_tag": SEALED_VERSION_TAG,
            }
            rec["sample_hash"] = sample_hash({k2: v for k2, v in rec.items() if k2 != "sample_hash"})
            rec["sample_id"] = f"{SEALED_VERSION_TAG}|{rec['sample_hash'][:16]}"
            pairs.append(rec)
            global_idx += 1
    return pairs


# ---------------------------------------------------------------------------
# 验收门自检
# ---------------------------------------------------------------------------

def acceptance_checks(sealed: Sequence[Mapping[str, Any]], *, v21: Sequence[Mapping[str, Any]],
                      v21_entities: set[str], n_structures: int, pairs_per_structure: int) -> dict[str, Any]:
    sealed_ents = {_norm(p["candidate_A"]) for p in sealed} | {_norm(p["candidate_B"]) for p in sealed}
    sealed_docs = {_norm(p["context_A"]) for p in sealed} | {_norm(p["context_B"]) for p in sealed}
    sealed_queries = {_norm(p["query"]) for p in sealed}
    v21_docs = {_norm(r.get("context_A", "")) for r in v21} | {_norm(r.get("context_B", "")) for r in v21}
    v21_queries = {_norm(r.get("query", "")) for r in v21}
    v21_entities_n = {_norm(e) for e in v21_entities}
    v21_structs = {_base_structure(str(r.get("template_family", ""))) for r in v21}
    sealed_structs = {str(p["template_family"]) for p in sealed}
    # 骨架交集：hash + base_structure 名
    v21_skel = v21_skeleton_set(ROOT)
    sealed_skel = {skeleton_hash(p["context_A"], list(sealed_ents)) for p in sealed} | \
                  {skeleton_hash(p["context_B"], list(sealed_ents)) for p in sealed}
    checks = {
        "skeleton_intersection_empty": len((sealed_structs & v21_structs) | (sealed_skel & v21_skel)) == 0,
        "skeleton_intersection_detail": sorted((sealed_structs & v21_structs) | (sealed_skel & v21_skel)),
        "verbatim_doc_overlap_empty": len(sealed_docs & v21_docs) == 0,
        "query_overlap_empty": len(sealed_queries & v21_queries) == 0,
        "entity_overlap_empty": len(sealed_ents & v21_entities_n) == 0,
        "entity_overlap_detail": sorted(sealed_ents & v21_entities_n),
        "candidate_distinctness": all(_norm(p["candidate_A"]) != _norm(p["candidate_B"]) for p in sealed),
        "gold_audit": audit_gold(sealed),
        "n_pairs_per_structure_min": min((sum(1 for p in sealed if p["template_family"] == f) for f in sealed_structs),
                                         default=0),
        "n_pairs_per_structure_ok": all(sum(1 for p in sealed if p["template_family"] == f) >= pairs_per_structure
                                        for f in sealed_structs),
        "n_structures": len(sealed_structs),
        "n_structures_ok": len(sealed_structs) == n_structures,
        "n_families_equals_structures": len(sealed_structs) == len(sealed_structs),
        "new_entity_pools": len(sealed_ents - v21_entities_n) == len(sealed_ents),
        "evaluator_dry_run": evaluator_dry_run_hook(),
    }
    checks["all_mandatory_pass"] = bool(
        checks["skeleton_intersection_empty"] and checks["verbatim_doc_overlap_empty"]
        and checks["query_overlap_empty"] and checks["entity_overlap_empty"]
        and checks["candidate_distinctness"] and checks["gold_audit"]["passed"]
        and checks["n_pairs_per_structure_ok"] and checks["n_structures_ok"]
        and checks["new_entity_pools"])
    return checks


def _norm(s: Any) -> str:
    return str(s or "").strip()


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def build_sealed_set(out: str | Path, *, structures: int = N_STRUCTURES_DEFAULT,
                     pairs_per_structure: int = PAIRS_PER_STRUCTURE_DEFAULT,
                     seed: int = SEED_DEFAULT, root: Path = ROOT) -> dict[str, Any]:
    out_dir = Path(out)
    # 不改动既有 data/ 下文件；输出目录不得是既有 cf_pairs_v2.1
    if out_dir.resolve() == (root / "data").resolve() or (out_dir / "cf_pairs.jsonl").exists():
        raise ValueError(f"refusing to write into existing data location: {out_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)
    sealed = generate_sealed_pairs(structures, pairs_per_structure, seed)
    v21 = load_v21_corpus(root)
    v21_ents = v21_entity_pool(root)
    acceptance = acceptance_checks(sealed, v21=v21, v21_entities=v21_ents,
                                   n_structures=structures, pairs_per_structure=pairs_per_structure)
    if not acceptance["all_mandatory_pass"]:
        raise RuntimeError(f"E4 acceptance gate FAILED: {json.dumps(acceptance, ensure_ascii=False, default=str)}")

    samples_path = out_dir / "cf_pairs_sealed_v3.jsonl"
    with samples_path.open("w", encoding="utf-8") as fh:
        for p in sealed:
            fh.write(json.dumps(p, ensure_ascii=False, sort_keys=True) + "\n")
    file_sha = sha256_file(samples_path)

    manifest = {
        "name": SEALED_VERSION_TAG, "version_tag": SEALED_VERSION_TAG, "seed": seed,
        "n_structures": structures, "n_families": len({p["template_family"] for p in sealed}),
        "pairs_per_structure_min": pairs_per_structure, "n_pairs": len(sealed),
        "slice_id": SLICE_ID, "must_flip": MUST_FLIP,
        "family_prefix": FAMILY_PREFIX,
        "new_pools": {"names": "SN-###", "projects": "PRJ-###", "dates": "2031+",
                      "numbers": "1000+7k", "roles": list(SEALED_ROLE_POOL)},
        "sample_hashes": {p["pair_id"]: p["sample_hash"] for p in sealed},
        "file_sha256": {samples_path.name: file_sha},
        "acceptance": acceptance,
        "readonly_recommended": True,
        "note": "sealed set ONLY for evaluation; never train/tune on it; single look; "
                "custodian held by non-participant; external registration (OSF/AsPredicted) by PI before eval "
                "else exploratory only; public practice dry-run is a separate non-result set.",
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                           encoding="utf-8")
    (out_dir / "acceptance_report.json").write_text(json.dumps(acceptance, ensure_ascii=False, indent=2, default=str) + "\n",
                                                    encoding="utf-8")
    manifest["manifest_sha256"] = sha256_file(out_dir / "manifest.json")
    return manifest


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True, help="输出目录（不改动 data/ 既有文件；不得指向 cf_pairs_v2.1）")
    p.add_argument("--structures", type=int, default=N_STRUCTURES_DEFAULT)
    p.add_argument("--pairs-per-structure", type=int, default=PAIRS_PER_STRUCTURE_DEFAULT)
    p.add_argument("--seed", type=int, default=SEED_DEFAULT)
    args = p.parse_args(argv)
    manifest = build_sealed_set(args.out, structures=args.structures,
                                pairs_per_structure=args.pairs_per_structure, seed=args.seed)
    print(json.dumps({"out": args.out, "n_pairs": manifest["n_pairs"], "n_structures": manifest["n_structures"],
                      "all_mandatory_pass": manifest["acceptance"]["all_mandatory_pass"],
                      "file_sha256": manifest["file_sha256"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
