# audit3 图表草稿（DRAFT — 待 G6 与 dual 分母核查）

> 状态：**部分完成，不可用于论文**。由 lab-lead 本人手工整理（无 shell/Python 执行环境），数字逐项转抄自 `reports/audit3_reanalysis.json`，未从 `scores.jsonl` 独立重算。

## 产物

| 文件 | 内容 |
|---|---|
| `tables/T_partial_from_reanalysis.csv` | E1 全部 7 格；E2 中 M0 来源（A11）、M1、M2、M3 部分 λ 格的 joint dual / self / E_CF / L（逐 seed） |
| `fig_E1_controls_DRAFT.svg` | E1 控制组 joint dual 对照（C1、C2 p0–p2、C3 p0–p2），标注 self 锚点 |

## 数字口径与披露

- 字段含义：`self_dual`、`joint_dual` 为 point 估计；`E_CF` 为原始单位；`L_self_minus_joint_pp` 为 self − joint（百分点）。
- 所有格：`n_pairs=60`，`n_template_families=8`，均为 `exploratory=true`（族数 < 24）。
- 逐 seed 报告，未跨 seed 平均。
- 族簇 CI 未列入本草稿（已在源 JSON 中，需下一轮补充）。

## 未完成项（不得据此写作）

1. **M0**：仅列出 G6 项 2 的来源 A11；`audit3_M0_s0/1/2` 未列入。
2. **M3 λ=1e-3** 基线缺格（G6 项 3）；M3 λ=1 seed1 仅读取 joint dual。
3. **M4**（n=30/60）、**M5**（shuffled_target）、**M6**（layer_perm）未列入。
4. **E5** V0–V4、**K1** 三格未列入。
5. **E4** 未运行，不出现。

## 待核查（与 G6 台账一致）

- G6 六项未决不一致（`docs/audit/audit3_orchestration_status.md` §3）：K1 口径；M0 来源；M3 λ=1e-3 缺格；K3/K4 与 E5 V3/V4 无产物；E5 `n_train_families_actual`；E4 未运行。**未择一。**
- `dual_correct` 分母：`summarize_cf` 对全部记录取均值、未按 `must_flip` 过滤（`src/readkv/evaluate/counterfactual.py` 第 223–226 行）。F5 负控记录若进入分母，dual 数字会偏高。待核查，见 `reports/review/core_pick_impact_audit_2026-12-03.md`（该审计只抽样验证、未覆盖此分母）。
- 图与表中的 dual 数字在上述核查完成前不得作为最终口径。
