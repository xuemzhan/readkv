# audit3_v1 — GPU 实验只读导出数据集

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
| E1 | 7 | 7 | ✓ |
| E2 | 36 | 36 | ✓ |
| E3 (K1) | 3 | 3 | ✓ |
| E5 | 9 | 9 | ✓ |
| **合计** | **55** | **55** | **✓** |

- **scores_tidy.jsonl 行数总和**: 6600
- **各 run scores.jsonl 行数总和（源）**: 6600
- **行数匹配**: ✓
- **sha256 校验通过**: 272/272
- **sha256 不匹配列表**: 无
- **异常**: 无
