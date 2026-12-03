# 稿件版本登记（Manuscript Versions）

> 依据：真实 PI 决策 `docs/decisions/pi_directive_2026-11-27.md`（2026-11-27，决策 2：arXiv 稿为 canonical）。
> 本文件只登记状态，不改任何稿件正文或数字；各目录另含 `VERSION_STATUS.md` 头注。

## 1. 状态表

| 目录 | 状态 | 说明 | 可否作为投稿源 |
|---|---|---|---|
| `papers/readkv_v2_arxiv/` | **CANONICAL** | 审计定位稿（2026-11-27 第二轮，audit2）：新标题 *Auditing Paired Counterfactual Benchmarks for Cross-Model KV Cache Transfer*；16 页；新增主效应分解、置换基线、矩匹配对照、偏相关/AUC、残余骨架重叠；SQuAD 降为一句局限、v3 GPU 降为附录 A；新增数字由 `audit2_tables.tex` 生成。署名五位作者（Zhang Xuemin 等），与决策 5 的单作者记录冲突，**待 PI 书面确认** | **是（唯一）** |
| `papers/readkv_v2_draft/` | HISTORICAL-REFERENCE | 长稿，停留在 v2.8 口径；`notes.md` 曾误记锚点「已补入」，不再作数字来源 | 否 |
| `papers/readkv_v2_tmlr_anonymous/` | DERIVED-SUPERSEDED | 曾为 TMLR 匿名候选；摘要含已修正前的事实错误表述；权威源已改为 arXiv 稿 | 否 |
| `papers/readkv_v2_zh/` | DERIVED-NON-AUTHORITATIVE | 中文说明版；**署名仍为单作者，已与 canonical 稿的五作者不一致**（不改派生版）；摘要措辞同步；不作投稿源 | 否 |
| `papers/readkv_v2_arxiv_cetc/` | SUBMISSION-COPY | 2026-12-03 canonical 稿的逐字副本，**仅署名邮箱改为 `姓名全拼@cetc.com.cn`**（如 `zhangxuemin@cetc.com.cn`；Yu Junpeng 原邮箱已符合规则）；正文、数字、图、文献零改动；19 页 | 是（邮箱版） |
| `papers/readkv_v2_arxiv_zh/` | DERIVED-TRANSLATION | 据 2026-12-03 修订的中文译写版（非逐句直译）；18 张表数值逐表核对一致、正文数字与英文版对应；6 张中文图由同一作图管线重绘；署名邮箱 `cetc.com.cn`；20 页；不作英文投稿源 | 否（中文稿） |
| `papers/readkv_v2_zh/白话版.*` | DERIVED-NON-AUTHORITATIVE | 白话版含非冻结数字（21.78/0.82/0.14），仅供说明，不得引用 | 否 |

## 2. 数字单一来源

- 主结果：`reproduce.py` → `results.json` / `evaluation.json` → `results*.tex`；并对照 `reports/bootstrap_summary.json`、`reports/audit_2x2_l_ci.json`、`reports/audit_2x2_formal_summary.json`、六个 `audit_seq_*_b0` run。
- audit2 新增分析：`reports/audit2_reanalysis.json`（由 `scripts/audit2_reanalysis.py` 生成），
  再经 `scripts/audit2_tables.py` 生成 `papers/readkv_v2_arxiv/audit2_tables.tex`；
  口径见 `docs/audit/audit2_reanalysis_results.md`。
- SQuAD 锚点：`reports/anchor_eval_summary.json`（冻结值 0.1975 / 0.0051 / 0.0014，seed0，n=240，首参考答案）；2026-11-27 起**不再作为证据**，只在局限中一句。
- v3.0 初步结果：`papers/readkv_v2_arxiv/supplement/v3_gpu/independent_analysis.json` 与该目录 13 个 run 的 `config.json` / `metrics.json` / `scores.jsonl`；**初步、非主证据**，正文仅附录 A。
- 顶层 `README.md` 的「权威数值」表述应指向上述来源，而不是任一版本的 `notes.md`。

## 3. 维护规则

1. 任何数字修改只改 canonical 稿，并同步冻结产物；派生版本不再编辑。
2. canonical 稿变更后，需重新生成 `supplement.zip`（若投稿需要）并更新 `arxiv_conversion_notes.md`。
3. 旧 `main.pdf`、`supplement.zip` 移入归档目录，不与 canonical 源并列。
4. 版面：canonical 稿已由 agent 用 MiKTeX 25.12 编译并做逐页版面审计（16 页、0 overfull box、0 引用悬空、图表均在首次提及后 2 页内；证据见 `reports/latex_audit/`）。投稿前由真实 PI 复编译确认并签署；agent 不代为投稿。
