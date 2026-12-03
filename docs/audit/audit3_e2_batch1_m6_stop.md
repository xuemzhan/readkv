# E2 第一批结果与 M6 STOP 门（交 PI 裁决，2026-12-03）

> lab-lead 整理；数字来自 `reports/runs/audit3_*` 冻结产物（engineer 从 scores.jsonl 重算，
> 族级 bootstrap 95%/10k、逐 seed 不 pool、exploratory=true，8 族<24）。
> 本文件**不做科学裁决**；M6 STOP 按冻结规则已机械执行，是否解除交 PI。

## 1. 已完成格

| 组 | control / mapper | seed0 dual | seed1 dual | seed2 dual | 备注 |
|---|---|---|---|---|---|
| M0 | none / affine | 0.4167 | 0.4167 | 0.4000 | 真实 1.7B→0.6B，重跑不复用 A11；L +40.0/+48.3/+40.0pp；R²≈0.83 |
| M5 | shuffled_target / affine | 0.2167 | 0.2500 | 0.2333 | **STOP 门 PASS**（均<0.30）；target_mode=row_shuffle；R²≈0.02 |
| M6 | layer_perm / affine | 0.2167 | **0.3000** | 0.2333 | **seed1 命中 STOP 门**（≥0.30）；L≈+56.7…+60.0pp；R² med≈0.73 |

A11 归档仅引用对照（dual 0.667/0.650/0.617、L +0.400/+0.617/+0.400pp），不重算、不 pool、不混算（D12）。

## 2. M6 STOP 门（冻结规则）

- 冻结 prereg E2：`M6_high: dual ≥0.30 → layer-map implementation defect; audit with E1`；
  stop_rules：`M5 or M6 not at floor → stop and audit the pipeline`。
- 实测 **audit3_M6_s1 Joint dual = 0.300000 = 18/60**，恰好命中 `≥0.30`（边界值，非 `>0.30`）。
  族级 bootstrap CI [0.105, 0.534] 跨 0（不改变门槛的机械触发）；s0=0.2167、s2=0.2333 均 <0.30。
- engineer 已机械执行：停 M1 分支（未启动）、查无残留进程、**未自行修复/放宽**、报告 PI。
- lab-lead 独立核实 M6_s1 config：`control=layer_perm`、`mapper=affine_per_head`、`lam_effective=1e-3`、
  seed=1、真实迁移 1.7B→0.6B、train/val sha256 对齐、protocol 4.0-draft、zero_re_prefill=true；
  layer_perm 向量已落 config。配置无误，dual=0.3000 是真实结果。

## 3. 关键事实与张力（只列事实）

1. M6 s1 的 dual=0.3000 是**边界值且只有 1/3 seed 命中**；另两个 seed（0.2167/0.2333）与 M5 的
   shuffled_target 负控量级相当（都属"远低于 M0 的 0.40–0.42"）。
2. M6 用 layer_perm（层错配），M5 用 shuffled_target（内容错配），M0 无控制——M6 s1 处于 M5/M6
   其余格的量级，只是恰好达到 0.30 阈值。
3. 这与 E1 的 C2 中间态（dual 0.32–0.45 > 0.30 但被 D12 判为分解约束成立）在"阈值边界如何判读"
   上类似；但本次是冻结 STOP 规则明确覆盖的情形，lab-lead 无权自行解除。

## 4. 待 PI 裁决
1. 是否严格执行 STOP（停 M1、审计 layer_perm 实现与 E1 联查后再决定）；
2. 或认定 s1=0.3000 为边界/单 seed 现象（CI 跨 0、另两 seed<0.30），**解除 STOP**、授权继续 M1（与
   D12 对 C2 的处理保持一致），并把"M6 s1 边界命中"如实披露；
3. M2/M3/M4 是否继续（本批未含）。

## 5. 执行边界
未改任何冻结判据/seed/λ/阈值/样本；未判分支、未写论文、未升格贡献；M6 STOP 已按规则执行，
是否解除由 PI 决定；所有数字从 scores.jsonl 重算、无手改、无 mock。
