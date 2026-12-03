"""Export audit3 GPU experiment runs to reports/data/gpu_experiments/audit3_v1/.

Read-only source: reports/runs/audit3_*
Output: reports/data/gpu_experiments/audit3_v1/{raw,processed,README.md,file_inventory.json}
"""
import csv
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(r"E:\Workspace\readkv")
RUNS = ROOT / "reports" / "runs"
OUT = ROOT / "reports" / "data" / "gpu_experiments" / "audit3_v1"
RAW = OUT / "raw"
PROC = OUT / "processed"

COPY_FILES = ("config.json", "manifest.json", "scores.jsonl",
              "metrics.json", "mapper_state.json", "ecf_ledger.jsonl")


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def read_jsonl_lines(p):
    lines = []
    with open(p, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                lines.append(line)
    return lines


def classify_group(run_id):
    if run_id.startswith("audit3_C"):
        return "E1"
    elif run_id.startswith("audit3_M"):
        return "E2"
    elif run_id.startswith("audit3_K1"):
        return "E3"
    elif run_id.startswith("audit3_E5"):
        return "E5"
    return "UNKNOWN"


def main():
    # Step 1: Enumerate all audit3_* dirs
    all_dirs = sorted([d for d in RUNS.iterdir()
                       if d.is_dir() and d.name.startswith("audit3_")])
    run_ids = [d.name for d in all_dirs]

    groups = {"E1": [], "E2": [], "E3": [], "E5": []}
    for rid in run_ids:
        g = classify_group(rid)
        if g in groups:
            groups[g].append(rid)
        else:
            groups.setdefault(g, []).append(rid)

    counts = {g: len(v) for g, v in groups.items()}
    print(f"[1] Enumeration: E1={counts['E1']}, E2={counts['E2']}, "
          f"E3-K1={counts['E3']}, E5={counts['E5']}, total={sum(counts.values())}")

    # Create output dirs
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)

    # Step 2: Copy raw files
    inventory = []
    sha_ok = 0
    sha_total = 0
    sha_mismatches = []

    for rid in run_ids:
        src_dir = RUNS / rid
        dst_dir = RAW / rid
        dst_dir.mkdir(parents=True, exist_ok=True)
        for fname in COPY_FILES:
            src = src_dir / fname
            if not src.exists():
                continue
            dst = dst_dir / fname
            shutil.copyfile(src, dst)
            size = src.stat().st_size
            s_sha = sha256_file(src)
            d_sha = sha256_file(dst)
            sha_total += 1
            if s_sha == d_sha:
                sha_ok += 1
            else:
                sha_mismatches.append({"run_id": rid, "file": fname,
                                       "src_sha": s_sha, "dst_sha": d_sha})
            inventory.append({
                "relative_path": f"raw/{rid}/{fname}",
                "size_bytes": size,
                "sha256": d_sha,
            })

    print(f"[2] Raw copy: {len(inventory)} files, sha256 match={sha_ok}/{sha_total}")

    # Step 3: file_inventory.json
    inv_out = {
        "schema_version": "audit3_v1",
        "generated_on": "2026-12-03",
        "total_files": len(inventory),
        "sha256_verified": sha_ok == sha_total,
        "files": inventory,
    }
    with open(OUT / "file_inventory.json", "w", encoding="utf-8") as f:
        json.dump(inv_out, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # Step 4: runs_summary.csv
    summary_rows = []
    for rid in run_ids:
        src_dir = RUNS / rid
        cfg = read_json(src_dir / "config.json")
        ec = cfg.get("experiment_config", {})
        mpath = src_dir / "metrics.json"
        metrics = read_json(mpath) if mpath.exists() else {}

        group = classify_group(rid)
        method = ec.get("mapper") or metrics.get("mapper") or ""
        seed = cfg.get("seed", metrics.get("seed", ""))
        lam = metrics.get("lam", ec.get("lam_effective", ""))
        lam_requested = ec.get("lam_requested", "")
        n_scores = metrics.get("n_scores", "")
        zero_re = cfg.get("zero_re_prefill", metrics.get("zero_re_prefill", ""))
        data_sha = ec.get("train_sha256", "")
        git_hash = cfg.get("git_hash", "")
        control = ec.get("control", "")
        stage = ec.get("stage", "")

        summary_rows.append({
            "run_id": rid,
            "group": group,
            "method": method,
            "seed": seed,
            "lam": lam,
            "lam_requested": lam_requested,
            "n_scores": n_scores,
            "zero_re_prefill": zero_re,
            "data_sha256": data_sha,
            "git_hash": git_hash,
            "control": control,
            "stage": stage,
        })

    sum_fields = list(summary_rows[0].keys())
    with open(PROC / "runs_summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=sum_fields)
        w.writeheader()
        for r in summary_rows:
            w.writerow(r)

    print(f"[4] runs_summary.csv: {len(summary_rows)} rows")

    # Step 5: scores_tidy.jsonl
    tidy_rows = []
    tidy_line_count = 0
    for rid in run_ids:
        src_dir = RUNS / rid
        group = classify_group(rid)
        spath = src_dir / "scores.jsonl"
        if not spath.exists():
            continue
        for line in read_jsonl_lines(spath):
            rec = json.loads(line)
            out = dict(rec)
            out["run_id"] = rid
            out["group"] = group
            tidy_rows.append(out)
            tidy_line_count += 1

    with open(PROC / "scores_tidy.jsonl", "w", encoding="utf-8") as f:
        for rec in tidy_rows:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # Verify line counts match source
    source_total = 0
    per_run_src_lines = {}
    for rid in run_ids:
        spath = RUNS / rid / "scores.jsonl"
        if spath.exists():
            n = len(read_jsonl_lines(spath))
            per_run_src_lines[rid] = n
            source_total += n

    print(f"[5] scores_tidy.jsonl: {tidy_line_count} rows "
          f"(source total={source_total}, match={tidy_line_count == source_total})")

    # Step 6: README.md
    unknown_groups = {g: v for g, v in groups.items() if g not in ("E1","E2","E3","E5")}

    readme = f"""# audit3_v1 — GPU 实验只读导出数据集

**生成日期**: 2026-12-03
**生成脚本**: `scripts/audit3_export.py`（本文件由低价模型产出，**待复核**）
**来源**: `reports/runs/audit3_*`（只读，未做任何修改）

## 目录结构

```
audit3_v1/
├── README.md
├── file_inventory.json          # 每个 raw 文件的相对路径、字节数、sha256
├── raw/
│   └── <run_id>/
│       ├── config.json
│       ├── manifest.json
│       ├── scores.jsonl
│       ├── metrics.json          （若存在）
│       └── mapper_state.json     （若存在；K1 无此文件）
└── processed/
    ├── runs_summary.csv          # 每 run 一行，字段转抄自 config/manifest/metrics
    └── scores_tidy.jsonl         # 逐条复制 scores.jsonl 全部原字段 + run_id + group
```

## 字段来源

| 字段 | 来源 |
|------|------|
| run_id | config.json `run_id`（目录名） |
| group | 按目录名前缀归类：C→E1, M→E2, K1→E3, E5→E5 |
| method | config.json `experiment_config.mapper`，缺失则 metrics.json `mapper` |
| seed | config.json `seed` |
| lam | metrics.json `lam`；`lam_requested` 来自 config.json `experiment_config.lam_requested` |
| n_scores | metrics.json `n_scores` |
| zero_re_prefill | config.json `zero_re_prefill` |
| data_sha256 | config.json `experiment_config.train_sha256` |
| git_hash | config.json `git_hash` |
| control | config.json `experiment_config.control` |
| stage | config.json `experiment_config.stage` |
| scores_tidy 各字段 | 逐条复制自 `scores.jsonl`，仅追加 `run_id` 与 `group` |

## 排除项

- **E4**：未运行，无任何 run 目录，不纳入。
- **E3-K3**：CPU 重分析，无 run 目录，不纳入。
- **`reports/_non_authoritative/`**：非权威目录，不纳入。
- **`cache/*.npz`**：可再生的 KV-cache 张量，不复制。
- **`ecf_ledger.jsonl`**：本次 55 个 run 均无此文件。
- **旧导出 `reports/data/gpu_experiments/v1/`**（2026-11-23，28 run）：不在本次范围。

## ⚠️ 注意事项

### (a) 环境偏差
本批实验运行环境为 **RTX 5090 + transformers 5.25.0**，与方案（`configs/prereg/gpu_followup_v4.0.yaml`）记载的 RTX 4090 + transformers 5.24.0 **不同**。所有 run 的 config.json 均记录了实际 `gpu_name`、`transformers`、`torch`、`cuda_version` 字段，可供追溯。

### (b) `dual_correct` 已知待核查项
`summarize_cf` 对全部记录取均值、**未按 `must_flip` 过滤**，F5 非翻转负控的记录会进入分母。详见 `reports/review/core_pick_impact_audit_2026-12-03.md`。**在核查完成前，涉及 `dual_correct` 的数字不得作为最终口径。**

### (c) 本数据集性质
本数据集**仅做转抄与整理**（byte-exact copy + 列投影），**不是统计结论**。所有数值零改动、零重算。任何统计推断须另行完成。

### (d) 本文件由低价模型产出
README.md 与导出脚本由低价模型生成并执行，标注"**待复核**"。人工 PI 或高级工程师须校验：
- 分组归类是否正确
- 字段转抄是否完整/准确
- sha256 校验是否全部通过
- 排除项是否完备

## 汇总统计

| 组 | run 数 | 预期 | 匹配 |
|----|--------|------|------|
| E1 | {counts['E1']} | 7 | {'✓' if counts['E1']==7 else '✗ MISMATCH'} |
| E2 | {counts['E2']} | 36 | {'✓' if counts['E2']==36 else '✗ MISMATCH'} |
| E3 (K1) | {counts['E3']} | 3 | {'✓' if counts['E3']==3 else '✗ MISMATCH'} |
| E5 | {counts['E5']} | 9 | {'✓' if counts['E5']==9 else '✗ MISMATCH'} |
| **合计** | **{sum(counts.values())}** | **55** | **{'✓' if sum(counts.values())==55 else '✗ MISMATCH'}** |

- **scores_tidy.jsonl 行数总和**: {tidy_line_count}
- **各 run scores.jsonl 行数总和（源）**: {source_total}
- **行数匹配**: {'✓' if tidy_line_count == source_total else '✗ MISMATCH'}
- **sha256 校验通过**: {sha_ok}/{sha_total}
- **sha256 不匹配列表**: {sha_mismatches if sha_mismatches else "无"}
- **异常**: {'无' if (not sha_mismatches and sum(counts.values())==55 and tidy_line_count==source_total) else '见上方'}
"""

    with open(OUT / "README.md", "w", encoding="utf-8") as f:
        f.write(readme)

    print(f"[6] README.md written.")
    print(f"\n=== DONE ===")
    print(f"Groups: E1={counts['E1']}, E2={counts['E2']}, E3={counts['E3']}, E5={counts['E5']}")
    print(f"Total runs: {sum(counts.values())}")
    print(f"scores_tidy lines: {tidy_line_count}")
    print(f"sha256: {sha_ok}/{sha_total}")
    if sha_mismatches:
        print(f"MISMATCHES: {sha_mismatches}")
    if unknown_groups:
        print(f"Unknown groups: {unknown_groups}")


if __name__ == "__main__":
    main()
