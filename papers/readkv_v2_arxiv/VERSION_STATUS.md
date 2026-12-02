# VERSION STATUS: CANONICAL

本目录是唯一 canonical 投稿源（真实 PI 决策 `docs/decisions/pi_directive_2026-11-27.md`，2026-11-27）。
- 所有修改只在本目录进行；其余论文目录均为派生 / 历史版本，不再编辑。
- 2026-11-27 第二轮修订（audit2）：按 `docs/audit/audit2.md` 重写为审计定位
  （新标题 *Auditing Paired Counterfactual Benchmarks for Cross-Model KV Cache
  Transfer*），纳入 Phase 0/1 新分析（主效应分解、族内置换基线、矩匹配随机对照的
  重新解读、偏相关/AUC、残余骨架重叠），删除 CF-RCT / 未评估主端点 / 机器标签 /
  SQuAD 证据节，GPU 补充实验降为附录 A 的 prelim 说明。新增数字由
  `scripts/audit2_tables.py` 从 `reports/audit2_reanalysis.json` 生成
  `audit2_tables.tex`，不手写。当前 PDF 16 页、0 overfull box。
- v3.0 GPU 结果仍按 PI 决策标为 **preliminary**，正文只在附录 A 作非证据性说明。
- SQuAD 锚点不再作为证据：正文只保留一句局限说明；`sec:squadanchor` 已删除。
- 署名：五位作者，按前作《Beyond Representation Fidelity》的写法——
  Zhang Xuemin, Zhong Liheng, Hu Liangbin, Yu Junpeng, Yi Kun
  （通讯邮箱 zxm0813@gmail.com，各作者邮箱见标题脚注）。
- 状态索引：`docs/manuscript_versions.md`；本轮逐项完成情况见
  `docs/audit/audit2_status.md`。
