# E1 结果裁决材料（交 PI 综合判定，2026-12-02）

> lab-lead 整理；所有数字来自 `reports/runs/audit3_*` 冻结产物（`scores.jsonl` 经
> `scripts.audit3_analysis.cell_metrics` 重算，不手改）；lab-lead 独立核实了 config/metrics
> 的关键字段（π、R²、λ、params、technical_gate）。本文件**不做科学裁决、不判分支**，只呈现事实与待决问题。

## 1. 实验设置（机理控制，不进主表）
teacher=student=Qwen3-0.6B；bf16/sdpa；strict zero_re_prefill；seed 0；
固定 train 120 / val 60（`data/audit_2x2/fixed/`，sha256 对齐）；8 族（<24 → exploratory=true）；
环境 RTX 5090 32GB / torch 2.15.0+cu132 / transformers 5.25.0（已在报告如实披露）。
7 格产物齐全（config/metrics/scores/manifest + mapper_state），§3.2 39 字段完整，manifest 校验通过。

## 2. 全 7 格结果表（重算）

| cell | control / mapper | Joint dual | Self dual | max\|E_CF\| | R²min(逐层) | R²med | params | 条件数 |
|---|---|---|---|---|---|---|---|---|
| C1_s0 | none / affine | 0.8333 | 0.8167 | 0.250 | 0.99999998 | 1.000 | 7,397,376 | max 423（无>1e8） |
| C2_p0_s0 | head_perm / affine | 0.4500 | 0.8167 | 21.488 | 0.772 | 0.853 | 7,397,376 | fitted max ~1.5e9（47>1e8） |
| C2_p1_s0 | head_perm / affine | 0.3500 | 0.8167 | 18.453 | 0.763 | 0.852 | 7,397,376 | — |
| C2_p2_s0 | head_perm / affine | 0.3167 | 0.8167 | 18.984 | 0.757 | 0.852 | 7,397,376 | — |
| C3_p0_s0 | head_perm / linear_fw | 0.8333 | 0.8167 | 0.250 | 0.9999986 | 1.000 | 58,777,600 | fullwidth 1e8–9.8e13（56/56>1e8，SVD 回退） |
| C3_p1_s0 | head_perm / linear_fw | 0.8333 | 0.8167 | 0.250 | 0.9999986 | 1.000 | 58,777,600 | 同上 |
| C3_p2_s0 | head_perm / linear_fw | 0.8333 | 0.8167 | 0.250 | 0.9999986 | 1.000 | 58,777,600 | 同上 |

## 3. 判据对照（机械，非裁决）

- **C1 判据**（Joint dual ≥ Self−0.03 且逐层 R²≥0.98 且 max|E_CF|≤0.5）：0.8333≥0.7867 ✓、0.99999998≥0.98 ✓、0.25≤0.5 ✓ → **PASS**。STOP 门清除。
- **C2 判据**（Joint dual ≤0.30 地板）：0.45/0.35/0.3167 → **三格均未达地板**。未恢复到 C1 水平（0.8333），也非随机地板。
- **C3 判据**（逐层 R²≥0.95 且 Joint dual≥0.55）：逐层 R²≈1.0、dual 0.8333 → **三格均 PASS**。

## 4. 关键事实与张力（只列事实）

1. **头置换确已注入**：C3 与 C2 用**同一组 derangement**（p0 π=[6,2,7,4,5,1,0,3]，无不动点、K/V 同换、全层同换、teacher-only、train+eval 同换、student 不动、π 落 config）。C3 在该置换下完全恢复到 C1 水平（dual 0.8333、R²≈1.0、max|E_CF|=0.25），证明全宽线性能表达该置换，也反证"置换未真正注入"的假设不成立。
2. **per-head vs 全宽的差异**：同一置换下，per-head affine 只部分恢复（dual 0.32–0.45、max|E_CF| 18–21、R² 0.76–0.85），全宽线性完全恢复。这正是方案 E1 想区分的"分解方式"信号，但 C2 的**数值地板 0.30 未被严格满足**。
3. **R² 口径歧义**（需 PI 确认）：采用"逐层逐通道 R² 的最小值"（方案 §4 字面为逐层 R²）。若改按"逐输出维 R²"（`min_r2_per_output_dim`），C1=0.260、C3=0.584，将低于 0.98/0.95 → C1/C3 会 FAIL。原始两种口径数值均在 `metrics.reconstruction_r2`。
4. **数值病态**：linear_fw 的 XᵀX 条件数全部 >1e8（1e8–9.8e13），脚本按方案自动 SVD/对偶回退（solver 已记录），R² 仍≈1.0；未改 dtype、未与主结果混算。affine_per_head 不记录 cond，补算 C2 fitted-matrix cond 偏高、C1 很低。
5. 全部 exploratory（8 族<24）；E1 为机理控制，不作论文结论；无 seed 1/2（E1 按方案只用 seed 0）。

## 5. 待 PI 裁决
1. C2 中间态（0.32–0.45，未达 0.30 地板也未恢复到 C1 水平）如何判读；是否认定"头置换注入有效、per-head 部分恢复"，从而 C2 不作废。
2. C3 完全恢复是否足以支撑"分解约束（分支 B 方向）"的叙事，还是仍需 E2 的 M1 全宽结果才能定。
3. R² 口径用"逐层"还是"逐输出维"（影响 C1/C3 判定）。
4. 是否授权进入 E2 映射器族消融（M0–M6）。
5. 分支 A–G 的判定与论文措辞（属贡献表述门槛，PI + 审稿人签off）。
