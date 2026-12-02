# 任务线 · 统计与决策链一致性审计（复盘）

> 来源：子代理 `code-reviewer`（改派，原派 `reviewer`）的只读审计。该子代理达到步骤上限，未能自行落盘；本文件由主会话根据其最终回报整理写入。
> 核实状态：标注 **[已核实]** 的条目由主会话独立复核过；其余为子代理静态审阅结论，**未经脚本重算**，须由 PI / 审稿人复核后再采信。
> 本文件只是批评候选与整改建议，不构成任何 GO 或验收结论；不改判据、不改冻结产物。

## 1. 结论摘要

1. **[P0] 决策文档碎片化**：`docs/decisions/` 中至少 6 份自称「最终 / 签off」的文件结论互相矛盾，无单一真相源。当前有效裁决应为 `p5_full_candidate_resignoff.md`（2026-11-24，CONDITIONAL，HEAD `35e78e0`），但其余文件未标注 superseded。
2. **[P0] 产物计数四方不一致**：`runs_index.json` 58 项（27 项 `superseded:false`）、`consistency_report.json` 43 项（9 ok / 34 fail）、`bootstrap_summary.json` 31 项，README 写「31 个 run / 9 ok / 22 failed」。计数无法互相对齐。
3. **[P0] 两份汇总产物已过期**：consistency 缺 15 项（含 6 个 `audit_seq_*_b0` 权威格）；bootstrap 完全不含 `audit_2x2_*` 与 `audit_seq_*`。
4. **[P0] v3.0 GPU 波的授权与登记链断裂**（**[已核实]** 授权文件不存在）：判据未在 `configs/prereg/`；其 `decision_ref` 指向的 `docs/decisions/gpu_v3_scope_ruling.md` 在仓库中**不存在**（glob 仅返回 `gpu_supplement_ruling.md`）；判据自身写 G1 `进行中 / gpu:false`，但 13 个 run 已完成；13 个 run 未登记到任何 index / consistency / bootstrap 产物。
5. **[P0] v3 run 的 provenance 硬伤**（**[已核实]**）：`papers/readkv_v2_arxiv/supplement/v3_gpu/runs/v3_E5_affine_s0/config.json` 中 `git_hash: "no-git"`、`protocol_version: "2.0"`；而 `scripts/consistency_check.py:215` 的白名单为 `("2.0","2.1","2.7","2.8")`，不含 `3.0`。
6. **[P1] v2.3 口径混用在决策层未修**：`final_boundary_study_signoff.md` 的 kd 表仍用 pair-level CI，论文层已并列 template_family 主 CI 与 pair 敏感性。seed2 点估计存在 7.211（决策）与 7.210（bootstrap/论文）的舍入差异，未统一。
7. **[P1] `runs_index_errata.json` 与 index 冲突**：其 `authoritative_runs` 含 7 个已被 index 标为 `superseded:true` 的 run，且 `r4_historical_runs.status` 仍引用旧的「9 authoritative」口径。
8. **[P1] README「22 failed 为历史 superseded」被自身数据推翻**：12 个 `audit_2x2_*` 在 index 中为 `superseded:false`（当前权威），却在 consistency 中判失败，问题为 `unknown model_pair ''`，根因是 config 缺字段，而非历史遗留。
9. **[P2] 测试计数不一致**：README 多处写 53 passed，`p5_full_candidate_resignoff.md:64` 写 74 passed。
10. **[P2] `consistency_check.py` 目录发现有盲区**：仅排除 `review`，未排除 `reports/_non_authoritative/`。

## 2. 发现清单（摘要，附证据）

- **决策链**：`final_signoff.md:59`（P5 有条件 GO）与 `final_boundary_study_signoff.md:94`（P5 暂缓）同日矛盾；`p5_final_resignoff.md`（无条件 GO）已被 `p5_full_candidate_resignoff.md:13–18` 明确取代；`final_project_closeout.md` 的「31 run / consistency 31 项」与 index 实测不符。
- **计数**：`README.md:24,182`；`docs/decisions/run_count_erratum.md:15`；`README.md:23,77,90,168`（53）vs `p5_full_candidate_resignoff.md:64`（74）。
- **2×2 失败项**：`consistency_report.json` 中 `audit_2x2_*` 全部 `ok:false`（如 `:96, :142, :188`），`scripts/consistency_check.py:157–180` 已有 2×2 豁免分支，但产物是旧逻辑生成的，未用修复版重跑。
- **v3.0 链条**：`supplement/v3_gpu/` 内判据 §7 写 `G1.status: 进行中`；判据 §2 要求冒烟写入 `reports/_non_authoritative/`；`arxiv/main.tex:1317` 引用的 `configs/prereg/gpu_followup_v3.0.yaml` 路径不存在；`docs/audit/GPU_experiment_plan_2026-11-25.md:18` 写明「此文件尚未创建」。`human_decisions.md` 决策 11 的 GPU 授权仅覆盖 2×2。
- **统计合规（总体合规，需统一披露）**：v2.3 template_family 主簇、`min_clusters=24`、`exploratory` 标志均已实装（`scripts/bootstrap_ci_report.py:25, 83–112`）；10,000 resamples 与论文一致；3-seed 硬约束对 clean 与 2×2、序列评分均满足；SQuAD 锚点仅 seed0，已按 `exploratory_disclosure` 披露；主终点未评估已披露。

## 3. 优化建议

| # | 建议 | 优先级 | 负责角色 | 阻塞投稿 |
|---|---|---|---|---|
| R1 | 建立单一决策日志 `docs/decisions/DECISION_LOG.md`（只增不改），并在其余「最终签off」文件头部加 `STATUS: superseded by ...` 注释行（不改正文数值） | P0 | doc-engineer + PI 确认 | 是 |
| R2 | 以 `reports/runs_index.json` 为唯一真相源，编写只读计数门控脚本，比对 index / consistency / bootstrap / README / 磁盘目录；README 数字改由脚本生成或删除 | P0 | engineer | 是 |
| R3 | 用修复后的 `consistency_check.py` 与 `bootstrap_ci_report.py` 重跑并落盘，目标三方一致 | P0 | engineer（**需 PI 授权**，因涉及 `reports/` 顶层冻结产物） | 是 |
| R4 | 修正 `runs_index_errata.json`：以 index 的 `superseded:false` 为准，删除已 superseded 的条目，更新 `r4_historical_runs.status` | P0 | engineer | 是 |
| R5 | v3.0 波合规裁决，三选一：(a) 追认授权并补齐登记（判据复制到 `configs/prereg/`、补写授权文件、G1 状态如实更新、run 迁入 `reports/runs/` 并登记、修正错误路径）；(b) 从稿件撤出；(c) 标注为未完成门控的初步结果 | P0 | **PI 裁决** + engineer | 是 |
| R6 | v3 run 的 provenance 修复：补真实 commit 与入口脚本哈希；`PROTOCOL_WHITELIST` 与 `protocol_version` 对齐（需 PI 批准改白名单，不得为放行而放宽判定） | P0 | engineer | 随 R5 |
| R7 | 新增 `docs/decisions/stats_convention_clarification.md`（PI 签）：声明 kd C 类判读以 template_family 主 CI 为准、pair-level 并列；以勘误形式澄清 7.211/7.210 差异，不回写原文 | P1 | PI + scientist | 是 |
| R8 | README 同步：删除「22 failed 为历史」表述，改为实测的 ok / fail 数及失败原因；测试计数按一次实测 pytest 统一 | P1 | doc-engineer | 是 |
| R9 | `consistency_check.py` 收紧目录发现，排除 `_non_authoritative` 及非 run 目录 | P2 | engineer | 否 |
| R10 | 新增 preflight 门控脚本，一次性检查：三方计数一致、所有非 superseded run 有 ok 的 consistency 条目、权威 run 有 v2.3 主 CI 与 pair 敏感性、判据 `frozen:true` 且 `decision_ref` 文件存在、论文数字可在冻结产物中定位。投稿前跑一次并附入复现材料 | P1 | engineer | 否（强烈建议） |
| R11 | 规范位置：判据只在 `configs/prereg/`，权威 run 只在 `reports/runs/`，`papers/**/supplement/` 仅为论文视图副本，README 顶部注明 | P1 | doc-engineer + PI | 随 R5 |
| R12 | 必须保留人工的环节：贡献状态升降级、主张措辞上限、真实 PI 提交动作、归因边界判断、外部文献全文核验 | — | PI | — |

**建议顺序**：R1 → R4 → R3（需授权）→ R2 → R7 → R8 → R10；R5/R6 取决于 PI 对 v3.0 的裁决，不宜提前动。

## 4. 不建议做的事

1. 不回写已签署的决策文件正文，只加 STATUS 头注并新增勘误文件。
2. 不为了让计数「对上」而回改 `runs_index.json`；应修正过期产物与 README。
3. 在 R5 裁决前，不得向任何论文追加 v3.0 结果。
4. 不以 LLM 审稿替代 v3.0 的 PI 裁决。
5. 不取平均统一口径；v2.3 要求两套口径并列报告。
6. 不放宽 `consistency_check` 的 model_pair 判定以减少失败数；应补元数据后重跑。

## 5. 需 PI 裁决的开放问题

1. **v3.0 GPU 波的定性**（最高优先）：选 R5 (a)/(b)/(c)。
2. 确认 `p5_full_candidate_resignoff.md` 为唯一 active 裁决，其余是否全部标 superseded。
3. 「authoritative」的官方定义：是 `superseded:false`，还是被论文引用的子集？目前 `authoritative` 字段语义不清。
4. kd C 类判读的正式 CI 口径：确认以 template_family 为主、pair 并列，并出勘误。
5. `reports/runs/v2_reference_p1` 的性质（权威 / 历史 / mock）。
6. 是否授权重跑 `reports/consistency_report.json` 与 `reports/bootstrap_summary.json`（非 `reports/runs/**`，但仍属冻结引用产物）。
7. `transfer_broken` 单信号与 8 族 exploratory 的披露强度，在 v3.0 结果入稿后是否需要重新审视（正文同时出现 8 族与 16 族）。
8. 主终点是否仍维持「未评估」；若未来有新的方法对比，是否触发 P5 重开。

## 6. 自我声明

- 模型家族：MiniMax（`opencode-go/minimax-m3`），子代理改派执行。
- 检查方式：只读；未运行训练、实验脚本，未运行会覆盖 `reports/` 正式产物的命令；`consistency_check.py` 与 `bootstrap_ci_report.py` 仅读代码未运行。计数来自 grep 匹配，非脚本重算。
- 未逐行通读全部 36 份决策文件（重点读了 6 份签off 与相关 erratum）。
- 主会话已独立核实的条目：`gpu_v3_scope_ruling.md` 不存在；v3 config 的 `git_hash: "no-git"` 与 `protocol_version: "2.0"`；`consistency_check.py:215` 白名单不含 3.0。
- P0-4 的定性是「授权与登记链不完整、需 PI 裁决」，**不断言**「先跑后定判据」；无法排除文件为事后补写，需 PI 查证。
