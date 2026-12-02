---
name: Paper Evidence Ledger
description: 为 readkv 论文建立"声明—证据"对应表：逐条核对摘要/引言/结果/图表中的每个定量、比较与范围声明，追溯到 reports/runs 下的冻结产物；识别解释与推测不分、增益来源不清、范围夸大与不利结果隐瞒。论文草稿提交审稿或投递前必用。
---

# Paper Evidence Ledger（声明—证据对应表）

## 为什么需要

论文作者同时写实验与论文，天然带有确认偏误：四舍五入放大数值、挑选最好 seed、引用另一个配置的指标、把 2 个数据集说成"一致优于"。NeurIPS Paper Checklist 要求摘要与引言的声明必须与理论/实验结果和泛化范围相匹配；Lipton & Steinhardt（arXiv:1807.03341）进一步指出四类高发问题：解释与推测不分、增益来源不清、mathiness、术语误用。

本 skill 产出一份机器可读对应表，使每条声明都能被独立复核。**只读冻结产物，不修改任何论文或运行文件。**

## 输入

- 论文目录（默认 `papers/readkv_v2_tmlr_anonymous/`）
- 冻结产物：`reports/runs/<run_id>/metrics.json`、`scores.jsonl`、`config.json`；`reports/bootstrap_summary.json`、`reports/consistency_report.json`；`docs/decisions/**`；`configs/prereg/**`

## 工作流

1. **抽取声明**：遍历 `*.tex`（含 `results*.tex`、表格、图注、abstract、introduction）。逐条记录：
   - `claim_id`、位置（文件:行 / 章节 / 表图号）
   - 原文引用
   - 类型：`quantitative` / `comparison` / `scope` / `causal` / `mechanism`
2. **溯源**：为每条声明找到确切证据文件与字段路径（例如 `reports/runs/e0_clean_mvp_seed0/metrics.json:auto_gap`），以及统计口径（簇级 / pair-level、CI、seed 数）。声明只能来自权威 run；`superseded`、mock、`reports/_non_authoritative/**` 的数字不能作为证据。
3. **判定状态**：
   - `exact_match` / `rounding_ok`（仅允许显示精度内的标准四舍五入）
   - `no_evidence` / `config_mismatch` / `aggregation_mismatch`（如声称 3 seed 但只有 2 个 run）
   - `speculation`（推测写成解释）/ `scope_overclaim` / `hidden_negative`（不利结果未披露）
4. **Lipton 四病变专项检查**（arXiv:1807.03341）——逐问给出"是/否 + 证据位置"：
   - **解释 vs 推测**：是否把"相关/局部热图"写成因果机制？回答"what worked / why"而非只答"how well"；检验标准是"我会用这个解释去做预测或让系统跑起来吗"。
   - **增益来源**：每个增益是否有 ablation / robustness 支撑？若无法区分，是否如实注明？（本项目核心证据正是"旧信号源于数据泄漏"；对照 `docs/decisions/clean_data_reversal_ruling.md`）
   - **mathiness**：数学符号能否用于预测或实现？不能增加可检验含义的公式应删除。
   - **术语误用**：`gap`、`transfer_broken`、`exploratory` 等术语是否与 `configs/prereg/**` 定义一致？是否偷带日常含义或 overloaded？
5. **输出**：写入 `reports/review/paper_evidence_ledger.md` 与 `.json`，包含逐条表格、状态计数与总体 verdict（`PASS` / `WARN` / `FAIL`）。任何 `no_evidence`、`config_mismatch`、`scope_overclaim`、`hidden_negative` 均为 `FAIL`。

## 硬约束

- 不修改论文源文件、冻结判据或运行产物；只写 `reports/review/**`。
- 不把 mock / smoke / 非权威 run 数字当证据。
- 不自行重算统计；只转抄冻结产物的数值，并核对引用位置。
- 若发现声明无证据，标注为待修，不替作者改写文本（由写作者修订，审稿人复核）。

## 交付

- `reports/review/paper_evidence_ledger.json`（机器可读，供 gate 消费）
- `reports/review/paper_evidence_ledger.md`（人读，逐条表格 + 修复建议）
