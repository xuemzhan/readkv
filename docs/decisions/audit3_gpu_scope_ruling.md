# audit3 GPU 实验范围裁决（2026-12-02）

> 来源：真实 PI 对 lab-lead 门控提问的书面批复（本轮对话）。本文件只记录裁决与执行边界，
> 不替代 `configs/prereg/gpu_followup_v4.0.yaml` 的冻结，也不回写任何已签文件正文。

## 1. PI 裁决

| 项 | 裁决 |
|---|---|
| E1 管线正/负控制 | **批准** |
| E2 映射器族消融 | **批准** |
| E3 kd 内容 vs 模板（K1/K3/K4，K2 仅复用 CPU 重分析） | **批准** |
| E5 校准侧去泄漏重拟合 | **批准** |
| E4 密封评测集 / 外部注册（OSF/AsPredicted） | **本次不做**：不新建密封语料、不做外部注册、不产生 confirmatory 主张 |

范围即 `docs/audit/GPU_experiment_plan_audit2.md` 中 E1–E5 减去 E4；按 §5 运行矩阵即
G1（E1）、G2（E2）、G3（E3）、G4（E5）、G6（CPU 分析/论文改写），**G5（E4）整段跳过**。
本裁决不构成 P2/P3/P4 重启，也不恢复任何已撤回贡献；产出只能回答机制/族问题，不包装成方法增益。

**PI 直接确认（2026-12-02）**：真实 PI 在本轮对话中明确指示"你直接确认就好"，据此确认
`configs/prereg/gpu_followup_v4.0.yaml` 按本裁决冻结、判据逐字不变、`decision_ref` 指向本文件；
该冻结的状态字段写入由具备 `configs/prereg/**` 写权限的 PI 角色机械执行，lab-lead 只记录确认事实。
后续运行以 v4.0 草案中已写定的判据为准，不得因确认动作而事后增删 seed / λ / 阈值 / 样本。

## 2. 冻结前置（未闭合前不得启动任何 GPU run）

1. **prereg 冻结**：`configs/prereg/gpu_followup_v4.0.yaml` 当前 `status=proposed-draft`、
   `frozen: false`、`frozen_on/by: null`、`decision_ref: []`。须由 **PI 本人**（或 PI 明确授权的
   非 lab-lead/非 engineer 主体）把 status 改为 `frozen`、填 `frozen_on`/`frozen_by`，并在
   `decision_ref` 指向本文件。lab-lead 与 engineer 的文件边界均禁止写 `configs/prereg/**`，
   故此步只能由 PI 侧完成。
2. **§3.5 新入口实现 + CPU 单测通过**：`experiments/ablate_mapper_gpu.py`、
   `scripts/audit3_analysis.py`、`tests/test_ablate_mapper.py` 等（E4 专用脚本除外）。
3. **§3.4 技术门 / smoke**：新入口先跑 `_smoke`（非权威目录），输入/锚点/零重预填/显存/耗时
   全部审计通过后才跑正式矩阵；smoke 数字不得进论文。
4. **指纹**：teacher/student/tokenizer 文件 sha256、数据 manifest 哈希、代码 commit、
   CUDA/驱动/transformers 版本写入每个 run 的 `config.json`。

## 3. 执行边界（全角色共同遵守）

- 判据在看到任何新结果前已冻结于 v4.0；不得事后增删 seed、替换 λ、改阈值或样本。
- 族数 <24 的分析一律 `exploratory=true`；seed 逐个报告，不合并为单点数。
- C1 不过 → **STOP**（分支 D）：停止全部 GPU 队列，修管线并重跑 C1，暂停失败边界结论。
- M5/M6 未落地板 → **STOP** 并审计管线；OOM/版本不匹配 → 修后重过门，不换精度混算。
- 所有 seed、所有对照、失败 run、负结果全部入账；统计只从 `scores.jsonl` 重算。
- 结果按 v4.0 §3 预承诺分支（A/B/C/D/E/G）判读，不得事后择支；lab-lead 不做科学裁决，
  分支判定与论文改写仍须 PI/审稿人签off。
- 本裁决只授权"运行与产出证据"，不授权投稿、不代签贡献表述、不触碰封存 v2.1 test 做调参。
