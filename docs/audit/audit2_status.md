# audit2 修改方案实施状态（2026-11-27）

本页逐条对照 `docs/audit/audit2.md`，说明哪些做了、哪些没做、为什么。数值细节见
`docs/audit/audit2_reanalysis_results.md`，产物见 `reports/audit2_reanalysis.json`。

## 阶段 0：三处推断

| 项 | 结论 | 处理 |
|---|---|---|
| 零缓存对 d_A/d_B 输入相同 | **实质成立，但不逐位**：legacy 验证集 60/60 对 `D_trans=0`；rebuilt 验证集有 8/60 对（全在 F3）因两文档 token 长度不同产生 ≤0.66 log-prob 的偏置 | 论文写“长度匹配时严格相等，否则残余 ≤0.66”，不再写“恒等于” |
| 随机对照定义 | 逐对矩匹配高斯（`moment_matched_random`，A 侧 seed 0、B 侧 seed 1），**不是打乱位置**；保留每文档一阶/二阶矩 | 论文补定义，并把它当作“仅统计量”对照而非无信息对照；1.1 实测随机对照与 Joint 同量级 |
| 逐对日志字段 | `audit_2x2_*` 有 D_self/D_trans/dual/族但**无逐文档正确率**；`audit_seq_*_b0` 与 `p1_kd_*` 有逐文档 g/预测 | 逐文档准确率只报 Self/Joint-affine/kd；三个对照标 “—”，脚注说明 |

## 阶段 1：纯重分析（全部完成）

| 项 | 状态 | 结果要点 |
|---|---|---|
| 1.1 对照行为 + 置换基线 | 完成 | Joint corr 0.38–0.56、sign 0.74–0.755，置换 p≤.036；**随机对照 corr 0.49–0.55、sign 0.64–0.81，dual 与 Joint 不可区分（seed 1 显著更差）**；kd corr 0.94 |
| 1.2 2×2 主效应分解 | 完成 | ΔL 的 55–65% 来自 Joint 侧；Joint 的**校准**效应 −6.7…−36.7 pp（全部为负，3/6 区间排除 0），**验证**效接近 0 |
| 1.3 评测侧干预 | 完成（可做的部分） | 退化对剔除 ≤0.36 pp；查询重叠族内差 −0.17…+0.17；**实体重叠在 legacy 为 60/60 全域，无法分层**；校准侧重拟合未做（无归档 KV 缓存） |
| 1.4 E_CF 有效性重做 | 完成 | 归一化 0.61–0.74；控制 \|D_self\| 后 affine 偏相关 −0.40…−0.51、kd 偏相关 −0.09…−0.20（**原始 AUC 反号，控制后同为负 → `\|D_self\|` 混杂，不是语义反转**；两 mapper 的 \|D_self\| 分布相同）；配对 ECF 差接近 MDE，dual 差稳定；九单元秩相关 −0.73 |
| 1.5 cal/val 骨架交集 | 完成 | legacy 与 rebuilt 都是 **8/8 骨架共享**；rebuilt 只去掉逐字/查询/实体重叠。已写入 Table 1 与正文 |

**叙事选择**：按 3.1 的判据，1.1 成立 → S1（部分迁移）；但随机对照复现了对齐信息，故在 S1 上加
“非内容特异性”的限定。1.2 不触发 S3。

## 阶段 2：新实验（多数未做）

**已有可执行方案**：`docs/audit/GPU_experiment_plan_audit2.md`（配套草案
`configs/prereg/gpu_followup_v4.0.yaml`），覆盖 E1 管线正/负控制、E2 映射器族消融、
E3 kd 内容/模板、E4 24 族密封集、E5 校准侧去泄漏重拟合；**提案，未获批准，未运行**。

| 项 | 状态 | 原因 |
|---|---|---|
| 2.1 讲清 kd_only | 完成 | 论文 4.4 给出：KL 目标、120 对训练数据、逐层逐头 128×128、Adam lr 1e-3、8 epochs、7,340,032 参数 |
| 2.2 参数量核对 | 完成 | affine `129×128×8×28×2 = 7,397,376`；kd `128×128×8×28×2 = 7,340,032`；**参数量几乎相等（0.8%）**，差异在优化方式与预算。Qwen3 配置（28 层/8 KV 头/128 维）经 `configs/models.yaml` 与 run config 核对 |
| 2.2 正控制 / 全宽线性 / λ 扫描 / 校准规模 / shuffled-target | **未做** | 需重算 KV 并拟合；本机 `torch 2.14.0+cpu`，无 Qwen3 权重 |
| 2.3 kd 内容 vs 模板 | 部分 | 未做 wrong-doc；仅有置换/相关/逐文档指标（1.1）。held-out 的分层留待 GPU |
| 2.4 24 族密封评测集 | **未做** | 需撰写新模板并评测；时间与算力都不允许 |

## 阶段 3：重写（完成）

- 标题改为审计定位；摘要三句（发现/证据/边界）。
- 结构按 3.2：引言 → 缺陷审计 → 设置与指标 → 结果（版本对比与主效应分解 → 评测侧筛查 →
  对照与方向信息 → 映射器比较 → 指标有效性 → 序列打分）→ 讨论与局限 → 附录。
- 删除：CF-RCT 小节、未评估主端点、`distortion_exists`/`mixed_interaction`/`consistent_across_scoring`、
  SQuAD 证据节（压缩为局限中的一句）。
- 迁出正文：文件路径、JSON 名、`gpu_followup_v3.0.yaml`、G1、PI、commit、SHA-256（只留在仓库文档）。
- 合并“不声称……”为一处 Scope of claims；mismatched 只保留一种选择规则；局限第 4 条改为
  “优化方式与预算不同”；Spearman 分 seed 与 pooled 并报。
- 可复用性：公开生成器、种子、审计脚本（Data availability）。
- 引用：21 条全部核对 arXiv ID/标题；`khare2026` 的标题按 arXiv 页面更正为
  *Think Before You Speak: Enabling Training-Free Latent Communication Between
  Language Models*。
- 未做：两篇配套论文仍以 manuscript 形式引用，未上 arXiv；当前 canonical 稿为署名
  arXiv 版，匿名化只在投双盲渠道时另行处理（本次未做）。

## 阶段 4：时间表与止损

实际执行是压缩版：阶段 0+1 在单日内完成（脚本化），阶段 3 重写同日完成；
阶段 2 的 GPU 项与 2.4 密封集未执行。投稿路径仍按方案：TMLR 为首选；若需要，
可先投只含阶段 1 结论的 4–8 页 workshop 版。

## 验证

```powershell
python -m scripts.audit2_reanalysis
python -m scripts.audit2_tables
python -m scripts.audit2_verify
python -m scripts.check_manuscript
& reports/latex_audit/scripts/build_paper.ps1
python reports/latex_audit/scripts/audit_layout.py papers/readkv_v2_arxiv/main.pdf
```

结果：`audit2_verify` 全过；`check_manuscript` 四份稿件 0 issue；PDF 16 页、
0 overfull box、0 引用悬空、0 版面重叠、图表距首次提及 ≤2 页。
