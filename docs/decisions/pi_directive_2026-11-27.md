# 真实 PI 指令记录（2026-11-27）

> 来源：真实 PI 对 `reports/review/retro_2026-11-26/FINAL_PI_SYNTHESIS.md` §5 前 8 项优先裁决的逐项批复。
> 本文件只记录指令与执行状态，不替代任何已签裁决；对旧签off 采用「加 STATUS 头注」，不回写正文。

## 1. PI 八项裁决

| # | 议题 | PI 裁决 | 执行状态 |
|---|---|---|---|
| 1 | v3.0 GPU 波定性 | **标为初步结果**（保留于 arXiv 稿，明确未完成 G1 门控、无独立 PI 授权文件、不属主证据、不恢复贡献） | 已完成 |
| 2 | canonical 稿 | **arXiv 稿**（`papers/readkv_v2_arxiv/`） | 已完成 |
| 3 | 摘要事实错误 | **进行修正**（等价检验表述以冻结重算为准；「We release」改为如实描述配套材料） | 已完成 |
| 4 | 旧签off | **加 STATUS 头注**（不回写正文） | 已完成 |
| 5 | 中文署名 | **与 arXiv 一致**（单作者 Zhang Xuein `<zxm0813@gmail.com>`） | 已完成 |
| 6 | SQuAD 锚点补入 | **是的**（按冻结值 0.1975 / 0.0051 / 0.0014，`exploratory_disclosure`） | 已完成 |
| 7 | 重跑 reports 顶层产物 | **是的**（授权覆盖 `reports/consistency_report.json` 与 `reports/bootstrap_summary.json`） | 已完成 |
| 8 | 代码哈希审计口径 | **是的，补做 pinned 审计**（不回退到旧 head_hash） | 已完成 |
| 附 | arXiv PDF 生成 | 用户级安装 MiKTeX 25.12 并编译 canonical 稿 | 已完成：`papers/readkv_v2_arxiv/main.pdf`（26 页） |

## 2. 执行边界（自约束）

- 不改 `configs/prereg/**` 任何冻结判据的数值或规则。
- 不改 `reports/runs/**` 不可变运行产物。
- 不对任何统计口径取平均；seed 逐个报告；`exploratory` 标签不删除。
- 旧裁决文件只在头部加 STATUS 行，正文、表格、数值一律不回写。
- 所有数字只来自冻结产物；本记录不重新计算统计量（pinned 审计与重跑产物除外，按 PI 授权执行）。
- agent 不代为投稿、不代签贡献表述。

## 3. 执行完成记录（2026-11-27）

| # | 落地内容 | 产物 / 证据 |
|---|---|---|
| 1 | v3.0 标为初步结果；统一所有稿件叙事 | `docs/decisions/v3_preliminary_results_ruling.md`；`papers/readkv_v2_arxiv/main.tex` 摘要、贡献(5)、RQ5、残余边界、数字来源段、`sec:v3gpu`、结论、数据可得性段；错误判据路径已更正 |
| 2 | arXiv 稿定为唯一 canonical | `docs/manuscript_versions.md`；四个论文目录各 `VERSION_STATUS.md`；`README.md` 目录与裁决链更新 |
| 3 | 摘要两处事实错误修正 | canonical 稿摘要：`succeeds in one of three seeds` → 以冻结重算为准的 seed1 三对照 / seed2 随机对照；`We release` → 如实描述配套材料；结论段同类表述一并修正；匿名稿与中文稿同步 |
| 4 | 旧签off 加 STATUS 头注 | 5 份旧签off 头部加 `STATUS` 行；新增 `docs/decisions/DECISION_LOG.md`（单一真相源） |
| 5 | 中文署名与 arXiv 一致 | `papers/readkv_v2_zh/main.tex` 改为单作者 `Zhang Xuein <zxm0813@gmail.com>` |
| 6 | SQuAD 锚点按冻结值补入 | canonical 稿新增 `sec:squadanchor`（0.1975 / 0.0051 / 0.0014，EM 全 0，seed0/240，`exploratory_disclosure`）；引言、局限、数据可得性段同步；删除全部 "not used as evidence" 表述 |
| 7 | 重跑顶层产物（PI 授权覆盖） | `reports/consistency_report.json`：64 项（原 43）；`reports/bootstrap_summary.json`：60 项（原 31），含 12 个 2×2、12 个序列评分、6 个 `_b0` |
| 8 | pinned 代码哈希审计 | `scripts/pinned_code_hash_audit.py`；`reports/pinned_code_hashes.json`：27 个权威 run 全部钉住自身 commit，21 个相对 HEAD 漂移（仅信息字段，不改动 consistency_check 判定） |

**重跑后的重要发现**：`consistency_report.json` 现为 64 项、6 ok / 58 fail。失败主因是 `run-producing code differs between config.git_hash and HEAD`（50 项）——这正是 HEAD 移动导致 `run_code_unchanged_vs_head` 不稳定的问题；pinned 审计提供了不随 HEAD 移动的基准。此外仍有 9 项 `unknown model_pair`、8 项 `no-git`、17 项旧 commit 缺代码路径等真实缺口。**未放宽任何检查门槛**；这些失败如实保留，待 PI 后续裁决是否补元数据 / 修 provenance。
