# DRAFT — 待 G6 与 dual 分母核查

> **状态**：草稿。数字仅从 `scores_tidy.jsonl` 重算，不手抄、不估计。
> **未决项**：见 G6 六项（docs/audit/audit3_orchestration_status.md §3），均未解决，不得写入论文。

## 来源

- 数据：`reports/data/gpu_experiments/audit3_v1/processed/scores_tidy.jsonl`（6600 行）
- 元数据：`reports/data/gpu_experiments/audit3_v1/processed/runs_summary.csv`（55 runs）
- 重算脚本：`reports/figures/audit3_draft/tables/_analyze.py`

## dual_correct 两种口径

- **口径 a**（全部记录）：`dual_correct` 在所有记录上计算比率
- **口径 b**（排除 must_flip=False）：排除 `correct_A == correct_B`（即 F5 负控对 `A/B`）的记录后计算

## 表清单

| 表 | 内容 | 行数 |
|---|---|---|
| T1_E1 | C1/C2/C3 per seed | 7 |
| T2_E2 | M0-M6 per seed | 42 |
| T3_E5 | V0-V4 per seed | 15 |
| T4_K1 | K1 三格+两口径 | 3 |

## 待核查项（G6 六项未决不一致）

1. **K1 口径**：脚本 `_kd_arm` 把 self 行也纳入 kd 组 → dual 0.492/0.575/0.500（n=120）；仅 kd_wrong_doc 臂 → 0.167/0.250/0.200（n=60）。本表列出两口径（calA=含self, calB=不含self）供 PI 裁定。
2. **M0 来源**：分析脚本 M0 复用 audit_2x2_A11（dual 0.417/0.283/0.383），而本轮 audit3_M0（dual 从 jsonl 重算）并列。本表只从 audit3 jsonl 重算。
3. **M3 λ=1e-3 缺格**：统一表 λ=1e-3 三 seed 为 null（M0 属另一来源），本表标 NA。
4. **K3/K4、E5 V3/V4**：无产物输入，全部 null/待注册。
5. **E5 口径**：`n_train_families_actual=null`，drop 计数原样带出。本表标注 sample_insufficient。
6. **E4**：占位待注册，未运行。本表不出现 E4。

## 聚类口径

- 聚类变量：`template_family`（16 族）
- exploratory 标签保留（E1 全 7 格 exploratory=true，因 8 族<24）

## R²

R² 不在 `scores_tidy.jsonl` 中，T1 表 R² 列标 NA。需从 run config JSON 获取（不在本表输入范围内）。

## 约束遵守

- 不改 `configs/prereg/*`
- 不改 `docs/protocol.md`
- 不跑 GPU 或训练
- seed 逐个列出，不跨 seed 平均
- E4 不出现在任何表中
