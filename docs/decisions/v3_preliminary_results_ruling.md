# v3.0 GPU 补充实验：初步结果裁决

> 裁决人：真实 PI。日期：2026-11-27。
> 依据：真实 PI 对 `reports/review/retro_2026-11-26/FINAL_PI_SYNTHESIS.md` 的决策 1（`docs/decisions/pi_directive_2026-11-27.md`）；统计线审计 `reports/review/retro_2026-11-26/stats_process_consistency_retro.md`。
> 本裁决只定性与标注，不改 `configs/prereg/**`、不改 `reports/runs/**`、不回写论文旧版本正文。

## 1. 裁决

**v3.0 GPU 补充实验（4B→1.7B、300 对 held-out、13 个正式格）保留于 canonical arXiv 稿，但定性为「初步结果（preliminary results）」。**

- 不追认为完整授权的正式实验：协议 G1 门控未记录为已放行；其引用的 `docs/decisions/gpu_v3_scope_ruling.md` 在仓库中不存在；run 的 `git_hash` 为 `no-git`、`protocol_version` 为 `2.0`（与 v3.0 判据不符），provenance 不完整。
- 不作为主证据：不与合成验证集主表并列为结论性支持；不得据此恢复贡献(1)(2)、不得声称方法改善或跨模型泛化。
- 不撤出稿件：如实报告，但每一处出现均带「preliminary / 非主证据 / 门控未完成」限定。

## 2. 论文侧已落实的标注

canonical 稿 `papers/readkv_v2_arxiv/main.tex` 中：
- 摘要、贡献(5)、RQ5、Data and Audit 残余边界、Results 数字来源段、`sec:v3gpu` 段首、Conclusion、Data Availability 均已加入 preliminary / 非主证据 / G1 未放行 / 无独立授权文件的限定；
- `sec:v3gpu` 的 13 格数值与表格保留，仅改变定性；
- 引用的判据路径由不存在的 `configs/prereg/gpu_followup_v3.0.yaml` 更正为实际存在的 `papers/readkv_v2_arxiv/supplement/v3_gpu/gpu_followup_v3.0.yaml`。

## 3. 残余边界（不得删除）

- 全部区间保持 exploratory（held-out 16 族、验证集 8 族，均 < 24）。
- held-out split 不是封存独立复现；额外模型对仅一个案例。
- 单缺陷干预屏幕未识别单一原因；外部方法复现门未通过。
- `real=0`、封存 test 全程未评测、主终点（CF vs kd）未评估的结论不变。

## 4. 后续（非本裁决授权）

若将来要把 v3.0 升格为正式证据，须由真实 PI 重新裁决并：把判据复制进 `configs/prereg/`、补写授权文件、如实补记 G1 放行时点、补真实 commit 与代码哈希、把 run 迁入 `reports/runs/` 并登记 index、重跑一致性/bootstrap。**在重新裁决前，v3.0 只能是初步结果。**

**签署：真实 PI（2026-11-27，经 `pi_directive_2026-11-27.md` 决策 1 授权记录）**
