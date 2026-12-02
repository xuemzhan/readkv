# audit3 实现状态（仅实现准备，未运行任何实验）

- 日期：2026-12-02
- 范围：E1–E5 全部（D10 + D11 修订）；**本任务只做实现 + CPU 单测，不运行任何 GPU 实验 / smoke**。
- prereg：`configs/prereg/gpu_followup_v4.0.yaml` **已于 2026-12-02 冻结**（status=frozen；frozen_on=2026-12-02；frozen_by 引用 D10+D11；decision_ref 含 D10/D11；**判据正文逐字未动**；prereg 自身 `version` 仍为 `"4.0-draft"`，本实现产物 `protocol_version` 保留 `"4.0-draft"` 值忠实记录）；本实现**不写 `configs/prereg/**`，只读**。
- 未触碰：`configs/prereg/**`、`docs/protocol.md`、`data/**`（不新建/不修改）、`reports/runs/**`（不写历史）、任何冻结产物 / 历史 `scores.jsonl` / `config.json`。
- **不做科学判断**：不判定 §7 分支、不改冻结判据（τ=1.0、self_threshold=0.1、λ、n-train {30,60,120}、seed 0/1/2、bf16/sdpa、zero_re_prefill、kd epochs=8/lr=1e-3）。

## 交付物（新增 / 修改文件清单）

### 新增文件
| 文件 | 说明 |
|---|---|
| `experiments/ablate_mapper_gpu.py` | **E1/E2/E5** 入口；§11 全部参数语义；§3.2 **39 字段**逐对日志；§3.3 运行纪律；§3.4 技术门；bf16/sdpa；严格 zero_re_prefill；每格写 `scores.jsonl` + `config.json` + `metrics.json` + `manifest.json`（+ `mapper_state.*`）；run_id `audit3_<E><arm>_s<seed>`；`_smoke` + `reports/_non_authoritative/`。 |
| `experiments/sealed_eval_gpu.py` | **E4** 密封评测；只接受 `--manifest` + `--prereg-hash`（哈希不符即拒绝）+ manifest/样本 sha256 + 验收门核对；单次运行、**不提供任何调参选项**；`--mapper {affine_per_head,kd_only}`；λ=1e-3；kd_only epochs=8 lr=1e-3；n_train=120；固定 train `data/audit_2x2/fixed/`；**sealed 仅评测**；共享 Self 锚点**只算一次**；主端点 kd−affine 交由 `audit3_analysis`。 |
| `scripts/build_sealed_set.py` | **E4** CPU 生成 `cf_pairs_sealed_v3`：**24 全新句式结构**（`X-SEALED-*`，与 S-*/U-* 交集 0）、每结构 ≥10 对、**新实体/项目名/日期/编号池**、**seed 固定**（默认 2027）；输出 `manifest.json` + `acceptance_report.json` + **文件 sha256** + **每样本 hash**；骨架/逐字文档/查询/候选实体**零重叠自检**；候选互异；gold 审计 hook；evaluator dry-run hook（**不跑**）；**不改动 cf_pairs_v2.1 / data/ 既有文件**。 |
| `scripts/audit3_analysis.py` | 从 `scores.jsonl` 重建 §6 **E1 控制表 / E2 消融表（M0–M6，M3 λ 曲线 + CV vs oracle 诊断列、M4 规模曲线、M1 条件数/有效秩、per-head 恒等偏离 + 跨头 R² 矩阵）/ E3 表（K1–K4；K3/K4 锁定重分析归档 v3）/ E4 表（6 格 + 共享锚点 + kd−affine CI）/ E5 表（5 变体 + 实际训练对数/族数 + 样本不足单列）**；**template_family 簇级 bootstrap 10000 95% + pair-level 敏感性；逐 seed 不 pool；<24 族 `exploratory=true`**；**不手写数字**；**不判定分支**；M0 复用 A11 + 指纹核验；§3.2 schema 校验。 |
| `scripts/audit3_verify.py` | **接口/骨架**：校验论文引用的每个 audit3 数字能从 `reports/audit3_reanalysis.json` 复现；claims 清单（json_path + tol）；当前 `CLAIMS` 为空，**不伪造通过**；schema 报告核对。 |
| `src/readkv/mapper/audit3.py` | 共享 CPU 工具：3 mapper 族；**derangement（8 头无固定点）**；head_perm/layer_perm；**M5 shuffled_target 对齐规则**（固定 derangement + 截断；长度类不足 10 → `target_mode=row_shuffle`）；**全宽设计矩阵（1024→1024 + 截距）**；**岭求解 + 条件数/有效秩/最小最大特征值 + SVD/对偶 fallback（cond>1e8 记录）**；**λ=cv（template_family 分组 5 折，重构 SSE，网格=prereg M3）**；逐层逐通道 **R²**；**params**；**per-head 恒等偏离**；**跨头 R² 矩阵**；mapper state save/load。 |
| `tests/test_ablate_mapper.py` | CPU 单测（合成数据，不用真实权重）：**头置换 derangement**、**全宽设计矩阵**、**λ 分组 CV**、**§3.2 schema 完整性**（19 测）。 |
| `tests/test_sealed_eval.py` | E4 CPU 单测：24/10/新池/零重叠/验收门/确定性/不改 v2.1/prereg-hash 拒绝/manifest 核对/无调参/固定 train（9 测）。 |
| `reports/audit3_implementation_status.md` | 本文件。 |

### 修改文件
- 无修改冻结文件。仅在可写边界内新增上述文件；`src/readkv/**` 新增 `mapper/audit3.py`，未改动既有模块行为。

## 运行构建的自检（非科学结果，仅证明可跑 + 不产生数字）

- `tests/test_ablate_mapper.py` + `tests/test_sealed_eval.py` 通过；
- `scripts/build_sealed_set.py` CPU 跑通，240 对 / 24 族，`all_mandatory_pass=true`（写到临时目录，**不进 data/**）；
- `scripts.audit3_analysis` CPU 跑通（含 M0 复用 `audit_2x2_A11_s*` 指纹核验、M3/M4、E4、E5；schema_problems=0）；
- `scripts.audit3_verify` 骨架输出 `SKELETON_NO_CLAIMS`；
- **未启动任何 GPU run / 未加载模型权重 / 未运行 smoke**；**未产生任何科学数字**。

## pytest 结果

- 基线（未改前）：**83 passed**（`uv run python -m pytest`；注意用 `python -m pytest` 让 `scripts`/`experiments` 可导入；OpenBLAS 线程在本机慢，CPU 测试用 `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`）。
- 本次：**111 passed**（83 + 19 `test_ablate_mapper` + 9 `test_sealed_eval`），**0 failed**。
- 任务限定「本任务只跑 CPU 单测（pytest）」——已遵守。

## 未实现清单（E4 专用脚本此前已补；其余如实说明）

- **E4 现已实现**（D11）：`scripts/build_sealed_set.py` + `experiments/sealed_eval_gpu.py`。**未运行**。
- **E4 门控仍缺（PI/数据工程师，非本任务）**：**保管者**（未参与项目的人持有 sealed 集）；**外部注册 OSF/AsPredicted 由 PI 本人在评测前完成**，否则仅 `exploratory`；**evaluator dry-run on public practice set**（hook 已留，本任务不跑 GPU）；**单次运行**纪律由操作者执行；评测目录**只读**由保管者设置。
- **E3 kd 单元格未新增 GPU runner**：`--mapper` 固定 `{affine_per_head,ridge_per_head,linear_fw}`；E3 K1（kd wrong-doc）/K3（kd on U-*）的 kd 分数来自**既有** `experiments/P1_kd_gpu.py` 或 `experiments/sealed_eval_gpu.py kd_only` 或**归档 v3**；K3/K4 按方案优先**锁定重分析归档 v3**（`scripts.audit3_analysis --archived-v3`），**不调参**。`audit3_analysis` E3 表会在存在 `audit3_K1*`/kd cells 时重建，否则如实为空。
- **`audit3_verify` 数字未填**：等真实 audit3 结果产出后再登记 claims。
- **GPU 真实 run 未跑**；per-cell 显存/耗时/前向次数/cache 体积由脚本在运行时记录（`peak_gpu_memory_bytes`、`n_forwards`、`elapsed_sec`），本任务不产出这些数字。
- **E2 M0** 复用 `audit_2x2_A11_s*`，仅指纹核验，**不重跑**。
- 未恢复 P2/P3/P4；不触碰封存 v2.1 test 做调参；不把 mock 数字当证据。

## 规格歧义 / 需要 PI / 科学家裁决（不自行“修正”实验设计）

1. **head_perm 作用于校准侧还是仅评测侧？** 方案 §4 E1 说“置换只作用于 teacher 缓存”，未逐字写明 train vs eval。C2（per-head 必失败）+ C3（linear_fw 能恢复置换）自洽要求 **train+eval teacher 同置换**。本实现选择一致置换；π 向量写 `config.json`。**待裁决**。
2. **head_perm 置换方向** `permuted[i]=orig[π[i]]`（vs `orig[i]=permuted[π[i]]`）。任一 derangement 均破坏对齐、full-width 可恢复；记录 π。**待裁决**是否固定方向。
3. **derangement 算法**：seeded `rng.permutation` 拒绝固定点，确定性；三个 C2/C3 置换 `head_perm_seed∈{0,1,2}`。**待裁决**是否要求特定生成器。
4. **λ=cv 网格**：方案未给 `--lam cv` 网格；**复用 prereg M3 冻结网格 {1e-5,1e-4,1e-3,1e-2,1e-1,1}**。**待裁决**。
5. **CV 选择标准**：未指定；用 held-out **重构 SSE** 最小。family→fold 用 seeded shuffle round-robin。**待裁决**。
6. **截距岭惩罚**：`linear_fw` 含截距；本实现与 `readkv.mapper.base.ridge_solve` 一致——**截距列也计入 λ||M||²**。**待裁决**是否不惩罚截距。
7. **cond>1e8 处理**：记录条件数/有效秩/最小最大特征值；`auto` 改 SVD/对偶求解并记 `solver`；本实现**不**改 dtype、不与主结果混算。**待裁决**是否需要中心化/标准化（方案提“先做中心化/标准化或改用对偶(SVD)形式”）。
8. **`--control identity` 语义**：方案 §11 列出 `identity` 但未细定。本实现=**不拟合 mapper、teacher 缓存原样 passthrough**（仍 re-RoPE 注入）；始终另做 Self/Identity 锚点审计。**待裁决**。
9. **n-train 分层**：“分层子采样，固定 seed”；本实现按 `template_family` 分层、largest-remainder、seeded。**待裁决**分层键。
10. **M5 shuffled_target 细节**：对齐规则已按方案；但**目标 derangement seed** 用 `--seed`；“同长度类”定义=**精确 token_len**；“不足 10 对”=同长度类文档数 <10；fallback `row_shuffle` 全局行打乱。**待裁决**。
11. **M6 layer_perm seed**：方案“固定 seed”未给独立参数；本实现用 `--seed`；层置换（非 derangement）；train+eval 一致。**待裁决**。
12. **E5 drop-overlap 匹配**：**精确字符串（strip）匹配**；query/doc/entity；entity=**候选串**（candidate_A/B）。方案未细定“出现在”/“共享任一候选实体”；是否归一化/抽取实体/子串匹配**待裁决**。`n_drop_*` 由 CPU 脚本统计并入 metrics。
13. **E5 `drop_entity`/`drop_all` <30 训练对**：置 `sample_insufficient` / `descriptive_only`，不进主判定（不自行决策）。**待裁决**（方案已给判据，实现仅标记）。
14. **R² 数据来源**：§3.2 无 R² 字段；逐层逐通道 R² 在**校准集(train)**上计算，随 `metrics`/`config` 输出，analysis 从 run artifact 读取；**不是从 scores.jsonl 重算**。R² 定义按方案 `1−||Y−Ŷ||_F²/||Y−Ȳ||_F²`。**待裁决**是否需 val R²。
15. **`params` 口径**：affine_per_head 每 head 每通道 (128×128+128)=16512；ridge_per_head 128×128=16384；linear_fw 每层每通道 (1024×1024+1024)=1049600（总 ≈58.8M）。control=identity=0。**待裁决**。
16. **arm 命名**：emit `arm=self` + `arm=joint`（transferred）；`control` 单列；E4 `arm=self`/`arm=joint`。**待裁决**（方案 §3.2 不枚举 arm 取值）。
17. **token_len vs cache_seq_len**：`token_len`=student tokenizer `add_special_tokens=False` 长度；`cache_seq_len`=实际注入 cache 长度；两者通常相等。**待裁决**。
18. **`g_self` / D_self**：单文档 g=logit(A)−logit(B)=logP(A)−logP(B)；`D_self=g_self_A−g_self_B`；`evaluable=|D_self|>0.1`；F5 "A/B" 双正确。与 readkv `PairCFRecord` 口径一致。**correct_doc/pred/dual** 为重实现（readkv 既有 `_pick` 的 `label.startswith("A") and label.startswith("B")` 对 "A/B" 不生效，本实现显式处理 F5）。**待裁决**。
19. **`--lam cv` for `control=shuffled_target`/`head_perm`**：CV 在对应变换后的校准集上做；M5/M6 不要求 cv。**待裁决**。
20. **`note` 字段**自由文本；`target_mode=`、`cv_lam=`、`drop_overlap=`、`sample_insufficient`、`zero_re_prefill=true` 等进 `note`。**待裁决**是否要结构化。
21. **`--n-train` 默认**：null=不子采样（全 train）；M4 的 120 复用 M0；n-train=120 无操作。**待裁决**。
22. **E4 `--train`**：默认 `data/audit_2x2/fixed/train_seed{seed}.jsonl`；**强制**在 `data/audit_2x2/fixed/` 下；拒绝 sealed/test；不暴露调参。**待裁决**。
23. **E4 Self 锚点共享**：本 run 内每 pair 只算一次；写 `self_anchor.jsonl`；若 `<reports_root>/sealed_self_anchor.jsonl` 已存在则复用；analysis 取第一份重复展示。方案“共享…只算一次”具体跨进程机制**待裁决**。
24. **`--drop-overlap` + `--n-train` 顺序**：先 drop-overlap 再分层子采样。**待裁决**。
25. **`--fit-from-cache`**：CPU-only；读 `train_pairs.jsonl/val_pairs.jsonl` + raw npz；应用 drop-overlap/n-train/control；保存 `mapper_state.npz`+`.json`；不评分；train/val 参数可省。**待裁决**。
26. **`--score-state`**：载入 `mapper_state.npz`+`.json`；不重拟合；GPU 评分；`--train` 可省；**eval-time control 应与拟合 control 一致**（操作者责任）。**待裁决**。
27. **`--dump-caches`**：dump raw（未应用 control）；key `<split>__<pair>__<side>__<role>`；train/val pairs + `cache_manifest.json`。**待裁决**。

## 不能做的事（已遵守）

- 不运行任何 GPU 实验 / smoke / 训练；仅 CPU 单测 + CPU 自检（产物写临时目录，不写 `data/`、`reports/runs/`、`reports/_non_authoritative/` 实际 run）。
- 不写 `configs/prereg/**`、`docs/protocol.md`、`data/**`、`reports/runs/**`；不改冻结判据/seed/λ/阈值；不按预期结果设计；不做科学判断；mock/合成数字不作证据。
