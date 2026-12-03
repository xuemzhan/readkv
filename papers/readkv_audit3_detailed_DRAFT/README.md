# audit3 详细论文节 — DRAFT

**状态**：lab-lead 草稿，未经科学家、审稿人与 PI 审核，**不得作为投稿文本**。

## 文件

- `audit3_detailed.tex`：可并入 canonical 稿的 audit3 详细节（片段，不可单独编译）。

## 数字来源

| 节 | 来源 |
|---|---|
| E1 表 | `reports/figures/audit3_draft/tables/T1_E1.md`，并与 `reports/audit3_reanalysis.json` 核对 |
| E2 表 | `reports/figures/audit3_draft/tables/T2_E2.md`（子代理从 `scores_tidy.jsonl` 重算）；M6 seed 1 的 7 条 F5 记录已由 lab-lead 独立核实 |
| E3 表 | `reports/figures/audit3_draft/tables/T4_K1.md` |
| E5 表 | `reports/figures/audit3_draft/tables/T3_E5.md`；V0 与 A00 的复现对照见 `reports/review/dual_denominator_sensitivity_2026-12-03.md` |

## 并入前核查状态

1. 从历史逐对分数独立复核了 T2 的 39 个有观测行。口径 a/b 下的 Self 和 Joint Dual 均与 T2 相符。T2 的 L 已统一为 Self − Joint，单位为百分点。三格 NA 保留。
2. E1 的 max$|E_{CF}|$ 列保留。C2 的平均误差不在草稿中。
3. 已核对 M1 三个 seed 的 `reports/runs/audit3_M1_s*/metrics.json`。`reconstruction_r2.median_r2` 分别为 0.983107、0.981839、0.982550。`experiments/ablate_mapper_gpu.py` 在校准缓存上计算该诊断，每个 seed 的中位数覆盖 28 层 × K/V 两通道。草稿已明确拟合样本和开发集行为分数各自的来源。
4. G6 各项保留披露。并入前仍需按 PI 要求审核草稿中的并列信息和可进入论文的范围。
5. 已完成一轮措辞审读，修正 M2 在口径 b 下仍有两颗 seed 达到 0.60、V0/A00 同口径汇总一致，以及对 E4 状态和部署性的表述。仍待科学家与审稿人审核。

## 不得出现在本节的内容

- E4 结果（未运行；注册处于 Pending approval，占位符未全部替换）。
- 任何 “机制”、“新方法”或 “贡献” 的声明（protocol §10 门槛）。
- 把 convention b 当作主结果，或删除 F5 之后的数字而不披露。
- 把子代理生成的表当作已由 lab-lead 独立重算的结果。

## 并入 canonical 稿的前提

PI 决定是否并入；并入时应替换 `main.tex` 中 “Preliminary GPU checks (non-evidence)” 一节，并同步更新 `VERSION_STATUS.md` 与摘要中的 GPU 相关表述。
