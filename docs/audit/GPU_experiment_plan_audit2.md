# GPU 实验方案：映射器消融、kd 机制与密封评测（audit3）

**日期**：2026-11-27
**性质**：**提案，不是运行授权。** 本文件不修改任何冻结判据、不启动实验；真正的运行需要
（i）PI 书面批准、（ii）冻结配套草案 `configs/prereg/gpu_followup_v4.0.yaml`（当前
`status=proposed-draft`、`frozen: false`）、（iii）通过 §3.4 的技术门。方案对应
`docs/audit/audit2.md` 阶段 2 中本机无法执行的项，以及阶段 1.3(c) 遗留的校准侧去泄漏重拟合。

**当前稿件状态**：canonical arXiv 稿已按 audit2 重写（16 页）。正文 §5.5 的
“What we did not run” 列出了本方案要补的项；在它们完成前，论文只能说
“管线在归档配置下产生上述数字”，不能说“线性映射族在该设置下失败”。

---

## 0. 一页摘要

| 实验 | 回答的问题 | 规模 | GPU 预算（估） | 若结果的另一面出现 |
|---|---|---|---:|---|
| **E1 管线正/负控制** | 当 teacher=student 时 affine 能否恢复 Self？破坏头对应后是否必然失败？全宽线性能否恢复被置换的头？ | 7 个格 | 0.5 h | C1 不过 → 停止，修管线；C3 不过 → 全宽实现不足 |
| **E2 映射器族消融** | 失败是“线性族”的属性，还是 per-head 分解/λ/校准规模/流程的问题？ | 36 次拟合+评测 | 1.5 h | 全宽恢复 → 改叙事为“分解方式约束”；λ/规模有效 → 改“欠拟合” |
| **E3 kd 学的是内容还是模板** | kd 的优势在 wrong-doc 与结构全新模板上是否仍在？ | 3+6 个格 | 2 h | kd 崩塌 → “仅 kd 超过随机对照”只对已见骨架成立 |
| **E4 密封评测集** | 24+ 个全新模板族上，固定配置的排序是否复现？ | 6 个格（一次性） | 1.5 h | 与探索性结果相反 → 以密封集为准重写 |
| **E5 校准侧去泄漏重拟合** | A00 的 Joint 优势是否来自 cal↔val 的查询/文档/实体重叠？ | 12 新拟合+评测（+3 复用） | 0.6 h | L 不降 → 重叠不是机制，1.3(c) 结论改为“未识别” |

总计约 **6 个单卡 GPU 小时**（24 GB 级；按 8 小时申请含 20% 缓冲），加 2–3 人日 CPU 分析与模板撰写。
所有数字仍用 template-family 簇级 bootstrap、逐 seed 报告；族数 <24 一律 `exploratory=true`。

---

## 1. 背景与已有证据

audit2 的 CPU 重分析已经确定（见 `docs/audit/audit2_reanalysis_results.md`）：

1. 版本效应主要在**校准侧**：Joint 的校准效应 −6.7…−36.7 pp（全部为负，3/6 区间排除 0），验证集效接近 0。
2. affine 的逐对方向信息显著高于族内置换零分布（r=0.38–0.56，p≤.036），但**逐对矩匹配随机
   缓存给出同量级信息**（r=0.49–0.55），Joint 的 dual 与它不可区分（seed 1 更差）。
3. 只有 kd 明显高于该统计量对照（r=0.94，dual 0.70–0.77）。
4. E_CF 在**粗粒度**上排序正确（九单元 ρ=−0.73），逐对层面受 `|D_self|` 混杂、区分力弱。
5. cal↔val 仍共享 **8/8 骨架**；重建只去掉逐字/查询/实体重叠。

这些结果把问题收窄为三个可证伪点：**affine 的失败是不是线性族/分解/调参/样本量的问题**
（E1–E2、E5），**kd 的优势是不是模板记忆**（E3），**固定配置能否在真正的新结构上复现**（E4）。

论文中直接依赖本方案的句子：§5.5 的 “Without the positive control we cannot say that the
linear mapping family is inadequate”、§7 局限 4（未做正控制）、附录 A（preliminary 标注）。
在这些实验完成前，不得加强或删除这些限定；完成后也只能按 §7 的分支改写。

---

## 2. 目标与预先写下的假设

| 编号 | 假设 | 若不成立的含义 |
|---|---|---|
| H1 | 管线在 teacher=student 时能逐位恢复 Self；破坏头对应后 per-head affine 必然失败 | 管线有缺陷，所有“迁移失败”结论暂停 |
| H2 | 全宽 1024→1024 线性映射能在 head 被置换时恢复 Self | 全宽实现/数值条件不足，H3 无法检验 |
| H3 | 在真实 1.7B→0.6B 上，全宽线性仍然接近地板（dual ≤0.30） | 失败是 per-head 分解或条件数问题，不是线性族 |
| H4 | λ 扫描与校准规模曲线不能把 affine 从地板拉到 kd 水平 | 之前的失败是调参/欠拟合，须改写“失败边界”措辞 |
| H5 | kd 的优势在 wrong-doc 与结构全新模板上仍存在 | kd 的优势是骨架/模板记忆，不能作为“内容迁移”的证据 |
| H6 | 密封的 24+ 族评测复现“kd > affine、Joint dual 低”的排序 | 以密封集为准重写全文结论 |

假设与判据在**看到任何新结果之前**冻结进 prereg；不得事后增删 seed、替换 λ、改阈值。

---

## 3. 共用纪律

### 3.1 固定项

- 机器：1×RTX 4090 24 GB（现有 `reports/environment.json`）；Python 3.13.11、
  `torch 2.15.0+cu132`、`transformers 5.24.0`、CUDA 13.2。版本不同则先过技术门，不跨版本混算。
- 模型对：Qwen3-1.7B→0.6B（28→28 identity layer map；8 KV heads，head_dim 128）。
- 数值：bf16、`sdpa`、严格 `zero_re_prefill=true`，每格记录前向输入长度与 cache 位置审计。
- 数据：`cf_pairs_v2.1` 的 train（120 对）/ val（60 对），seed 0/1/2；E5 另用 v2.0 legacy
  train/val（当前 `data/audit_2x2/legacy/*`）。
- 统计：template-family 簇级 bootstrap（10,000 次，95%），pair-level 仅作敏感性；逐 seed 报告；
  族数 <24 标 exploratory。
- 功效：在 8 族 / 60 对下，dual 的配对差约 25–30 pp 才在 2/3 seed 稳定检出（audit2 的
  mapper 对比正是这个量级）；E2/E3 中 10–15 pp 的差异只能报“不确定”，**不得**把不显著的
  检验读成等价。E4 有 24 族 / 240 对，功效更好，但仍只报区间与预注册判据。
- 模型与代码冻结：teacher/student/tokenizer 用**文件级 sha256**，不用 `master` 别名；代码 commit；
  数据 manifest 哈希；CUDA/驱动/transformers 版本写入 `config.json`。

### 3.2 逐对日志 schema（本轮强制补全）

audit2 Phase 0 发现三个对照臂只存了 `dual_correct`，没有逐文档正确率。**所有新 run 必须写全**：

```
pair_id, sample_id, sample_hash, version_tag, split, slice_id, template_family, cluster,
arm, seed, token_len_A, token_len_B, cache_seq_len_A, cache_seq_len_B,
g_self_A, g_self_B, g_trans_A, g_trans_B,
correct_A, correct_B, pred_A, pred_B, correct_doc_A, correct_doc_B,
D_self, D_trans, E_CF, normalized_E_CF, dual_correct, flip_consistency, evaluable,
lam, mapper, control, head_perm_seed, n_train_pairs, params, fit_seconds, note
```

这样 `d_A/d_B`、符号一致率、置换检验、逐文档错误分析都不再需要补跑。

### 3.3 运行纪律

- 串行；每格独立 `reports/runs/audit3_*`，不覆盖历史目录。run id 约定：
  `audit3_<E><arm>_s<seed>`（如 `audit3_M1_linearfw_s0`、`audit3_C2_hp0_s0`、`audit3_E5_dropq_s0`、
  `audit3_sealed_affine_s0`）；smoke 用 `_smoke` 后缀并写入非权威目录。
- 先 smoke（小 val、非权威目录），技术门通过才跑正式矩阵。
- 所有 seed、所有对照、失败 run 全部入账；统计脚本从 `scores.jsonl` 重建，不手改数字。
- 任何“为得到预期方向”而改评分、样本、seed、阈值的行为一律视为违规。

### 3.4 技术门（每类实验开始前）

1. 输入 split/对数/候选/gold/族/样本哈希与 manifest 对齐。
2. Self/Identity 锚点、zero re-prefill、K/V 捕获、位置偏移、样本顺序审计通过。
3. 记录 peak 显存、单格耗时、前向次数、缓存体积；据此更新预算。
4. 新入口先跑 `--smoke`，其数字不得进入论文。

### 3.5 新入口与产物

**待实现**（批准并冻结后按此清单实现；当前仓库尚不存在这些脚本）：

| 文件 | 用途 |
|---|---|
| `experiments/ablate_mapper_gpu.py` | E1/E2/E5：显式 `--train/--val`，支持 `--control {none,identity,head_perm,layer_perm,shuffled_target}`、`--mapper {affine_per_head,ridge_per_head,linear_fw}`、`--lam`、`--n-train`、`--dump-caches`、`--fit-from-cache`、`--score-state`、`--head-perm-seed`；写满 §3.2 schema |
| `experiments/sealed_eval_gpu.py` | E4：只接受 `--manifest sealed/manifest.json --prereg-hash ...`，哈希不符即拒绝；单次运行，不提供调参选项；支持 `--mapper {affine_per_head,kd_only}` |
| `scripts/build_sealed_set.py` | E4：CPU 侧生成 24+ 新结构模板与实体池，输出 manifest 与哈希；不改动 v2.1 |
| `scripts/audit3_analysis.py` | 全部实验的 CPU 分析：逐对表、bootstrap、MDE、置换、R²、表图 |
| `scripts/audit3_verify.py` | 校验论文里引用的每个 audit3 数字都能从 `reports/audit3_reanalysis.json` 复现 |
| `tests/test_ablate_mapper.py` | CPU 单测：头置换、全宽设计矩阵、λ 选择、日志 schema |

---

## 4. 实验

### E1 管线正/负控制（先做，决定其余实验是否可信）

**问题**：per-head affine 的失败，是模型对本身的问题，还是管线/实现的问题？

**设计**（teacher=student=0.6B，单独跑，不进入主表）：

| 格 | control | mapper | 预期 | 用途 |
|---|---|---|---|---|
| C1 | none | affine_per_head, λ=1e-3 | Joint dual ≈ Self（差 ≤0.03），R² ≥0.98，E_CF ≤0.5 | 正控制：管线能恢复恒等 |
| C2 | head_perm（3 个固定置换） | affine_per_head | dual 落到地板（≤0.30） | 负控制：头对应被破坏后必须失败 |
| C3 | head_perm（同 3 个置换） | linear_fw | 逐层 R² ≥0.95 且 dual ≥0.55 | 全宽实现验证：线性族能表达该置换 |

头置换的约定：每个 run 用**一个固定 derangement**（8 个 KV 头无固定点，`head_perm_seed` 生成），
同一置换应用到所有层；置换只作用于 teacher 缓存的 head 维，student 缓存不动。置换向量写进
`config.json`。用 derangement 是为了避免“碰巧对齐的头”把 C2 的 dual 抬到地板以上；逐层独立置换
只作为可选敏感性，不进入主判定。

**判据（先写）**：
- C1 不过 → **STOP**。先修管线，不跑 E2–E5，不写任何“失败边界”结论。
- C1 过、C2 不过（即 C2 仍恢复）→ 头置换未被真正注入或注意力对头序不变，C2 作废并检查实现。
- C1 过、C2 失败、C3 不过 → 全宽实现/数值条件不足；E2 的 H3 只能限定为“per-head affine 失败”。
- C1/C2/C3 全过 → 管线可信，进入 E2。

**预算**：7 个格 ×（120 train + 60 val 的 prefill + 评分）≈ 0.5 GPU 小时。

### E2 映射器族消融（核心）

**问题**：把“线性 vs 非线性”“per-head vs 全宽”“λ”“校准规模”“目标是否内容特异”分开。

**矩阵**（全部在固定 train/val，seed 0/1/2；M0 复用现有权威 A11 结果）：

| 编号 | mapper | 参数/设置 | 新跑格数 |
|---|---|---|---:|
| M0 | affine_per_head, λ=1e-3 | 现有结果（A11） | 0（复用，需核验指纹） |
| M1 | linear_fw | 每层每通道 1024→1024 岭回归（含截距），λ 由族分组 CV 选 | 3 |
| M2 | ridge_per_head | 无截距，λ 同 M1 | 3 |
| M3 | affine_per_head | λ ∈ {1e-5,1e-4,1e-3,1e-2,1e-1,1}，每 λ 拟合一次 | 3×6=18（可 CPU 拟合，GPU 只评分） |
| M4 | affine_per_head | n_train ∈ {30,60,120}（120 复用 M0） | 3×2=6 |
| M5 | affine_per_head + shuffled target | 目标缓存取自同 split 另一文档（固定 derangement） | 3 |
| M6 | affine_per_head + layer_perm | teacher 层置换（固定 seed） | 3 |

**主端点**：Joint dual correctness 与 `L=Self−Joint`（pp），族聚类 95% CI；`E_CF`、`d_A/d_B`、
方向一致率、R² 为次端点。全宽 M1 另报参数量（约 58.8M）与每层条件数。

**样本量核查（M1 的前置）**：120 对 × 2 文档 × 20–35 token ≈ 4.8k–8.4k 行/层，特征维 1024，
$N/d\approx5$–$8$；闭式岭回归可解，但设计矩阵在头间高度相关。必须同时报告每层的条件数、有效秩
与 `XᵀX` 的最小/最大特征值；若条件数 >1e8，先做中心化/标准化或改用对偶（SVD）形式，并在
结果里注明求解方式。

**M5 shuffled-target 的对齐规则**：目标 `Y` 取自同一 split 内另一对文档的缓存。若两文档长度不同，
截断到较短长度；同一长度类不足 10 对时，退化为“全局行打乱”并标注 `target_mode=row_shuffle`。
两种模式都只用于负控制，不进入主表。

**判据（先写）**：

| 结果 | 判定 |
|---|---|
| M1 dual ≤0.30（地板） | 线性族失败成立，per-head 分解不是原因 |
| M1 dual ≥0.60（恢复） | 失败是 per-head 分解/条件数；论文改写为“分解约束” |
| 0.30–0.60 | 不判定“族失败”，只报描述性结果，论文维持“管线在该配置下的失败边界” |
| M3 任一 λ 比 λ=1e-3 提高 ≥10 pp 且 CI 排除 0 | 失败部分是调参；必须报告“oracle λ”与 CV 选择 λ 的差距 |
| M4 在 60→120 仍上升 ≥5 pp | 失败部分是校准样本量；不能声称族失败 |
| M5 dual ≥0.30 | 拟合/评测有内容泄漏；STOP，查管线 |
| M6 dual ≥0.30 | 层映射实现有问题；与 E1 一起查 |

**预算**：3 个 M1 格 + 3 个 M2 格 + 18 个 M3 评分（拟合可在 CPU）+ 6 个 M4 + 3 个 M5 + 3 个 M6，
共 36 次拟合/评分，约 1.5 GPU 小时（缓存只需生成一次/seed）。

### E3 kd 学的是内容还是模板

**问题**：kd 的 dual 0.70–0.77 是内容迁移，还是对已见骨架/模板的读出？

**设计**：

| 编号 | 内容 | 格数 | 说明 |
|---|---|---:|---|
| K1 | kd 的 wrong-doc 评测：把映射缓存换成另一对的缓存（循环下一对） | 3 | 内容特异性；affine 已有 mismatch 对照可作参照 |
| K2 | kd 的逐对指标：`d_A/d_B`、符号一致率、`corr(D_trans,D_self)`、族内置换 p | 0（CPU） | **已在 audit2 1.1 完成**（corr 0.94、sign 0.91–0.94）；此处只复用入表，不新增 GPU |
| K3 | 结构全新 split（test：300 对、16 个 U-* 族）上评 affine 与 kd | 6 | 先对归档 v3 E2 分数做锁定重分析；字段不足才重跑（只重分析，不用 test 调参）。重分析结果仍标 preliminary，除非按 v4.0 协议重跑 |
| K4 | seen-skeleton（val，S-*）vs new-structure（test，U-*）分层对比 kd−affine 的 dual 差 | 0（CPU） | 分开报告，不 pool |

**判据**：
- K1 kd dual ≤0.30 → kd 依赖内容（wrong-doc 崩塌）；≥0.60 → 非内容捷径，kd 的“内容迁移”解释作废。
- K3/K4 kd−affine 的 dual 差在 U-* 上 ≥20 pp 且 CI 排除 0 → 优势不是骨架记忆；<10 pp 或跨 0 →
  优势是骨架/模板特异，正文必须把“唯一超过随机对照的臂”限定在已见骨架上。

**预算**：K1 3 格 + K3 6 个 300 对评测格 ≈ 2 GPU 小时；K2/K4 纯 CPU。

### E4 密封评测集（唯一确认性结果）

**问题**：在一个真正未参与任何选择的新结构集上，固定配置的排序是否复现？

**数据**：`cf_pairs_sealed_v3`（新建，不改 v2.1）：
- 24 个全新句式结构（与 S-*、U-* 均不同），每结构 ≥10 对 → ≥240 对；
- 新实体池、新项目名池、新日期/编号分布；seed 固定；
- 由未参与本项目的保管者持有，运行前只公开 manifest 哈希与族计数，不公开样本。

**数据验收门（注册前必须全过）**：
1. 与 v2.1 的 S-*、U-* 结构骨架交集为 0（骨架哈希比对）；
2. 与 v2.1 的逐字文档、查询串、候选实体交集均为 0；
3. 候选互异、gold 标签 100% 通过人工/规则审计；
4. 每个结构的 pair 数 ≥10，族数 = 结构数 = 24；
5. 评测器先在公开 practice 集上 dry run 通过（该集不进入结果）；
6. manifest 记录每条样本哈希与文件 sha256；评测目录只读。

**注册**：在 OSF/AsPredicted 预注册分析计划（主端点、排除规则、CI、判据），锁定代码 commit
与数据哈希；**注册之后**才可用“pre-registered/confirmatory”一词。

**矩阵**：affine（3 个校准 seed）+ kd（3 个）= 6 个评测格，另加一个共享的 Self 锚点
（Self 不依赖 mapper，只算一次，在表中重复展示）。每个 mapper 只评一次。

**主端点**：Joint dual 的 kd−affine 差（族聚类 95% CI）；次端点：`L`、`E_CF`、方向一致率。
24 族 ≥24 → 该表可去掉 `exploratory` 标签（仅此表）。

**判据（注册时写明）**：
- kd−affine dual 差 ≥0 且 CI 排除 0 → 复现“kd 更好”；
- 差跨 0 → 不能声称排序，密封集结论为“未复现”；
- affine dual 仍 ≤0.30 → 复现“低 dual”；若 ≥0.60 → “失败边界”不成立，按密封集重写。
- 一次性：不因结果回调样本、不改 seed、不重复查看后重跑。

**预算**：6 格 × 240 对 ≈ 1.5 GPU 小时；模板撰写 2–3 人日。

### E5 校准侧去泄漏重拟合（补 1.3(c)）

**问题**：A00（legacy cal）的 Joint 优势，是否来自 legacy cal 与 val 的查询/文档/实体重叠？

**设计**（固定 legacy val 60 对；每 seed）：
1. `legacy_all`：原 120 对（复现 A00，作为锚点）；
2. `drop_query`：删除查询串出现在 val 的训练对。**命中对数须先由 CPU 脚本统计**：val 侧有
   20–26 个查询与 cal 重叠，但训练侧每个 val 查询可能匹配多对，实际删除对数以脚本输出为准；
3. `drop_doc`：删除任一文档串与 val 相同的训练对（val 侧 1–5 个文档串与 cal 重叠；训练侧实际
   命中对数由脚本统计）；
4. `drop_entity`：删除与 val 共享任一候选实体的训练对（由于 legacy 实体几乎全域重叠，此变体
   可能只剩很少对；若 <30 对，明确标“样本不足”，不进入主判定）；
5. `drop_all`：三者并集。

**端点**：legacy val 上的 Joint dual 与 `L`；与 A00 的 +1.7/−5.0/+3.3 pp 及 clean A11 的
0.42/0.28/0.38 dual 对照。

**判据**：
- **前置**：`legacy_all` 必须复现 A00 的 Joint dual（差 ≤1 pp）与 L（差 ≤1 pp）；否则缓存/评分
  口径不一致，E5 全部作废，先查管线。
- **样本量前置**：若 `drop_all` 或 `drop_entity` 剩余训练对 <30，该变体只作描述，**不得**用它
  判定“重叠是/不是机制”；此时 E5 的结论保持“未识别”，并注明样本不足。
- `drop_all` 的 Joint dual 落到 clean 水平（±5 pp）且 L 接近 0 → 重叠是 A00 优势的主因；
- Joint dual 仍 ≥0.55 → 重叠不是机制，1.3(c) 结论保持“未识别”，论文不得暗示实体泄漏；
- `drop_entity` 若样本 <30 对，只作描述，不作判定。

**预算**：5 变体 × 3 seed = 15 次评测，其中 `legacy_all` 可核验后复用，**新增 12 次** ≈ 0.6 GPU 小时。
**实现**：`ablate_mapper_gpu.py --dump-caches` 把 train/val 的 teacher/student 缓存落盘（npz）；
`--fit-from-cache` 在 CPU 上完成各删除变体的拟合并保存 mapper state；`--score-state` 在 GPU 上只用
对应变体的训练子集（从缓存里按 pair 选择）重新注入并评分。这样 5 个变体共享一次 prefill。
注意：训练子集变化不会改变 val 缓存，val 的 prefill 只需一次。

---

## 5. 运行矩阵与预算

| 阶段 | 内容 | 格数 | GPU 小时（估） | 前置 |
|---|---|---:|---:|---|
| G0 | PI 批准、prereg v4.0 冻结、模型/数据指纹 | 0 | 0 | 本方案 |
| G1 | 新入口 smoke + C1/C2/C3 | 7 | 0.5 | G0 |
| G2 | E2 的 M1/M2/M5/M6 + M3/M4 | 36 | 1.5 | G1 通过 |
| G3 | E3 K1/K3 | 9 | 2.0 | G2（或并行，K3 先做 CPU 重分析） |
| G4 | E5 | 12 新 + 3 复用 | 0.6 | G1（缓存 dump） |
| G5 | E4 密封集（注册后一次性） | 6 | 1.5 | 模板/manifest/注册完成 |
| G6 | CPU 统计、表图、论文改写 | 0 | 0 | 全部结果 |

**总计**：约 6.1 GPU 小时（不含失败重跑与 20% 缓冲）；建议按 8 小时申请。单卡 24 GB 足够；
4B→1.7B 不在本方案（P4 仍 NO-GO；若要做，另立范围）。

**实测锚点**：现有 2×2 单格（480 条评分、8 臂、2 模型）为 120.9 s；本方案多数格只需 60 对
×（1–2 个臂），按 1–3 min/格估算；300 对 test 格按 5–8 min/格。

---

## 6. 分析计划（CPU）

新增 `scripts/audit3_analysis.py`，从各 `scores.jsonl` 重建以下表（不手写数字）：

1. **E1 控制表**：C1/C2/C3 × 3 置换 seed 的 Self/Joint dual、`L`、E_CF、逐层 R²、最大
   |E_CF|；C1 的恒等误差。R² 定义：$1-\lVert Y-\hat Y\rVert_F^2/\lVert Y-\bar Y\rVert_F^2$，
   逐层逐通道计算，报中位数与最小值。
2. **E2 消融表**：M0–M6 × 3 seed 的 dual、`L`、E_CF、参数量、拟合时间；M3 的 λ 曲线（含
   CV 选择 λ 与 oracle λ 两列，oracle 标“诊断”）；M4 的规模曲线。附带诊断（CPU）：per-head
   映射矩阵与恒等的偏离、跨头预测 $R^2$ 矩阵（教师头 $i$ → 学生头 $j$），用于判断 per-head
   拟合是否只是学到了近恒等/近零映射。
3. **E3 表**：K1 wrong-doc、K3 held-out（16 族）、K4 分层对比；kd 的 `d_A/d_B`、符号一致率、
   族内置换 p。
4. **E5 表**：5 个变体的 Joint dual、`L`、实际训练对数/族数；`drop_entity` 样本不足时单列。
5. **E4 表**：密封集 6 格 + Self 锚点；主端点 kd−affine 差及其 CI。

统一约定：
- 主区间：family-cluster bootstrap 95%（10,000 次）；pair-level 作为敏感性。
- 每个主端点单独预注册；次端点做 Holm（族内），报告全部未校正值。
- 不把不同实验的格合并；E4 单独报告、不 pool。
- 若某格失败/中断，保留并报告，不删除。

**与论文的映射**：

| 结果 | 写入位置 | 动作 |
|---|---|---|
| E1 全过 | §4.1 / 附录 | 一句话：“管线正/负控制通过”，并把 §5.5 的“未做”删去 |
| E2 | §5.5，替换现有 “What we did not run” 段落 | 新表 + 一句话结论（族失败/分解约束/欠拟合） |
| E3 | §5.5 的 kd 段，或紧随其后的小节 | wrong-doc 与 U-* 分层；限定“仅 kd 超过随机对照”的适用范围 |
| E4 | 序列打分之后的新小节 | 作为唯一确认性结果；原 val/held-out 全标探索性 |
| E5 | §5.3“Evaluation-side checks” | 补 cal 侧去泄漏结果；若 L 不降，明确写“重叠不是机制” |
| 任一与现结论相反 | 全文 | 按 §7 分支改写，不得保留旧措辞 |

---

## 7. 预注册判读分支（禁止事后择支）

| 分支 | 触发条件 | 论文主线 |
|---|---|---|
| **A 族失败成立** | C1 过、M1 floor、λ/规模无效 | “per-head affine（及全宽线性）在干净基准上失败；失败不是调参或样本量” |
| **B 分解约束** | C1 过、M1 恢复到 ≥0.60 | “失败由 per-head 分解/条件数造成，而非线性族”；摘要与标题相应收紧 |
| **C 调参/欠拟合** | M3 或 M4 显著改善 | 撤回“失败边界”强措辞，改为“在归档 λ/规模下的失败” |
| **D 管线缺陷** | C1 失败或 M5/M6 不 floor | STOP；修管线后重跑，旧结论暂停 |
| **E kd 非内容** | K1 高 dual 或 K3/K4 优势崩塌 | kd 只能称“在已见骨架上优于 affine”；删除“唯一超过随机对照”的泛化暗示 |
| **F 密封集相反** | E4 主端点方向相反 | 以 E4 为准重写全文；探索性结果全部降级 |
| **G 重叠是机制** | E5 `drop_all` 回到 clean 水平 | §5.3 从“未识别”改为“校准侧重叠解释 A00 优势”（仍限定单缺陷不可分） |

---

## 8. 风险与止损

| 风险 | 影响 | 止损 |
|---|---|---|
| C1 不过 | 所有结论悬空 | 立即停止 GPU 队列；先修管线并重跑 C1 |
| 全宽线性 OOM / 条件数爆炸 | M1 无结果 | 用 SVD/对偶形式或分块求解；记录条件数；不得改精度后与主结果混算 |
| 密封集模板质量差 | E4 无效 | 先做 CPU 可解性与标签审计；不达标不注册、不运行 |
| 外部注册来不及 | 不能称 confirmatory | 降级为“探索性密封集”，论文照实标注；不冒充预注册 |
| `drop_entity` 样本不足 | E5 信息有限 | 单列描述，不进入主判定 |
| 结果与现稿冲突 | 需要重写 | 按 §7 分支执行；不以“时间不够”为由保留旧结论 |
| 运行成本超预算 | 拖延 | 先跑 seed 0 的 C1/M1/M3；若预算超 12 h，缩小到 seed 0–1 并明示 |

---

## 9. 交付清单

- [ ] PI 书面批准范围（E1–E5，或子集）与是否允许 E4 外部注册。
- [ ] `configs/prereg/gpu_followup_v4.0.yaml` 冻结（不回写 v2.1–v2.9）。
- [ ] 模型/tokenizer/数据/代码 fingerprint 全部入 `config.json`。
- [ ] 新入口的 CPU 单测通过（头置换、全宽设计、λ CV、日志 schema）。
- [ ] C1–C3 smoke 通过，日志与 zero-re-prefill 审计落盘。
- [ ] 每个正式 run 有 `config.json` / `metrics.json` / `scores.jsonl` / `manifest.json`。
- [ ] `scripts/audit3_analysis.py` 从 scores 重建全部表，`audit3_verify.py` 校验论文引用。
- [ ] E4：manifest 哈希、外部注册号、一次性运行记录。
- [ ] 所有 seed、失败 run、负结果入账；论文按 §7 分支改写。
- [ ] 独立审阅后再更新投稿材料。

---

## 10. 时间表

| 周 | 内容 | 产出 | 止损 |
|---|---|---|---|
| 0 | 批准、prereg 冻结、模板撰写启动 | v4.0 冻结；sealed 模板草稿 | 未批准则不启动 |
| 1 | E1；E2 的 M1/M2/M5/M6 | 控制表；族消融表 | C1 不过则停 |
| 2 | E2 的 M3/M4；E5；E3 K1 | λ/规模曲线；去泄漏表 | 预算超 12 h 则缩 seed |
| 3 | E3 K3/K4；E4 注册与 dry run | held-out 表；注册号 | 模板不达标则不注册 |
| 4 | E4 一次性评测；CPU 总分析；论文改写 | 新 §5.5–5.7 + 更新 Limitations | 与现稿冲突则按 §7 重写 |

---

## 11. 命令草案（入口脚本待实现）

以下命令只规定**参数语义**，不是可运行承诺；脚本实现后先用 `--smoke` 跑技术门。模型路径按
现有 GPU 机器约定给出，运行前替换为本地 checkpoint。

```bash
# E1-C1：teacher=student=0.6B，恒等正控制
python -m experiments.ablate_mapper_gpu --run-id audit3_C1_s0 \
  --train data/audit_2x2/fixed/train_seed0.jsonl \
  --val   data/audit_2x2/fixed/val_seed0.jsonl \
  --teacher <Qwen3-0.6B> --student <Qwen3-0.6B> \
  --control none --mapper affine_per_head --lam 1e-3 --seed 0

# E1-C2：头置换负控制（per-head affine 应失败）
python -m experiments.ablate_mapper_gpu --run-id audit3_C2_p0_s0 \
  --train ... --val ... --teacher <Qwen3-0.6B> --student <Qwen3-0.6B> \
  --control head_perm --head-perm-seed 0 --mapper affine_per_head --lam 1e-3 --seed 0

# E2-M1：全宽线性（λ 由族分组 CV 选）
python -m experiments.ablate_mapper_gpu --run-id audit3_M1_s0 \
  --train ... --val ... --teacher <Qwen3-1.7B> --student <Qwen3-0.6B> \
  --control none --mapper linear_fw --lam cv --seed 0

# E2-M3：λ 扫描中的一档（拟合可在 CPU，评分在 GPU）
python -m experiments.ablate_mapper_gpu --run-id audit3_M3_lam1e2_s0 \
  --train ... --val ... --control none --mapper affine_per_head --lam 1e-2 --seed 0

# E5：校准侧去泄漏（drop_query；--dump-caches 供 CPU 变体复用）
python -m experiments.ablate_mapper_gpu --run-id audit3_E5_dropq_s0 \
  --train data/audit_2x2/legacy/train_seed0.jsonl \
  --val   data/audit_2x2/legacy/val_seed0.jsonl \
  --control none --mapper affine_per_head --lam 1e-3 \
  --drop-overlap query --dump-caches data/cache/legacy_s0 --seed 0

# E4：密封集（只做一次；哈希不符即拒绝）。注意：kd/affine 都用固定 train 拟合，
# sealed 集只用于评测，不参与任何训练或调参。
python -m scripts.build_sealed_set --out data/sealed/v3 --structures 24 \
  --pairs-per-structure 10 --seed 2027
python -m experiments.sealed_eval_gpu --run-id audit3_sealed_affine_s0 \
  --manifest data/sealed/v3/manifest.json \
  --prereg configs/prereg/gpu_followup_v4.0.yaml --prereg-hash <sha256> \
  --teacher <Qwen3-1.7B> --student <Qwen3-0.6B> --mapper affine_per_head --seed 0
python -m experiments.sealed_eval_gpu --run-id audit3_sealed_kd_s0 \
  --manifest data/sealed/v3/manifest.json --prereg configs/prereg/gpu_followup_v4.0.yaml \
  --prereg-hash <sha256> --train data/audit_2x2/fixed/train_seed0.jsonl \
  --mapper kd_only --kd-epochs 8 --lr 1e-3 --seed 0
```

新增参数（实现时冻结）：

| 参数 | 取值 | 说明 |
|---|---|---|
| `--control` | `none, identity, head_perm, layer_perm, shuffled_target` | 对应 E1/E2 的控制 |
| `--mapper` | `affine_per_head, ridge_per_head, linear_fw` | `linear_fw` = 每层每通道 1024→1024 岭回归，含截距 |
| `--lam` | 浮点或 `cv` | `cv` = 校准集内按 template_family 分组 5 折 |
| `--n-train` | 30/60/120 | 分层子采样，固定 seed |
| `--drop-overlap` | `none, query, doc, entity, all` | E5；从 train 删除与 val 重叠的对 |
| `--dump-caches` | 目录 | 落盘 teacher/student 缓存（npz），供 CPU 重拟合 |
| `--fit-from-cache` | 目录 | 只从落盘缓存拟合，保存 mapper state（CPU，不跑 GPU 前向） |
| `--score-state` | 文件 | 载入已拟合的 mapper state，在 GPU 上评分 |
| `--head-perm-seed` | 整数 | 固定置换，写进 config |
| `--smoke` / `--smoke-n-val` | flag / 整数 | 非权威技术门 |

---

## 12. 不纳入本方案

- 不重跑已完成的 A00/A01/A10/A11 与六个 `audit_seq_*_b0` 格（只在核验指纹后复用）。
- 不恢复 P2/P3/P4，不重算旧主终点，不把消融结果包装成方法增益。
- 不把 v2.1 test 用于调参或新的确认性评测；E3 K3 只**重分析已归档**的 v3 分数与 split 元数据。
- 不把 E4 密封集用于调参；不把 4B→1.7B 混入主矩阵（另立范围）。
- 不以“方案已写”为运行授权；不为新的评测读取未解锁的 held-out/test 原始样本（E3 K3 只用归档分数）。
