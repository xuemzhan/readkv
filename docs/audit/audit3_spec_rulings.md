# audit3 规格歧义裁决（27 项，scientist 裁决）

**日期**：2026-12-02
**角色**：readkv 科学家（scientist）。**只写本文件**，不改任何冻结判据、不改 `src/**`、不改 `configs/prereg/**`、不跑实验、不产生数字。
**判据来源（已读取确认）**：
- `docs/audit/GPU_experiment_plan_audit2.md`（audit3 方案 §3/§4/§5/§6/§7/§11；§4 E1 C1–C3、§4 E2 M0–M6 + 样本量核查、§4 E5、§3.5 技术门、§3.2 schema）
- `configs/prereg/gpu_followup_v4.0.yaml`（**已冻结 frozen=true, frozen_on=2026-12-02, frozen_by real PI D10+D11**；invariants/E1–E5/interpretation/stop_rules 逐字；判据不得动）
- `docs/protocol.md`（V2.0：g/D_self/E_CF/τ、evaluable+coverage、F5、§4.4 错配/无信息、§5.2 四臂、§9 预注册、§10 贡献门槛、§2 严格 zero re-prefill + Oracle 仅离线/训练期）
- `src/readkv/mapper/audit3.py`（实现：`derangement` seeded `default_rng`+拒绝固定点、`apply_head_permutation permuted[i]=orig[perm[i]]`、K/V 同置换、teacher-only、ridge 惩罚截距列、`cond>1e8→SVD 对偶`、`LAM_GRID`=M3 冻结网格、`select_lam_cv` family-grouped 5-fold + held-out 重构 SSE + tie→小 λ）
- `src/readkv/mapper/base.py`（`ridge_solve`：`gram + λI`，含 `affine_design` 追加常数列也计入 λ；`affine_design`）
- `src/readkv/evaluate/counterfactual.py`（`_single_cache_g`、`response_difference`、`counterfactual_error`、`_pick`、`PairCFRecord`、`summarize_cf`、`dual_correct`、`must_flip`、`evaluable`）

**verdict 取值**：`必须改实现` / `默认可接受` / `需PI裁决`。
每项一句「理由」+ 一句「是否影响 C1/C2/C3 或主端点科学解释」。
**诚实边界**：`reports/**` 与 `experiments/**` 不可读；凡依赖工程师摘要、无法对照 frozen 文本的子项，明确标注「需工程师落地核对，不改变 scientist 结论」。

**关键交叉验证（已实际读到代码）**：
- `base.ridge_solve`：`gram = x.T @ x + lam*np.eye(x.shape[1])`，x 已 `affine_design` 追加常数列 → **截距列计入 λ||M||²**（item 6）。
- `audit3.ridge_solve_fullwidth`：`reg = gram + λI`，docstring「截距列（全1）同样计入岭惩罚（与 readkv.mapper.base.ridge_solve 一致）」；`_ridge_fw_solve_light` 同；`_svd_ridge_solve` `M=V(S/(S²+λ))UᵀY`（与 `(XᵀX+λI)^{-1}XᵀY` 等价，含截距、nullspace→0）。
- `counterfactual._pick`（**readkv 既有，存在死分支**，lines 196–203）：
  `label=correct.strip().upper(); if label.startswith("A") and label.startswith("B"): return True; expected = 0 if label.startswith("A") else 1; return idx==expected`。
  字符串**不可能同时以 'A' 和 'B' 开头** → `startswith("A") and startswith("B")` **永不为真**；对 F5 标签 `"A/B"`，`startswith("A")=True` → `expected=0` → 只查 `idx==0`（correct_A 侧），**不实现「A/B 双正确」**。readkv 的 `PairCFRecord.compute` 直接调用 `_pick`（self/trans × A/B）。item 18 所说 audit3「重实现 + 显式处理 F5」若属实则 audit3 不受影响，但 **readkv 核心 `_pick` 本身仍有 bug**。
- `PairCFRecord`：`evaluable = abs(d_self) > self_threshold`，`self_threshold` **默认 1e-3**；`summarize_cf(self_threshold=1e-3)`；`dual_correct=trans_A and trans_B`；`must_flip`；`flip_consistency` 仅在 `evaluable` 时计入。**readkv 核心阈值=1e-3，而 item 18 口径=|D_self|>0.1**，二者需核对/冻结。
- `g`：`_single_cache_g = logp[a_idx]-logp[b_idx]`，log-softmax 差 = `logit(A)-logit(B)=logP(A)-logP(B)`（单 token A/B，同一生成位置，固定候选索引 0/1）。
- `D_self=g_self_A-g_self_B`；`D_trans=g_trans_A-g_trans_B`；`E_CF=|D_trans-D_self|`；`normalized_E_CF=|D_trans-D_self|/(|D_self|+τ)`，`τ` 只从 val 固定、不可按 test 调（protocol §4.1）。
- `docs/protocol.md §3.3`：F5 表层等价=**不应翻转的负控制**，**不计入必须翻转的成功率分母**；`dual_correct`=两文档分别答对比例（**不是 flip success**）；`flip_consistency=sign(D_trans)==sign(D_self)` 在 evaluable 子集。
- `docs/protocol.md §2` + `§4.4` + `§5.2`：C_S(d) **仅离线训练参考/评测锚点/Oracle 诊断，绝不进入严格 zero re-prefill 推理路径**；**Joint（映射教师 K/V）为唯一主方法严格零重 Prefill 路径**；Self/Identity/K-only/V-only/Full-Prefill 为锚点/Oracle，**不计作可部署**；仅对 Joint 主报告。
- `audit3.apply_head_permutation`：`permuted[i]=orig[perm[i]]`，K/V 同置换，所有层同一 π，**teacher only**，`meta["head_perm"]` 记录 π。
- `audit3.derangement`：`np.random.default_rng(seed)`，`rng.permutation(n)` 循环拒绝任意 `perm[i]==i`，确定性；n<2 抛错。
- `audit3.permutation`（layer_perm 用）：`default_rng(seed).permutation(n)`，**允许不动点**（非 derangement）。
- `audit3.assign_family_folds`：family 排序 + seeded shuffle + round-robin 平衡，seed=0。
- `audit3.select_lam_cv`：`min(cv_scores, key=(cv_sse, lam))` → **tie→小 λ**。
- `audit3.reconstruction_r2_per_channel` + `reconstruction_r2`：`1−SS_res/SS_tot`，SS_tot 用列均值 Ȳ，**逐层逐通道**，K/V 分别，报 median + min；**§3.2 无 R² 字段**；docstring 指向 §6 `1−‖Y−Ŷ‖²_F/‖Y−Ȳ‖²_F`。
- prereg logging required_fields（逐字）含 `token_len_A/B, cache_seq_len_A/B, arm, control, head_perm_seed, n_train_pairs, params, lam, mapper, note, evaluable, ...`；`zero_re_prefill=true` invariant + technical_gate「Self/Identity anchor, zero re-prefill, K/V capture, position offset, sample order audited」。
- prereg E1 `head_perm_rule`：「fixed derangement of the 8 KV heads (no fixed point), same across layers; **teacher cache only**; permutation vector logged in config.json」；C1 λ=1e-3 teacher=student 0.6B machinery control「not a paper result」；C2 λ=1e-3；C3 linear_fw；C1 R²≥0.98 & max|E_CF|≤0.5 & Joint dual≥Self−0.03；C2 dual≤0.30；C3 per-layer R²≥0.95 & dual≥0.55。
- prereg M3 `lam_grid=[1e-5,1e-4,1e-3,1e-2,1e-1,1.0]`；M1/M2「family-grouped CV within calibration」+「CV-selected; oracle-lambda reported as diagnostic only」；M1「per-layer per-channel 1024→1024 ridge with intercept」；M2「no intercept」；M4 n_train {30,60,120} 120 reuse M0；M5 target「another document's cache, fixed derangement」；M6「fixed permutation」。
- prereg `no_post_hoc`；`exploratory_rule`；E4 registration/single-look；E4 sealed-only「not used for tuning」；`sealed_test` invariant；E5 V1–V4 + insufficient `<30`；`n_drop` 命中对数 CPU 脚本。
- **plan §4 E5 drop_doc 原文「删除任一文档串与 val 相同的训练对」；drop_entity「与 val 共享任一候选实体」；drop_query「删除查询串出现在 val 的训练对」+「命中对数须先由 CPU 脚本统计」**；prereg V2「sharing a verbatim context with val」、V1「query occurs in val」、V3「sharing any candidate entity with val」。
- **plan §4 M5 原文「同一长度类不足 10 对时，退化为'全局行打乱'」**；prereg M5 无此数字；item 10 自陈 engineer「同长度类文档数 <10」；`audit3.SHUFFLED_TARGET_MIN_LENGTH_CLASS=10` 对 `doc_lengths`（文档）计数。**注意 plan 说「不足 10 对」(pairs)，实现计文档数**（见 item 10）。

---

## 裁决总览

| # | 主题 | verdict |
|---|---|---|
| 1 | head_perm 作用于校准侧还是仅评测侧 | 默认可接受 |
| 2 | 置换方向 permuted[i]=orig[π[i]] vs orig[i]=permuted[π[i]] | 默认可接受 |
| 3 | derangement 生成器 | 默认可接受 |
| 4 | λ=cv 网格 | 默认可接受 |
| 5 | CV 选择标准 | 默认可接受 |
| 6 | 截距岭惩罚 | 默认可接受 |
| 7 | cond>1e8 处理 / 中心化标准化 | 默认可接受 |
| 8 | --control identity 语义 | 默认可接受 |
| 9 | n-train 分层键 | 默认可接受 |
| 10 | M5 shuffled_target 细节 | 默认可接受（附 1 处口径警示） |
| 11 | M6 layer_perm seed | 默认可接受 |
| 12 | E5 drop-overlap 匹配 | 默认可接受 |
| 13 | E5 drop_entity/drop_all <30 | 默认可接受 |
| 14 | R² 数据来源 | 默认可接受（附 val-R² 建议） |
| 15 | params 口径 | 默认可接受 |
| 16 | arm 命名 | 默认可接受（附 §5.2 四臂警示） |
| 17 | token_len vs cache_seq_len | 默认可接受 |
| 18 | g_self / D_self / evaluable / F5 | **必须改实现**（readkv `_pick` 死分支 + 0.1 vs 1e-3 需核对；audit3 重实现本身正确） |
| 19 | --lam cv for head_perm/shuffled_target | 默认可接受 |
| 20 | note 字段 | 默认可接受（附结构化建议） |
| 21 | --n-train 默认 / M4 120 复用 | 默认可接受 |
| 22 | E4 --train | 默认可接受（**E4 注册/确证/sealed 一次性见文末 PI 清单**） |
| 23 | E4 Self 锚点共享 | 默认可接受（附 hash 绑定建议；见文末 PI 清单） |
| 24 | drop-overlap + n-train 顺序 | 默认可接受 |
| 25 | --fit-from-cache | 默认可接受（zero re-prefill 成立） |
| 26 | --score-state | 默认可接受（附强制一致性校验建议） |
| 27 | --dump-caches | 默认可接受 |

**26 项 默认可接受；1 项（item 18）必须改实现；0 项在本文档内自行拍板 PI 级问题——需 PI 的清单见文末。**

---

## 逐项裁决

### 1. head_perm 作用于校准侧还是仅评测侧？
- **verdict：默认可接受**
- 理由：frozen prereg `head_perm_rule` 只规定「permute teacher cache, **not** student; log π」并未禁止校准侧；而 C3（head_perm+linear_fw 期望 per-layer R²≥0.95 & dual≥0.55）**要求在训练集看到同一置换的 teacher→student 配对**才能学到 π⁻¹；eval-only 会让全宽无法从训练恢复 π、C3 必败（与 item1 提示、plan §4 E1 判据「C1 过、C2 失败、C3 不过→全宽实现不足」一致）；同一固定 π 同时作用于 train+eval 的 teacher 缓存、student 不动，是**唯一自洽解**。
- 影响：**直接决定 C2（per-head 必失败）与 C3（full-width 能恢复 π）**；不影响 C1（control=none）；C3 过才支持 plan branch B「失败是 per-head 分解/条件数，而非线性族」，选错会把实现 bug 误判为「全宽实现不足」→ **C1 失败/C3 不过属 pipeline 缺陷 D_pipeline 分支，仍不放行主端点**。π 必须写 `config.json`（frozen 要求），zero re-prefill 不受影响（仅 teacher 缓存被动改、student 不动）。

### 2. 置换方向 permuted[i]=orig[π[i]]（vs orig[i]=permuted[π[i]]）？
- **verdict：默认可接受**
- 理由：源码 `apply_head_permutation` 固定 `permuted[i]=orig[perm[i]]`；任意 **derangement** 都破坏 head 对应（C2），且 full-width 可学到其逆恢复（C3），plan 只要求记录 π 不规定方向；固定方向+记录 π 即足够可复现。C2/C3 不区分两种方向。
- 影响：对 C2/C3 **不改变科学含义**（破坏对齐 vs 可逆全宽恢复两者皆成）；不影响 C1 与主端点；要求把实际 π 向量（含方向约定）写入 `config.json` 以复现、不得事后改方向（no_post_hoc）。

### 3. derangement 算法 / 三个 head_perm_seed ∈ {0,1,2}？
- **verdict：默认可接受**
- 理由：frozen prereg 只要求「8 KV heads fixed derangement no fixed point, same across layers, head_perm_seed∈{0,1,2}, π logged」，**不规定具体生成器**；`np.random.default_rng(seed)+permutation+reject fixed point` 确定性、可复现、seed=0/1/2 即 C2/C3 的 3 个置换；plan 明示逐层独立置换仅可选敏感性、不进主判定。
- 影响：不改变 C2/C3 科学意义（任何 derangement 都打破对齐、全宽可恢复）；不影响 C1/主端点；**n=8 + seed 0/1/2 的具体 π 必须落盘**，C2/C3 三个 seed 都要跑并逐 seed 报告（frozen per-seed）。

### 4. λ=cv 网格？
- **verdict：默认可接受**
- 理由：`audit3.LAM_GRID=(1e-5,1e-4,1e-3,1e-2,1e-1,1.0)` **逐字等于 frozen prereg M3 `lam_grid`**；plan §4 E2 给 M3 网格、§11 `--lam cv`；item 4 明确「复用 prereg M3 冻结网格，不新增值」；v4.0 已 frozen。**不得新增网格点、不得事后按 test 调**（no_post_hoc）。
- 影响：λ 选择直接作用于 **M1（linear_fw，主次端点 dual/L/R²）与 M2/M3/C3 数字**；冻结网格保证可比 + 不泄漏；**C1 λ=1e-3、C2 λ=1e-3、C2/C3 固定项不被 cv 覆盖**；hint 成立。CV 只用 calibration（见 item 5）。

### 5. CV 选择标准 / family→fold？
- **verdict：默认可接受**
- 理由：frozen prereg 规定「family-grouped CV within calibration」+ 冻结 grid，**未规定 CV 得分**；选 **held-out 重构 SSE 最小** 与 ridge 闭式目标 + C3 的 reconstruction-R² 一致、只用 calibration、无 test 泄漏、确定性；`assign_family_folds`（family 排序+seeded shuffle+round-robin 平衡，seed=0）保证 family-grouped；`tie→小 λ` 保守。**oracle λ 仅诊断、不得进入报告主结果**（prereg「oracle-lambda reported as diagnostic only」；M3 判据要求报 CV-λ 与 oracle-λ 差距）。
- 影响：影响 **M1/M2 选出的 λ→dual** 与 **C3 是否过**；**C1/C2（λ=1e-3 固定）不受影响**；不改变 frozen 阈值；**已写入代码+docstring、不改 test**，满足 no_post_hoc；fold 分组用 `template_family`（与 §4.5 cluster 一致）。
- 警示：**protocol「R² 不等于任务质量」**——reconstruction-SSE-CV 是 λ 的代理，主端点仍 Joint dual + L；建议 PI 在结果前确认本准则已视为冻结（本裁决即为该确认，**仍建议 PI 备案**）。

### 6. 截距岭惩罚？
- **verdict：默认可接受**
- 理由：frozen prereg M1「1024→1024 ridge **with intercept**」、M2「**no intercept**」；readkv `base.ridge_solve` `gram+λI` 对 `affine_design` 追加常数列**也计入 λ||M||²**；`audit3.ridge_solve_fullwidth` 与 `_ridge_fw_solve_light` 同、docstring 明确；与 readkv 一致；plan 未要求不惩罚截距。**不惩罚截距是另一种合法岭变体但未被 frozen 要求**。
- 影响：对 **M1 全宽**轻微收缩截距；C1（teacher=student, λ=1e-3 恢复 identity）、C2（per-head 必失败）、C3（恢复置换矩阵，元素 0/1 + 截距 0；λ→小/ cv）**科学结论不变**；M1 N/d≈5–8 + cond 风险由 item7 兜底；M2 无截距对比仍干净。**不改 frozen 判据**。

### 7. cond(XᵀX)>1e8 处理？是否需中心化/标准化？
- **verdict：默认可接受**
- 理由：plan §4 E2 样本量核查**明文**：必须报每层 **cond、effective rank、XᵀX 最小/最大特征值**；**cond>1e8 → 先中心化/标准化 *或* 改对偶(SVD)形式 + 注明求解方式**；`audit3.matrix_diagnostics` + `ridge_solve_fullwidth(solver="auto")` 在 `cond>1e8 或非有限 或 gram 求解失败` 时改 **SVD 对偶 `M=V(S/(S²+λ))UᵀY` + 记录 solver**，**不改 dtype、不与主结果混算**，**`cond_over_1e8` 单列**；选 **SVD 对偶（满足 OR 分支）而非中心化**是合法实现选择；M1 N/d≈5–8、1024 维、头间高相关正是该保护的目标。
- 影响：保护 **M1 全宽（58.8M 参数）数值正确性→C3/M1 R² 与 dual**；C1/C2 per-head 128 维通常良态、不受影响；**求解方式必须落地记录 + SVD 结果不与 gram 结果静默混算 + 不改 dtype 与主结果混算**（frozen stop_rule「OOM/version mismatch→fix and re-gate; never change dtype and merge」）；plan「中心化/标准化或 SVD」二选一，本实现选 SVD。
- 警示：截距列未标准化 + raw cond 高时由 SVD 处理；仍要报 cond/effrank/特征值；**不得**因 SVD 而声称去掉了固有高相关。

### 8. --control identity 语义？
- **verdict：默认可接受**
- 理由：plan §11 列出 identity 但**未细定**；本实现=「**不拟合 mapper、teacher 缓存原样 passthrough（仍 re-RoPE 注入）**」+ **始终另做 Self/Identity 锚点审计**；**不读 C_S(d)**——严格 **zero re-prefill 硬约束不破坏**（protocol §2 C_S(d) 仅离线训练/锚点/Oracle，绝不进 Joint 推理图；Joint 仅映射教师 K/V）；与 `control=none`（拟合 mapper）区分。
- 影响：identity 是 teacher-only 基线/控制，**不是读学生缓存捷径**；**不影响 C1（control=none）/C2/C3（head_perm）**；不影响主端点（Joint 仍 teacher-only）；**Self/Identity anchor ≠ zero-re-prefill deployment**（§4.4/§5.2 锚点不计可部署）；hint 已确认。

### 9. n-train 分层键？
- **verdict：默认可接受**
- 理由：frozen prereg M4「n_train {30,60,120}, 分层子采样 固定 seed, 120 reuse M0」+`n_train_pairs`；plan §11「分层子采样，固定 seed」；protocol 训练/验证按 **template-family** 聚类、§4.5 family-cluster bootstrap；`audit3` 按 **`template_family`** + largest-remainder + seeded 分层抽取；**分层键未被 frozen 单独钉死**，template_family 最贴合聚类口径。
- 影响：作用于 **M4（n_train→dual，M4_rising 60→120 ≥5pp 判据）**；**C1/C2/C3 无 n-train**；不改 frozen 阈值；分层保证族覆盖 + 与 item5 fold + item24 order 一致；**M4 无 <30 规则**（E5 <30 见 item13；n=30 仍跑 M4 但按 frozen 功效报「不确定」、不得把不显著读成等价，protocol §4.5）。

### 10. M5 shuffled_target 细节？
- **verdict：默认可接受（附 1 处口径警示）**
- 理由：核心对齐与 frozen/plan 一致：目标 Y 取**同 split 另一文档**缓存、**固定 derangement**、**长度不同截断到较短**、**仅负控制不进主表**；fallback `row_shuffle`+`target_mode=row_shuffle`；**seed=--seed**；**“同长度类”=精确 token_len**；源码 `SHUFFLED_TARGET_MIN_LENGTH_CLASS=10`。M5 判据 dual≥0.30→STOP+查管线（M5 not at floor→stop_and_audit）。
- **口径警示**：**plan 原文「同一长度类不足 10 对」(pairs)，而实现/item10 计「同长度类文档数 <10」(documents)**；frozen prereg 未钉死此数。M5 为负控制（floor 检查），阈值细节次要，**但建议工程师核对是否应与 plan 的「10 对」对齐，或显式记录本选择；不改 frozen 判据、不可事后改**。
- 影响：M5 是**内容泄漏/拟合泄漏检测**（dual≥0.30→STOP，pipeline 缺陷 D_pipeline 分支）；**不影响 C1/C2/C3**；不改变主端点，仅作废/放行 E2。row_shuffle 与 shuffled_doc 两模式都仅负控制。

### 11. M6 layer_perm seed？
- **verdict：默认可接受**
- 理由：frozen prereg M6「fixed permutation」+plan「固定 seed」+§11 无独立参数；实现 `audit3.permutation(n_layers, seed=--seed)`、`default_rng`、**允许不动点（非 derangement，与 item3 head_perm 区分）**、teacher 层 re-key、**train+eval 一致**；π 记录。plan/prereg 未钉死具体 seed 来源。
- 影响：M6 是**层映射实现检测**（dual≥0.30→STOP+查 E1，pipeline 缺陷 D_pipeline 分支）；**不影响 C1/C2/C3 单独结论**但与 E1 联合查管线；不改变主端点，仅放行/作废 E2；train+eval 一致防实现歧义。

### 12. E5 drop-overlap 匹配口径？
- **verdict：默认可接受**
- 理由：frozen prereg V1–V4 + plan §4 E5 给核心语义：**drop_query「query occurs in val」、drop_doc「verbatim context/任一文档串与 val 相同」、drop_entity「sharing any candidate entity」、drop_all=并集；命中对数 CPU 脚本统计**；**不要求归一化/抽取实体/子串匹配**；实现「**精确字符串 strip 匹配**」+**entity=candidate 串 candidate_A/B**+`n_drop_*` CPU 统计+`drop_overlap=` 记录。exact-strip 保守（少删）、可复现、对齐「逐字/查询/实体重叠」。
- 影响：**直接影响 E5 判定**（drop_all/legacy_all 是否复现 A00、drop→clean vs ≥0.55 两分支、G_overlap 分支 G）；**不影响 C1/C2/C3**；不改 frozen E5 阈值（±1pp 复现 / +5pp clean / ≥0.55 not mechanism / <30 见 item13）；hint 已确认须与 §4 E5 对齐。
- 警示：若 entity 还需从文档**抽取实体**或匹配候选以外实体，当前 exact-candidate 会**低估删除**→偏向「重叠不是机制」；plan 说「共享任一候选实体」(candidate entity)，但 **protocol metadata 有 `entity set`**，**待工程师核对 entity 来源**；不改 frozen 判据。

### 13. E5 drop_entity/drop_all <30 训练对？
- **verdict：默认可接受**
- 理由：frozen prereg V3 note + **`insufficient`:「if V3 or V4 leaves <30 training pairs → descriptive only, excluded from the main verdict; conclusion stays not identified」** + plan §4 E5 drop_entity/drop_all <30「样本不足、不进主判定、conclusion not identified + note」；实现 `sample_insufficient`/`descriptive_only` **不自行决策**；hint 已确认。
- 影响：保护 **E5 主判定不被小样本污染**；drop_entity/drop_all <30 → **E5 保持「not identified」**、不能声称 overlap is/not mechanism（不能触发 G_overlap 分支）；**C1/C2/C3 不受影响**；**E5 前置 legacy_all 必复现 A00 ±1pp + <30 前置**先满足。

### 14. R² 数据来源 / 是否需 val R²？
- **verdict：默认可接受（附 val-R² 建议）**
- 理由：C1 R²≥0.98、C3 per-layer R²≥0.95 的口径 + §6「逐层逐通道 R²、report median+min、K/V 分别」；**§3.2 无 R² 字段**；`1−‖Y−Ŷ‖²_F/‖Y−Ȳ‖²_F`；**frozen prereg 未要求 val R²**；实现在**校准集 train** 逐层逐通道算、随 metrics/config 输出、analysis 读 artifact、**不从 scores.jsonl 重算**。
- 影响：C1/C3 **阈值落在 train-reconstruction R²** + 下游 dual（C1 val-dual≥Self−0.03；C3 val-dual≥0.55）联合；**C1 teacher=student 恢复 identity，train-R² 合理**；C3 恢复**已知精确置换**，train-R²≥0.95 + val-dual≥0.55 充分；**C1/C2/C3 仍需 val dual + E_CF 共同判**；**protocol「R² 不等于任务质量」**，不能用 R² 单独宣称信息正确利用。
- **建议（不改 frozen）**：额外报 **val R²** 诊断，尤其 C3 全宽 58.8M + N/d≈5–8 + cond 风险，train-R² 可能虚高；**不新增 frozen 判据**。

### 15. params 口径？
- **verdict：默认可接受**
- 理由：与源码 `sum(m.size)` + readkv 口径 + plan 一致：**affine_per_head 每 head 每通道 (128×128+128)=16,512**（含截距；K/V 各算；28 层×8 heads×2）；**ridge_per_head 每 head 每通道 128×128=16,384**（**无截距**；M2）；**linear_fw 每层每通道 (1024×1024+1024)=1,049,600，总 ≈58.8M**（28×2×1,049,600=58,777,600；plan「约 58.8M」）；**identity=0 / control=identity=0**；prereg 要求 `params`。
- 影响：**参数量用于 M1 成本披露 + E4 kd vs affine 公平比较（同参/同预算，protocol §6.2；contribution 门槛见 PI）**；**不改变 dual/E_CF 判据**；C1/C2/C3 不受影响；control head_perm/layer_perm/shuffled 不增参；identity 0。
- 警示：`readkv.mapper_cost`（n_layers×n_heads×(d²+d)，**不×2 K/V**）是 paper1 启发式，**与 audit3 实际 `sum(m.size)` 不同**，引用时勿混；hint 仅问口径，数值已核对。

### 16. arm 命名？
- **verdict：默认可接受（附 §5.2 四臂警示）**
- 理由：frozen prereg `arm` 必填但**不枚举取值**；plan §3.2 不枚举；实现 `arm=self` + `arm=joint`（transferred）、**control 单列**、E4 arm=self/arm=joint + 共享 Self anchor；protocol `arm`。
- 影响：**不影响 C1/C2/C3 或主端点**（主端点 Joint dual + Self anchor；E_CF/etc 与 arm 名无关）；命名不得与 protocol 四臂 `Self/K-only/V-only/Joint` 混淆。
- **警示（scientist 硬约束）**：protocol §4.2/§5.2 + 本角色要求 **K/V 四臂（Self/K-only/V-only/Joint）机制诊断**；**K-only/V-only 是 Oracle（用学生原生另一半 cache），仅离线机制、非严格 zero-re-prefill 可部署**；audit3 v4.0 E1/E2/E5 本身不强制 K-only/V-only cell，但**机制层证据 + `d_A/d_B` 分别诊断再比较差值（§5.3，不能把单文档注意力差错当反事实原因）**不可省；arm=self+joint 命名不替代四臂机制；**主贡献仍受 §10 + PI（见文末）**。

### 17. token_len vs cache_seq_len？
- **verdict：默认可接受**
- 理由：frozen prereg 分别要求 `token_len_A/B` + `cache_seq_len_A/B`；**token_len=student tokenizer `add_special_tokens=False` 长度**；**cache_seq_len=实际注入 cache 长度**；通常相等、不强制；protocol §3.4 tokenization 记录 + §3.1 同长度偏好 + F6 长度/位置控制；M5 截断用 token_len（item10）。
- 影响：两者都落地；**不改 C1/C2/C3/主端点**；不一致时须单列分层报告（防 RoPE/位置效应混淆，F6）；cache 位置审计 + zero re-prefill 审计需对照两者。

### 18. g_self / D_self / evaluable / F5 口径？
- **verdict：必须改实现**
- 理由：**g=logit(A)−logit(B)=logP(A|C,q)−logP(B|C,q)**（单 token A/B 同一生成位置固定候选索引；`_single_cache_g=logp[a]−logp[b]`=logit 差）；**D_self=g_self_A−g_self_B**；**E_CF=|D_trans−D_self|**；**evaluable=|D_self|>0.1**（frozen 阈值须明确；**readkv `PairCFRecord.self_threshold`/`summarize_cf` 默认=1e-3**，readkv 核心与本项 0.1 二者需核对/冻结；protocol §9「Self 有效样本阈值」须固定 + coverage 联合报）；**F5「A/B」双正确 = both-doc correctness（dual_correct=两文档都对），不是 flip success；F5 非翻转负控，不计入必须翻转分母；must_flip=False；`flip_consistency=sign(D_trans)==sign(D_self)` 仅在 evaluable**。audit3「重实现 correct_doc/pred/dual 显式处理 F5」若属实则 audit3 语义正确——**但 readkv 核心 `_pick` 存在死分支 bug**：`label.startswith("A") and label.startswith("B")` **永不为真**，对 `"A/B"` `startswith("A")=True→expected=0` 只查 correct-A 侧，**不实现 A/B 双正确**。
- **必须改实现**：(a) 工程师修 readkv `_pick`（F5 `"A/B"`/含 A&B → 两候选都对、两 doc 分别判 + 不入 flip 分母；或确认 audit3 完全隔离不走 readkv `_pick`）；(b) 核对 audit3 重实现 `evaluable` 阈值 **0.1 vs readkv 1e-3**，二选一并**冻结**；(c) `must_flip`/F5 处理确认。scientist 不能写 `src/**`，由 engineer 实现；**本项不改 frozen prereg**。
- 影响：**直接影响主端点 Joint dual + Self anchor + E_CF + flip_consistency + evaluable/coverage 子集 + F5 负控**；**C1（teacher=student 恢复 identity，Joint dual≥Self−0.03，F5 不破坏）**、C2（per-head 必失败地板）、C3（全宽恢复 π）**的判读都依赖 dual/evaluable 正确**；错判 F5/阈值会污染 C1 与主结果；hint「F5=both-doc correctness 非 flip success；readkv._pick 死分支」已确认。
- 另：protocol「仅降低 E_CF 不保证信息正确利用；须联合报双向成功率 + 方向一致率 + evaluable coverage + 与无信息控制组差距」；**F5 不计翻转成功**；**不把 E_CF 单独下降当信息正确利用**。

### 19. --lam cv for control=shuffled_target / head_perm？
- **verdict：默认可接受**
- 理由：`--lam cv` 在**对应 control-transformed 校准集**（head_perm 置换后 teacher、shuffled_target 重排后 Y、layer_perm re-key 后 teacher）上做 family-grouped CV（item4/5）；置换/重排是**已知合成变换、不引入外部信息/不读 C_S(d) 推理**，无额外泄漏；**M5/M6 不要求 cv**（固定 λ 如 1e-3/默认）；frozen **C1/C2 λ=1e-3**；**C3 本身即 head_perm+linear_fw，若 `--lam cv` 则 CV 在置换后 calibration**（plan §11 C3 例）。
- 影响：影响 **C3（head_perm+linear_fw）** 选 λ→R²/dual、M5/M6 数字；**C1/C2 λ=1e-3 固定不受**；no_post_hoc；CV 仅 calibration。

### 20. note 字段？
- **verdict：默认可接受（附结构化建议）**
- 理由：frozen `note` 必填自由文本；本实现把 `target_mode=`/`cv_lam=`/`drop_overlap=`/`sample_insufficient`/`zero_re_prefill=true` 写入 note；核心数值字段（lam/control/mapper/...）已分列；plan 未要求结构化。
- 影响：**不改 C1/C2/C3/主端点**；可复现性受益；**建议额外输出结构化字段**（target_mode/cv_lam/drop_overlap/sample_insufficient/zero_re_prefill/target π/π layer/folds）便于 analysis 不解析自由文本（非破坏）；**zero_re_prefill 仍由 invariant+technical_gate 独立审计，不只靠 note**。

### 21. --n-train 默认 / M4 120 复用 M0？
- **verdict：默认可接受**
- 理由：frozen prereg M0/M4 +§11；**default=null=不子采样（全 train）**；**M4 的 120 复用 M0**；**n-train=120 no-op**；M0 复用 authoritative A11 **仅在指纹核验后**（model/tokenizer/data/code sha256，no rerun）。
- 影响：M4 n_train=120 与 M0 同结果（须 M0 指纹核验）；**C1/C2/C3 不涉 n-train**；不改 frozen M4 判据（M4_rising 60→120 ≥5pp）；n-train=30/60 分层 item9 + item24。

### 22. E4 --train？
- **verdict：默认可接受（E4 注册/确证/sealed 见文末 PI 清单）**
- 理由：frozen prereg E4「**sealed 只评测、不调参、不用于训练、single look**」+§11 kd/affine 固定 train 拟合、sealed 仅评测 +`sealed_test` invariant；实现 `--train` **默认 `data/audit_2x2/fixed/train_seed{seed}.jsonl`、强制在 `data/audit_2x2/fixed/` 下、拒绝 sealed/test、不暴露调参**；E4 评测走 sealed manifest（plan §3.5 `sealed_eval_gpu.py --manifest ... --prereg-hash`，哈希不符拒绝）。
- 影响：**保护 E4 唯一确证性 + no_post_hoc**；**C1/C2/C3（E1 非 E4、用 fixed 数据）不受**；**E4 主端点（kd−affine dual）与 sealed 结论的科学效力依赖此**；**不改 frozen 判据**。
- **PI 清单**：E4 是否宣称 **confirmatory** 需 **OSF/AsPredicted 外部注册 + prereg-hash + 数据 hash + 单次性**（见文末）。

### 23. E4 Self 锚点共享？
- **verdict：默认可接受（附 hash 绑定建议；见文末 PI 清单）**
- 理由：frozen prereg E4「one shared Self anchor; Self not mapper-dependent; computed once; shown repeated in table」+plan「只算一次」；**Self 不依赖 mapper、不重算 scoring、analysis 显示首份**；实现本 run 内每 pair 一次→`self_anchor.jsonl`→**若 `reports_root/sealed_self_anchor.jsonl` 已存在则复用**；跨进程机制 plan 未钉死、prereg 只要求 shared-once。hint「Self 锚点只算一次」。
- 影响：**不改 E4 主端点（Self 锚点用于 L/flip 对照 + 复现）**；**C1/C2/C3 不受**；避免重复计算/不一致。
- **建议**：复用 `sealed_self_anchor.jsonl` 时**绑定 sealed manifest hash + scoring config + zero_re_prefill + model/tokenizer sha + run 未二次看结果**，**不得因结果回调**（E4 single-look + no_post_hoc）；**非用于调参**。
- **PI 清单**：Self 锚点 + E4 sealed 一次性评测**不**改 frozen；E4 确证性见文末。

### 24. --drop-overlap + --n-train 顺序？
- **verdict：默认可接受**
- 理由：**先 drop-overlap 再分层子采样（item9）**；frozen E5 drop 变体独立、plan E5 drop→拟合；**先去污染再抽样**保证有效样本量 + 与 <30 判定（item13）一致。
- 影响：**E5 有效训练对数/<30 判定**正确；**C1/C2/C3 不受**；不改 frozen E5 阈值；M4 + E5 组合时顺序确定。

### 25. --fit-from-cache？
- **verdict：默认可接受（zero re-prefill 成立）**
- 理由：frozen §3.5 + plan §4 E5「--dump-caches + --fit-from-cache CPU + --score-state GPU」；**CPU-only**；读 `train_pairs.jsonl`/`val_pairs.jsonl`+**raw npz**（item27 未应用 control 的 dump）；应用 drop-overlap/n-train/control；**保存 `mapper_state.npz`+.json；不评分；train/val 可省**；**离线读 C_S(d) 用于拟合 reference 允许**（protocol §2：C_S(d) 仅离线训练，**绝不进 zero-re-prefill 推理路径**）；scoring 时只用映射教师 K/V + re-RoPE 注入。
- 影响：**不破坏严格 zero re-prefill**；C1/C2/C3/主端点不受；E5 5 变体共享一次 prefill；**dump raw + fit 应用 control + score 对应一致**（item26/27）。

### 26. --score-state？
- **verdict：默认可接受（附强制一致性校验建议）**
- 理由：frozen §3.5；**载入 `mapper_state.npz`+.json、不重拟合、GPU 评分、--train 可省**；item 自陈「**eval-time control 应与拟合 control 一致（操作者责任）**」；plan「--score-state 载入已拟合 state 在 GPU 评分」。
- 影响：**不破坏 zero re-prefill**；C1/C2/C3/E5 主端点依赖 scoring 与 fitted control 一致；不改 frozen。
- **建议**：把 `control`+`mapper`+`lam`+π(+layer_perm)+`n_train`+`drop_overlap`+`fit-from-cache 来源` 写进 `mapper_state`，**score-state 启动时交叉核对并在不匹配时报错**（而非仅靠操作者），防静默污染主结果 + no_post_hoc；scientist 不写 src。

### 27. --dump-caches？
- **verdict：默认可接受**
- 理由：frozen §3.5 + plan E5；**dump raw（未应用 control）**；**key `<split>__<pair>__<side>__<role>`**；train/val pairs + **`cache_manifest.json`**（hash/shape/位置/RoPE/层映射 + 样本 hash，protocol §9 记录 teacher/student/mapped shape + RoPE + 层映射）；control 在 fit/score 时应用（item25/26）。
- 影响：**不破坏 zero re-prefill**；C1/C2/C3/主端点不受；保证 E5 变体共享 prefill + 可离线复现 + control 不被预先污染 dump；**不把 Oracle C_S(d) 注入推理图**。

---

## 【必须改实现】清单

1. **item 18 — readkv 核心 `_pick` F5 死分支**（`src/readkv/evaluate/counterfactual.py` lines 196–203，**scientist 不能写 src；由 engineer 改**）：
   - `if label.startswith("A") and label.startswith("B")` **永不为真**；对 F5 `"A/B"` `startswith("A")=True→expected=0` 只查 correct-A 侧，**不实现 A/B 双正确**。
   - 修正：F5 `"A/B"`（或同时含 A&B 正确）→ **两候选都对、两 doc 分别判 correct**；`must_flip=False`；**F5 不计入翻转成功率分母**（protocol §3.3）；**F5 仍计入全体指标 + evaluable coverage**（不静默剔除）。
   - readkv `PairCFRecord.compute` 走 `_pick`，修后或确认 audit3 完全隔离不调 readkv `_pick`。
2. **item 18 — `evaluable` 阈值核对/冻结**：audit3 口径 `|D_self|>0.1` vs readkv 核心 `PairCFRecord.self_threshold=1e-3`/`summarize_cf=1e-3`。二选一并**冻结**；**`evaluable` 子集 + `flip_consistency` + `coverage` 联合报**（protocol §4.1/§4.3；frozen §9）；不与 test 调。
3. **item 18 — `must_flip`/F5 + both-doc correctness**：确认 audit3 重实现不误把 F5 计入 flip 分母、不把 `dual_correct` 与 flip 混用。
   - **C1/C2/C3 + 主端点影响**：item18 错判会污染 C1（恢复 identity 的 dual/evaluable）、C2 地板、C3 恢复、Joint dual 主端点；F5 是非翻转负控。

> 除上述 item 18，**其余 1–17、19–27 在 scientist 可见范围内与 frozen prereg + plan + protocol + 源码一致，判 默认可接受**；但以下「警示」须工程师落地核对（不改 frozen 判据、不计 scientist verdict 变更）：item10 <10-对 vs <10-doc 口径；item12 entity 来源/抽取；item14 val-R² 建议；item15 `mapper_cost` vs `sum(m.size)`；item16 K-only/V-only 四臂；item20 结构化字段；item23 hash 绑定；item26 一致性强校验。

---

## 【需PI裁决】清单（scientist 不自行拍板）

下列**不属于 1–27 的机制裁决**，且/或**涉及贡献表述 / 外部注册 / Go-No-Go**；本角色**不改冻结判据、不自行拍板**，转 PI：

1. **贡献表述**（protocol §10；prereg invariants `contribution_1/2/3 withdrawn/withheld`、`no method claim`、`P2/P3/P4 cancelled`、`contributes_to`）：C1/C2/C3 + E1–E5 任何结果**如何写进论文、是否触发 branch A–G（plan §7 / prereg interpretation）**由 PI 在结果后裁；**本文档不授予任何新贡献**。
2. **E4 external registration / “confirmatory” 措辞**（plan E4 §5/§8/§11；prereg E4 `registration`、`single_look`、stop_rule「E4 registration not completed→no confirmatory wording; E4 becomes exploratory」；frozen `requires`「external registration only if E4 is claimed as confirmatory」）：是否 OSF/AsPredicted、prereg-hash、custodian、acceptance_gate（骨架交集 0、逐字/查询/实体交集 0、候选互异+gold 100%、≥10/结构 24 族、practice dry-run、manifest hash、read-only）、**是否称 confirmatory**、若来不及注册**降级 exploratory**——**PI**。
3. **Go-No-Go**（plan §4 判据 G0–G5、§7 branch、§8 stop rules；prereg `interpretation`/`stop_rules`）：C1 失败→STOP；M5/M6 not floor→STOP；C3 失败→restrict H3；branch A–G 触发；预算>12h 缩 seed；**是否进入 G1/G2/G3/G4/G5**——**PI**；**C1 不过→不跑 E2–E5 + suspend failure-boundary**（frozen）。本文档只给规格裁决，**不替 PI 给 Go/No-Go**。
4. **item 10 微口径**（若工程师无法对齐 plan「10 对」vs 实现「文档数<10」）：negative control 阈值已确认不影响 C1/C2/C3/主端点，但 **frozen 文本未钉死**，建议 PI 备案，**不单独升格为 MUST-change**。
5. **item 5 CV 准则备案**：frozen prereg 未显式钉死 CV 得分；本裁决定为「held-out reconstruction SSE + tie→小 λ + family-grouped 5-fold」**结果前冻结**；**建议 PI 备案**，不改任何 frozen 数字/阈值。
6. **τ / Huber 阈值 / `L_local` Oracle / 主端点**：`E_CF` 主终点（成对 E_CF 差）、`τ` 仅从 val 固定不可 test 调、Huber 阈值仅 val、`L_local` Oracle 仅训练期不进推理图、**Oracle 移植仅离线诊断**——**已 frozen，本文不动；再改须 PI + 新版本**（scientist hard-no；本角色仅裁 27 项，不改这些）。
7. **机制/方法贡献升级**（K/V 四臂 + 局部 Routing/Consumption + 对称 Key 是否升格、CF-RCT-lite vs CF-RCT-mech、与 KD-only/CE/CacheLink/KV-Lingo 公平对比）：protocol §10 只有 CF-RCT-mech 对 CF-RCT-lite + 最强公开基线都有额外增益才称「机制指导核心创新」；**贡献门槛 + 是否投递**——**PI**（scientist 只提供机制规格，不自行宣称贡献）。

---

## G1 smoke 是否可启动（scientist 判断）

**结论：规格层面可启动，但「可启动」≠ 放行主结果；本 scientist 不跑 shell/实验，最终放行仍需 PI + 工程师 + 技术门。**

- **G0 前置（frozen 文本已显示已满足，仍须工程师实核）**：v4.0 **已 frozen=true、frozen_on=2026-12-02、frozen_by real PI（D10+D11）**；PI scope approval 在册；**contribution 1/2/3 withdrawn/withheld、no method claim、P2/P3/P4 cancelled**；`no_post_hoc`；模型对 Qwen3-1.7B→0.6B（C1/C2/C3 teacher=student 0.6B machinery control「not a paper result」）；bf16 + sdpa + **严格 zero re-prefill=true**；seeds 0/1/2。**本文 27 项裁决不改任何 frozen 判据。**
- **不阻塞 G1 smoke 的发现**：item 18 必须改实现的 **readkv `_pick` 死分支 + 0.1 vs 1e-3 阈值核对**——**audit3 重实现若正确，C1/C2/C3 机械核心不依赖 readkv `_pick`**；仍要求工程师在 smoke 前完成 readkv `_pick` 修复 + 阈值冻结 + **F5/`evaluable` 正确**。
- **建议 G1 形态**（plan §3.4/§3.5 + prereg technical_gate + stop rules）：
  - 新入口 **`--smoke`** + **非权威 `_smoke` id** + **独立小 val + 非权威目录**；**smoke 数字绝不进论文**。
  - 先 **C1**（control=none, affine, λ=1e-3, teacher=student）；**C1 过（Joint dual≥Self−0.03, R²≥0.98, max|E_CF|≤0.5）才继续 C2/C3**；**C1 失败→STOP 先修管线、不跑 E2–E5**（frozen）。
  - **C2**（head_perm λ=1e-3 affine, hp seed 0/1/2, dual≤0.30，π 落盘，**C2 仍恢复→置换未注入 C2 作废**）；**C3**（head_perm linear_fw, hp seed 0/1/2, per-layer R²≥0.95 & dual≥0.55；C3 不过→全宽实现/数值条件不足 + restrict H3 to per-head）；**M5/M6 floor** 与 **E1 联合查管线**。
  - **技术门（每类实验前）**：输入 split/对数/候选/gold/族/hash 对齐 manifest；**Self/Identity anchor + zero re-prefill + K/V capture + position offset + sample order audited**；**cond/effrank/特征值 + solver 记录 + 不改 dtype/不混算**；peak mem/time/forward/cache size 记录；**§3.2 全 schema**；**stop rules**（C1 fail stop all；M5/M6 not floor stop；OOM/version mismatch fix re-gate no dtype merge）。
- **blocking caveat**：`reports/**`、`experiments/**` 不可读；**上述 G1 就绪性依赖工程师落地 + PI 备案 + 实际 smoke 通过**；本 scientist **不替 PI 给 Go**（见【需PI裁决】第 3 条）。

---

## 交付声明

- **只写** `docs/audit/audit3_spec_rulings.md`；未改 `configs/prereg/**`、`data/**`、`reports/runs/**`、`experiments/**`、`scripts/**`、`src/**`、任何冻结判据、主端点定义、τ、Huber、frozen 网格；未跑实验/shell；**未把任何 mock 数字当证据**；本文无任何实验结果，仅规格裁决。
- **Mock 数字不是科学证据**；E_CF 单独下降不足以证明信息正确利用，须与双向成功率、方向一致率、evaluable coverage、无信息控制组差距联合报告（protocol §4.1；frozen 硬约束）。
- **不把局部热图当全模型因果分解；L_local/Oracle 仅训练期；Oracle 移植仅离线诊断；zero re-prefill 严格**（scientist hard-no）。
