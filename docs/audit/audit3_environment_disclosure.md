# audit3 GPU 波次环境偏差披露（事实记录，lab-lead，2026-12-03）

> 性质：事实记录，不做裁决。披露口径是否写入论文由 PI 确认（见 `audit3_pi_decision_pack_2026-12-03.md` §5、§7 第 6 项）。

## 1. 文档记载 vs 实际运行

| 项 | 方案/文档记载 | 实际运行（已核实） | 核实来源 |
|---|---|---|---|
| GPU | RTX 4090 24GB | **NVIDIA GeForce RTX 5090** | `reports/runs/audit3_M2_s0/config.json`（`gpu_name`） |
| transformers | 5.24.0 | **5.25.0** | 同上（`transformers`） |
| torch | — | 2.15.0+cu132 | 同上（`torch`） |
| CUDA | — | 13.2 | 同上（`cuda_version`） |
| 驱动 | — | 580.142 | 同上（`cuda_driver`） |

## 2. 其他已记录的操作偏差

- Qwen3-0.6B 通过 hf-mirror 下载，落到 modelscope 路径（见 `audit3_orchestration_status.md` §3）。
- 为使 git 指纹可落盘，创建了一个 initial commit（同上）。
- 上述偏差发生在 G1 smoke 之后，smoke 已通过技术门，未影响正式 run 的 zero_re_prefill、cache identity 与 K/V 形状检查（见 `audit3_orchestration_status.md` §3 G1 记录）。

## 3. 版本规则（来源：`docs/audit/GPU_experiment_plan_audit2.md` §3.1）

- 版本不同须先过技术门；**不跨版本混算**。
- E2 的 M0 复用归档 A11 前须核验指纹，指纹不符则重跑、不混算。
- **注意**：G6 六项中的 M0 来源问题（A11 与 audit3_M0 并列）即与此规则相关，尚未裁定。

## 4. 待 PI 确认

- 上述偏差写入论文 Methods/Reproducibility 段的具体措辞。
- 是否需要对 A11 与 audit3 之间的版本差异做单独披露（见 G6 项 2）。
