# Paper Reviewer B — 方法与实验可信度复盘报告

> **角色**：Paper Reviewer B（方法与实验可信度审查）
> **日期**：2026-11-26
> **性质**：只读复盘，不改代码/数据/判据/运行产物/论文
> **触发**：PI 要求团队对「任务」与「论文」分别做深度复盘

---

## 0. 评审版本选择与理由

**主审版本**：`papers/readkv_v2_tmlr_anonymous/`（以下简称 TMLR 稿）

**理由**：
- 该目录为 TMLR 投稿候选，PI 在 `human_decisions.md` 决策 5 中指定 venue = TMLR。
- 该目录包含完整的 `results.json`、`evaluation.json`、`reproduce.py`、`supplement.zip`、`results.tex`、`results_extra.tex`、figures/ 及 README.md，是自包含的最完整投稿包。
- `p5_final_signoff.md` §2 已裁定该版本进入 "ready-to-submit" 状态。

**多版本交叉核查**：已对 `readkv_v2_arxiv/`、`readkv_v2_draft/`、`readkv_v2_zh/` 做关键数字抽查。四版本核心数字（$-5.0$ to $3.3$、$23.3$–$61.7$、$\rho$ 值、$21.7$ 下降等）**一致**，未发现数字层面的版本间冲突。但存在措辞与结构差异（见 §2 P2 发现）。

---

## 1. 结论摘要（≤10 条）

1. **论文定位诚实**：TMLR 稿明确标注为 "audit of one equal-depth model pair"，"estimates are exploratory throughout"，"sealed test remains unevaluated"，与 PI 裁定（情形 C、贡献(1)(2)撤回、贡献(3) withheld）一致。
2. **kd_only 作为行为基线充分且公平**：论文未声称 CF 方法（CF-lite/mech/RCT）在封存 test 上评估；主终点未评估这一点已充分披露（main.tex line 57、222）。kd_only 三 seed 结果已入表且与归档 run 一致。
3. **统计口径整体合规但有细节缺失**：v2.3 template_family 主簇（8 族 < 24 → exploratory=true）在论文中**已**标注为 exploratory；但 pair-level CI 在 kd 表中的标注方式与 `final_boundary_study_signoff.md` §1.1 要求的 "明确标注" 尚有差距（P1 发现）。
4. **E_CF 的 CI 跨零解读正确**：论文未将跨零 CI 解读为 "显著"；等价性检验结果按 "supported/not supported" 报告，失败时标 inconclusive（main.tex line 133）。
5. **控制组定义清楚**：mismatched（deterministic next-example replacement）、zero-cache、randomized-cache 三种控制均在 main.tex line 64 与 Table 2 中明确定义。
6. **图表**：TMLR 稿 figures/ 目录含 7 套真实 PDF/PNG，已非 textual placeholder（`p5_final_signoff.md` §6 的说明已过时）。
7. **reproduce.py 与正文数字抽查 5 项全部一致**（见 §2.6）。
8. **模型 revision 未钉**：模型路径为本地快照别名（`/root/.cache/modelscope/models/Qwen--Qwen3-1.7B/snapshots/master`），无 HuggingFace revision hash，论文仅说 "local snapshot aliases so exact checkpoint contents are outside this replay's verification scope"（main.tex line 225），披露充分但不够理想。
9. **SQuAD 锚点**：论文 main.tex line 222 仅以 "An earlier SQuAD anchor was floor-limited for the native reader and is not used as evidence here" 一笔带过；`p5_final_signoff.md` §4.1 要求补入的锚点数值**尚未出现在 TMLR 稿正文中**，这是唯一 P5 收尾项。
10. **引用**：references.bib 中 7 条引用结构完整，arXiv ID/DOI 齐备；KV-Lingo 和 CacheLink 均为 2026 年预印本，未联网全文核验。

---

## 2. 发现清单

### P0 — 阻塞性发现

**无。** TMLR 稿在方法与实验可信度层面无阻塞性问题。

### P1 — 应修复发现

#### P1-1：kd 表 pair-level CI 标注不够明确

- **文件**：`results.tex` line 34–38（`\KDRows`）
- **问题**：`final_boundary_study_signoff.md` §1.1 要求 "pair-level CI 明确标注"。当前 kd 表的 $L$ 列仅报告了 template-family bootstrap CI（如 `$11.7\;[-1.6,25.4]$`），未在同一行或脚注中同时给出 pair-level CI。`results_extra.tex` 的 `\AffineControlRows` 表同时给出了 family 和 pair 两列，但 kd 表未做同样处理。
- **建议**：在 `\KDRows` 旁补一列 pair-level CI 或在表注中说明 "pair-level intervals are in the numeric supplement"。
- **严重性**：P1——不影响结论，但影响 v2.3 统计口径的完整披露。

#### P1-2：SQuAD 锚点数值未补入 TMLR 稿正文

- **文件**：`papers/readkv_v2_tmlr_anonymous/main.tex` line 222
- **问题**：`p5_final_signoff.md` §4.1 明确要求补入 SQuAD 锚点探索性结果（affine Self EM/F1 0.000/0.1975 → Joint 0.000/0.0051；kd Joint 0.000/0.0014），但 TMLR 稿仅写 "An earlier SQuAD anchor was floor-limited for the native reader and is not used as evidence here"。这是 P5 Conditional Sign-off 的**唯一收尾门槛**。
- **建议**：按 §4.1 指令补入一段或一个 appendix table，严格标为 `exploratory_disclosure`。
- **严重性**：P1——P5 签off 的唯一阻塞项。

#### P1-3：bootstrap resamples 数量描述需核实一致性

- **文件**：`main.tex` line 79；`reproduce.py` line 18；`equivalence_margin_v2.9.yaml` line 22
- **问题**：main.tex line 79 写 "We resample template families 10,000 times"；`reproduce.py` line 18 写 `RESAMPLES = 10_000`；`equivalence_margin_v2.9.yaml` line 22 写 "10,000 resamples"。三者一致。但论文未在表注中**每次出现 CI 时**都注明 resamples 数——仅在线 79 描述一次。TOST 表（Table 2）脚注未提及 10,000 resamples。
- **建议**：在 Table 1、Table 2、Table 3 的 caption 或 footnotext 中统一注明 "10,000 template-family resamples"。
- **严重性**：P1——读者可能跳过 §3 的设计段落直接查表。

### P2 — 建议改进发现

#### P2-1：info_gap 字段逐对为空，论文未显式声明

- **文件**：`evaluation.json`（info_gap 字段全部为 `null`）；`metrics.json`（各 run 中 `info_gap: null`）
- **问题**：论文 §3 "Metrics" 段未提及 info_gap 或 info_attribution 的具体值或空值状态。`final_boundary_study_signoff.md` §2 S4 曾要求 "info 归因 2 正 1 负"，但此信息未出现在 TMLR 稿正文中。
- **建议**：在 Limitations 段或 appendix 中增加一句说明 info_gap 的当前状态（逐对为空、info_attribution 有偏）。
- **严重性**：P2——不影响主结论，但提高透明度。

#### P2-2：多版本措辞差异（结构性）

- **文件**：`readkv_v2_arxiv/main.tex` vs `readkv_v2_tmlr_anonymous/main.tex` vs `readkv_v2_draft/main.tex` vs `readkv_v2_zh/main.tex`
- **问题**：
  - arXiv 稿 line 47 写 "in seed 0 it is nominally smaller than the zero-cache control in an uncorrected exploratory comparison ($p_2=0.010$)"——比 TMLR 稿更精确地加了 "uncorrected exploratory" 限定。
  - draft 稿 line 34 写 "significantly smaller than the zero control in one seed (family-level paired $p=0.010$)"——未加 "uncorrected" 限定，措辞略强。
  - TMLR 稿 line 118 写 "reaches a two-sided $p=0.010$ against zero in seed 0 and $p=0.067$ in seed 1"——未明确说 "exploratory/uncorrected"。
  - 中文稿 line 25 写 "在一颗种子上显著小于置零对照"——"显著"一词在 exploratory 语境下可能被过度解读。
- **建议**：统一四个版本的 p-value 表述，均加 "exploratory, uncorrected for multiple comparisons" 限定。
- **严重性**：P2——数字一致，但措辞精度不一。

#### P2-3：单 seed 锚点局限与 EM 触底的披露位置

- **文件**：`main.tex` line 222（Limitations 段）
- **问题**：SQuAD 锚点仅 seed0/240 例、EM 全臂触底（0.6B 未微调）的局限，当前仅在 Limitations 段末尾以 "An earlier SQuAD anchor was floor-limited" 一笔带过。未说明具体数字（Self F1 = 0.197, Joint F1 = 0.005），也未明确标注为 `exploratory_disclosure`。
- **建议**：若按 P1-2 补入锚点数值，应同时在此处补充具体数字与限定词。
- **严重性**：P2。

#### P2-4：模型 revision 未钉的披露

- **文件**：`reports/runs/p1_clean_mvp_seed0/config.json` line 15–16
- **问题**：模型路径为 `/root/.cache/modelscope/models/Qwen--Qwen3-1.7B/snapshots/master` 与 `/root/.cache/modelscope/models/Qwen--Qwen3-0.6B/snapshots/master`，无 HuggingFace revision hash。论文 line 225 已披露 "recorded under local snapshot aliases so exact checkpoint contents are outside this replay's verification scope"。
- **建议**：可接受，但建议在 appendix 中补充 modelscope 快照下载日期或 SHA，以增强可复现性。
- **严重性**：P2。

#### P2-5：图表能力与结论支撑

- **文件**：`papers/readkv_v2_tmlr_anonymous/figures/`
- **现状**：figures/ 目录含 7 套真实 PDF（fig1–fig7），已非 placeholder。Figure 验证脚本（`verify_figures.py`、`audit_figures.py`）存在。
- **问题**：论文包含 2 个主表（Table 1 factorial、Table 2 control-test）+ 2 个 appendix 表（Table 3 scale、Table 4 rank），以及 Table 5（sequence）和 Table 6（sequence-contrast）。对于 TMLR 的篇幅限制，正文表格密度较高。
- **建议**：考虑将 Table 5（sequence scoring）和 Table 6（sequence contrast）移入 appendix，正文仅保留 Figure 4 的可视化。Table 2（control-test）是核心创新点之一，应保留在正文。
- **严重性**：P2——编辑建议，不影响可信度。

#### P2-6：3 seed 的 affine/kd 结果描述

- **文件**：`results.tex`、`main.tex`
- **问题**：论文对 affine 三 seed 结果的描述是完整的（Table 1 涵盖 12 cell-seed 组合）。kd 结果在 appendix Table（`\KDRows`）中也完整呈现。但正文 §5.5 "Behavioral baseline" 段（line 206）对 kd 的描述较简略——仅说 "Self–Joint drop ranges from 1.7 to 16.7 points"，未逐 seed 列出。seed1 幅度敏感性（kd 的 F1-F4 drop = 21.7 pp）在 appendix 提及但正文未强调。
- **建议**：在 §5.5 正文中补一句逐 seed 的 kd L 值或引用 appendix 表号。
- **严重性**：P2。

---

## 3. 优化建议

### 建议 1：补入 SQuAD 锚点数值（P1-2，P5 唯一阻塞项）

**可执行改动**：在 `main.tex` Limitations 段前或 appendix 中新增一段/表，内容：
- SQuAD dev-v2.0（CC BY-SA 4.0，仅评测），240 例，seed0
- affine: Self EM/F1 = 0.000/0.197, Joint EM/F1 = 0.000/0.005
- kd: Self EM/F1 = 0.000/0.197, Joint EM/F1 = 0.000/0.001
- 定性：`exploratory_disclosure`；EM 全臂触底（base 0.6B 未针对 SQuAD 微调）
- 明确不与合成 test 混算、不重算冻结 CI

**来源**：`reports/runs/anchor_squad_affine_seed0/metrics.json` 与 `anchor_squad_kd_seed0/metrics.json`。

### 建议 2：kd 表补 pair-level CI（P1-1）

**可执行改动**：在 `results.tex` 的 `\KDRows` 中，每行增加一列 pair-level CI，或在表注中说明 "Pair-level 95% intervals are available in the numeric supplement (`results.json`, `kd` section)."

### 建议 3：统一 CI resamples 标注（P1-3）

**可执行改动**：在 Table 1 caption 中追加 "Intervals use 10,000 template-family bootstrap resamples."；Table 2 caption 追加 "Family-level paired t-test and TOST use 8 family means; percentile intervals use 10,000 resamples."

### 建议 4：统一四版本 p-value 措辞（P2-2）

**可执行改动**：在所有四个版本中，涉及 $p=0.010$ 的描述统一加 "exploratory, uncorrected for the three seeds and three controls compared"。

### 建议 5：补充 info_gap 状态披露（P2-1）

**可执行改动**：在 Limitations 段增加一句 "Per-pair info_gap fields are null in the released ledger; info_attribution is available but was not used as a primary endpoint due to field-level sparsity."

### 建议 6：补充模型快照日期/SHA（P2-4）

**可执行改动**：在 Data and Code Availability 段或 appendix 中追加 "Model weights were downloaded from ModelScope on [date]; the snapshot paths are recorded in `config.json` of each run directory."

### 建议 7：精简正文表格（P2-5）

**可执行改动**：将 Table 5（sequence scoring）和 Table 6（sequence contrast）移入 appendix，正文仅保留 Figure 4 的可视化。Table 1、2、3、4 保留在正文。

### 建议 8：kd baseline 正文描述增强（P2-6）

**可执行改动**：在 §5.5 正文中增加 "Seed-level $L$ values for the distillation baseline are 11.7, 16.7, and 1.7 points (Table X, appendix)."

---

## 4. 不建议做的事

1. **不建议恢复已撤回贡献的表述**：贡献(1)（评价层 reproducible gap）和贡献(2)（机制层）已被 PI 正式撤回。任何将 kd 的 exploratory gap 重新包装为 "正式贡献" 的改动都违反 `final_boundary_study_signoff.md` §3.2。
2. **不建议在论文中声称 CF 方法在封存 test 上的效果**：P3 已正式取消，封存 test 未评估。论文当前正确处理了这一点（main.tex line 57、222）。
3. **不建议增加新的统计检验或事后分析**：所有冻结判据（v2.1–v2.9）已定，不应因审稿反馈而追加检验。
4. **不建议取平均**：三 seed 结果应逐个报告，不做跨 seed 平均（PI 红线）。
5. **不建议将 mock 数字充当科学结论**：论文当前未出现此问题，但需警惕后续修改中引入。
6. **不建议在论文中声称跨模型/跨数据源泛化**：当前仅一个等深 MVP 对、合成域，论文已正确限制 scope。
7. **不建议将 SQuAD 锚点解读为 "外部效度验证"**：`p5_final_signoff.md` §4.1 明确禁止判 `reinforce_external_validity`。

---

## 5. 需 PI 裁决的开放问题

1. **SQuAD 锚点补入的具体位置与格式**：是作为正文一段、一个 appendix table，还是仅在 Limitations 段提及？PI 需裁定。
2. **kd 表是否需要 pair-level CI 并列**：v2.3 要求 pair-level sensitivity，但当前 kd 表仅列 family-level CI。PI 需裁定是否必须在同一表中并列，还是 "numeric supplement 可查" 即可。
3. **四版本措辞统一的优先级**：arXiv 稿措辞最谨慎（"uncorrected exploratory"），TMLR 稿次之，draft 稿与中文稿略强。PI 需裁定是否以 arXiv 稿为标杆统一。
4. **投稿时机**：P5 已签 Conditional off，唯一收尾项（SQuAD 锚点补入）为机械性工作。PI 需确认是否在补入后立即提交，还是等待其他 P2 建议一并处理。

---

## 6. 自我声明

| 项 | 值 |
|---|---|
| **评审角色** | Paper Reviewer B（方法与实验可信度） |
| **模型家族** | Qwen3.7 Plus（provider: opencode-go, model: qwen3.7-plus） |
| **主审版本** | `papers/readkv_v2_tmlr_anonymous/`（TMLR 投稿候选） |
| **交叉核查版本** | `readkv_v2_arxiv/`、`readkv_v2_draft/`、`readkv_v2_zh/` |
| **核查的归档产物** | `results.json`、`evaluation.json`、`reproduce.py`、`results.tex`、`results_extra.tex`、`references.bib`、`reports/runs/p1_clean_mvp_seed{0,1,2}/metrics.json`、`reports/runs/p1_kd_clean_mvp_seed{0,1,2}/metrics.json`、`reports/runs/anchor_squad_{affine,kd}_seed0/metrics.json`、`configs/prereg/equivalence_margin_v2.9.yaml`、`configs/prereg/stats_convention_v2.3.yaml`、`docs/decisions/final_boundary_study_signoff.md`、`docs/decisions/p5_final_signoff.md` |
| **Git HEAD** | `f782046` |
| **数字抽查（5 项）** | ① A11_1 Joint E_CF = 8.16 → results.json 8.159 ✓; ② kd seed0 E_CF = 6.388 → p1_kd_clean_mvp_seed0 metrics.json 6.388 ✓; ③ kd seed1 Self = 0.900 → metrics.json 0.900 ✓; ④ A00_0 L = 1.7 → results.json 0.0167 = 1.67% ✓; ⑤ Spearman ρ affine = −0.436 → results_extra.tex RankRows ✓ |
| **局限** | 未联网全文核验参考文献（KV-Lingo/CacheLink 的 arXiv ID 仅结构性核对）；未运行 reproduce.py 验证端到端复现；未检查 figures/ 中 PDF 的视觉正确性；未检查 supplement.zip 内部完整性 |
| **利益冲突** | 无——本评审为团队内部复盘，不涉及外部审稿或投稿决策 |

---

*报告结束。所有发现均为只读审查结果，未修改任何代码、数据、判据或运行产物。*
