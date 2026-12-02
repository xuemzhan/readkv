# 任务与论文深度复盘 — PI 汇总

> 日期：2026-11-26。触发：PI 要求团队对「任务」与「论文」分别深度复盘并给出优化建议。
> 性质：只读复盘汇总，不构成任何 GO / 验收 / 投稿授权；自动审稿结论只作批评候选。
> 全部报告位于 `reports/review/retro_2026-11-26/`。

## 0. 执行说明（诚实披露）

| 原派角色 | 结果 | 处理 |
|---|---|---|
| research-advisor（任务路线） | 失败：模型区域限制 | 改派 scientist；亦因额度失败 → 主会话基于冻结材料补写 |
| reviewer（统计/流程） | 失败：模型区域限制 | 改派 code-reviewer，完成并落盘 |
| senior-engineer（工程） | 步数耗尽，未落盘 | 主会话根据子代理证据整理落盘 |
| paper-reviewer-a（叙事） | 失败：额度不足 | 主会话基于既有终审与独立核验补写 |
| paper-reviewer-b（方法） | 失败：模型区域限制 | 改派 engineer-2（qwen 家族），完成并落盘 |
| writer（写作/版本） | 写入权限被拒 | 主会话根据子代理回报整理落盘 |

**重要**：两条线的「叙事审稿」与「研究路线」不是新的独立跨模型审稿，因为对应子代理因额度失败。协议 §6.8 的跨模型独立审稿条件**尚未满足**。建议 PI 在额度恢复后补一次真正的 `paper-reviewer-a` 独立审阅。

## 1. 任务线结论

### 1.1 研究路线（`research_route_retro.md`）
- 方向翻转本身证据充分：前后对照 E_CF 1.93–2.12 → 6.90–8.54、dual 0.62–0.67 → 0.28–0.42、`broken=false → true` 可追溯。
- 核心贡献站得住的是「具体预注册翻转案例 + 单合成基准上的成对 E_CF 审计轨迹」，不是通用审计方法或一般泄漏教训。
- 主终点未评估、封存 test 未评测、`real=0`、SQuAD 锚点有限——四条边界必须保留。
- 最大问题：v3.0 GPU 波是一条未裁决的新研究线；同时决策链有 5 代签off 互覆盖。

### 1.2 统计与决策链（`stats_process_consistency_retro.md`）
- **P0**：决策文档碎片化，当前有效裁决应为 `p5_full_candidate_resignoff.md`（2026-11-24，CONDITIONAL）。
- **P0**：产物计数四方不一致（index 58 / consistency 43 / bootstrap 31 / README 31）。
- **P0**：consistency 与 bootstrap 产物覆盖不到 v2.7 2×2 与 v2.8 序列评分 run；12 个当前权威 2×2 run 判失败（缺 `model_pair` 字段）。
- **P0**：v3.0 波的授权链断裂——授权文件不存在**[已核实]**、判据不在 prereg、G1 未放行、13 run 未登记、`git_hash: no-git`**[已核实]**。
- **P1**：v2.3 口径在决策层仍混用；`runs_index_errata.json` 与 index 冲突；README「22 failed 均为历史」被自身数据推翻；测试数 53 vs 74/79。
- 统计方法本身合规（v2.3 主簇、10,000 resamples、3-seed、SQuAD 仅 seed0 且探索性披露）。

### 1.3 工程与可复现（`senior_engineer_task_eng_retro.md`）
- **P0**：代码哈希随 HEAD 漂移，`gpu_backend.py` +392 行使冻结审计在当前 HEAD 失效；manifest 不记代码哈希。
- **P0**：`origin/master` 是 v3.0 孤立 squash 提交，不在本地 main 历史内，有 GC 风险。
- **P0**：**[已核实]** `readkv_v2_zh/main.tex:16` 为 5 人署名，与决策 6 单作者冲突。
- **P1**：dtype/kernel 只查键不查值；RUN_CODE_PATHS 漏掉 E_CF 核心模块；README 的 run 数（31 vs 67）与测试数过期；`gpu_experiments` 目录状态文档失真。

## 2. 论文线结论

### 2.1 方法与实验可信度（`paper_reviewer_b_method_retro.md`，engineer-2/qwen）
- **无 P0**。5 项数字抽查全部一致；kd_only 基线充分；主终点未评估已披露；E_CF 的 CI 跨零解读正确。
- **P1**：kd 表缺 pair-level CI 并列；SQuAD 锚点未补入（P5 唯一收尾项）；10,000 resamples 未在各表注重复。
- **P2**：info_gap 空值未显式披露；四版本 p 值措辞不统一；模型 revision 未钉；表格密度高；`fig5_controls.pdf` 未接入**[主会话核实]**。
- 值得注意：该审稿认为匿名稿已有 6 张真实 PDF 图，P5 签off 中「图仍为文本占位符」的说法已过时。

### 2.2 叙事与证据强度（`paper_narrative_retro.md`，主会话替代）
- 主叙事正确（负面 / 实证 / 数据审计），终审确认无阻塞、无 major。
- **P0**：匿名稿与 arXiv 稿的「第二模型对 / held-out」叙事直接冲突。
- **P0**：匿名稿摘要「equivalence test ... succeeds in one of three seeds」**[已核实]** 与自身表格不符。
- **P1**：SQuAD 未补；"We release the repaired benchmark" 无对应物；四版本 p 值强度不一；封面信措辞上限冲突；相关工作章节级细节未核验。
- 负面结果披露充分（Adverse 5 + Limitations 7），无掩盖。

### 2.3 写作与版本治理（`writer_paper_optimization_plan.md`）
- canonical 建议：`papers/readkv_v2_tmlr_anonymous/`，待 PI 确认。
- 阻塞：版本冲突（B1/B2）、SQuAD 未补（B3）、摘要事实错误（B4/B5）、A11 s0 的 45.7 vs 43.5 冲突（B6）、缺 real=0 披露（B8）、摘要超 200 词（B9）、缺 LLM 披露（B10）。
- 工时估计：阻塞项 20–28 人时；P0+P1 约 30–40 人时（粗估）。
- 写作者自承六项问题，包括 `notes.md` 的「已补入」失实记录与对未全文阅读论文的方法级描述。

## 3. 共同阻塞项（两条线交叉确认，按优先级）

| 优先 | 阻塞项 | 来源 |
|---|---|---|
| 1 | **v3.0 GPU 波的合规定性**：追认 / 撤出 / 标注为初步结果；统一 arXiv 稿与匿名稿叙事 | 统计 P0、路线 P0、工程 P0、叙事 P0、写作 B2 |
| 2 | **canonical 稿确认**：匿名稿 vs arXiv 稿；其余版本的状态标注 | 写作 B1、叙事 P0、工程 P1 |
| 3 | **摘要事实错误**："succeeds in one of three seeds"；"We release the repaired benchmark" | 叙事 P0、写作 B4/B5 |
| 4 | **决策链单一真相源**：5 代签off 加 STATUS 头注，新增 DECISION_LOG | 统计 P0、路线 P1 |
| 5 | **署名统一**：中文版 5 人 vs 决策 6 单作者 | 工程 P0 |
| 6 | **SQuAD 锚点补入**：冻结值 0.1975 / 0.0051 / 0.0014，`exploratory_disclosure` | 方法 P1、叙事 P1、写作 B3 |
| 7 | **产物计数与门控**：index / consistency / bootstrap / README 对齐；preflight 脚本 | 统计 P0/P1 |
| 8 | **代码哈希可追溯性**：pinned 哈希或冻结基准审计 | 工程 P0 |

## 4. 优化建议（去重后）

### 第一优先（投稿前必须完成）
1. **PI 裁决 v3.0**，据此统一所有稿件叙事；裁决前不向任何论文追加 v3 结果。
2. **确定 canonical 稿**，新增 `docs/manuscript_versions.md` 与 per-dir `VERSION_STATUS.md`，只加不删。
3. **修正摘要事实错误**，以 scores.jsonl 重算后的描述为准。
4. **建立 `docs/decisions/DECISION_LOG.md`**，旧签off 加 STATUS 头注，不回写正文。
5. **中文版署名统一为决策 6 的单作者**（或 PI 另行裁决）。
6. **按 §4.1 补入 SQuAD 锚点**，删除所有 "not used as evidence" 替代句。
7. **重跑 / 更新一致性产物**（需 PI 授权覆盖 `reports/` 顶层产物）。

### 第二优先（强烈建议）
8. 新增 `scripts/preflight_gate.py`：三方计数一致、非 superseded run 有 ok 的 consistency 条目、判据 `frozen:true` 且 `decision_ref` 存在、论文数字可溯源。
9. kd 表并列 pair-level CI；各表注统一标注 10,000 resamples。
10. 四版本 p 值统一加 "exploratory, uncorrected for multiple comparisons"。
11. cover letter 以 `main.tex:813–816` 为措辞上限。
12. dtype/kernel 校验收值；RUN_CODE_PATHS 补全；三个关键测试（zero-re-prefill 负向、consistency 回归、转录一致性）。
13. 更新 README 与 reproducibility 的测试数、run 数、环境版本、目录状态。

### 第三优先（非阻塞）
14. 图表精简（Table 5/6 入附录）；fig5 插入或删除；白话版标非权威。
15. arXiv 包在具备 LaTeX 环境编译；kd seed2 的 7.211 / 7.210 由 PI 统一口径。
16. 在额度恢复后补一次真正的跨模型 Paper Reviewer A 独立审稿。

## 5. 需 PI 裁决的开放问题（合并去重）

1. v3.0 波：追认（补授权 + 登记 + 修 provenance）/ 撤出 / 标为初步？
2. 当前唯一 active 裁决是否为 `p5_full_candidate_resignoff.md`？其余是否全部标 superseded？
3. canonical 稿是匿名稿还是 arXiv 稿？是否公开 arXiv 预印本、用哪版？
4. 「authoritative」定义：`superseded:false` 还是被论文引用？
5. kd C 类判读的正式 CI 口径；7.211 vs 7.210 以何为准？
6. 是否授权重跑 `reports/consistency_report.json` 与 `reports/bootstrap_summary.json`？
7. 中文版署名如何处理？白话版是否保留？
8. 摘要 200 词上限按哪版执行？多重比较是否校正？
9. 语料是否发布、"We release" 如何落实？
10. LLM 使用披露的事实由 PI 提供，agent 不代签。
11. 冻结审计口径：以 head_hash 3ed85f0 为准，还是补做 pinned 代码哈希审计？
12. `origin/master` 孤儿分支：保留为证据引用，还是合入 main？
13. `reports/runs/v2_reference_p1` 的性质？
14. 在 v3.0 结果已入 arXiv 稿的情况下，正文「8 族 exploratory」是否需要重新表述（16 族 held-out 并存）？
15. 主终点是否仍维持「未评估」；未来 E2/E6 类结果是否触发 P5 重开？

## 6. 团队流程本身的三点改进建议

1. **单一真相源**：决策日志 + `runs_index.json` + canonical 稿三处，其他文档都改为指针；避免每轮新增「最终签off」。
2. **机械化门控**：把 consistency / bootstrap / 计数 / 引用存在性做成 preflight 脚本，投稿前跑一次并附输出；审计不随 HEAD 漂移（pinned 哈希）。
3. **角色编制精简**：modest contribution 的负面研究不需要 14 个子代理 + 多代签off；保留必要的跨模型独立审稿即可，其余改为一次性门控脚本。

## 7. 最终提醒

- 本汇总及所有子报告均为批评候选与优化建议，**不构成 GO**；是否采纳由 PI 决定。
- 协议 §6.8 的跨模型独立审稿条件当前**未满足**（叙事线与研究路线线由主会话替代完成）；如 PI 要据此投稿，应先补足独立审稿。
- 真实 PI 的投稿签off与 OpenReview 提交动作不可由 agent 代理。
