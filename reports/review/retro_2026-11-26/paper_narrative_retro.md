# 论文线 · 叙事与证据强度复盘

> 来源说明：原派 `paper-reviewer-a` 因额度不足失败。本文件由主会话基于既有终审 `reports/review/paper_a_final.md`（Paper Reviewer A，2026-11-23）、其他冻结审稿与我对匿名稿 / arXiv 稿的独立只读核验撰写。**这是替代性复盘，不是一份新的独立跨模型审稿。**
> 不改论文、代码、数据、判据、运行产物。自动审稿结论只作批评候选。

## 1. 结论摘要

1. **主叙事正确且已稳定**：负面 / 实证 / 数据审计 / 失败边界定位；贡献(1)(2) 撤回、(3) withheld；主终点未评估；封存 test 未评测；real=0；exploratory 强度边界——在终审中被逐条核实，无阻塞项。
2. **但"叙事"当前分裂为两个版本**：匿名稿写「第二模型对、封存测试未评测」；arXiv 稿写「held-out split 300 对、16 族、一个额外模型对」并报告结果。这是叙事—证据一致性的最大风险（**需 PI 裁决**）。
3. **SQuAD 锚点叙事缺失**：匿名稿 line 222 的 "An earlier SQuAD anchor was floor-limited... not used as evidence here" 未按 P5 §4.1 补入冻结数值，且「not used as evidence」的替代句会削弱披露完整性。
4. **摘要存在一处事实性错误**[已核实]：line 21 写 "A pre-declared equivalence test ... succeeds in one of three seeds"，与表格不符；另 "We release the repaired benchmark" 无对应发布物。
5. **p 值措辞强度不统一**：arXiv 稿加 "uncorrected exploratory"（line 47），匿名稿 line 118 仅写 "two-sided p=0.010"，草稿与中文版更强（"显著"）。须统一加未校正、探索性限定。
6. **封面信风险**：`p5_final_signoff.md:61` 提议以「可复现数据审计方法论」规避 audience too narrow，与论文自我限定冲突（M3）。
7. **相关工作章节级细节**：CacheLink 四臂诊断、N3 value-reuse bias、N7 对照设计经包级披露未全文核验，但正文以既定事实陈述。
8. **负面结果披露充分**：终审确认 Adverse 5 条 + Limitations 7 条在位；无掩盖，图表无伪造机制 / 消融 / 泛化图。
9. **图表口径分歧**：终审认为文本示意图是诚实标注；论文线 B 认为匿名稿已有 6 张真实 PDF 图（**[已核实]** fig1/2/3/4/6/7 接入，fig5 未接入）；两说并不冲突，但 P5 签off 中「图仍为文本占位符」的说法已过时。
10. **定位可维持**：作为 modest empirical / negative result，叙事不需要增强；需要的是版本一致与措辞收紧。

## 2. 发现清单

### P0 — 阻塞
- **N-1 版本叙事冲突**（同 D-1/R-2）：arXiv 稿 line 62、128、141、333、1078–1115 报告额外模型对与 held-out；匿名稿 / 长稿明确写未评测。两版不能同时投递。
- **N-2 摘要 "succeeds in one of three seeds"**[已核实]：与写作者核对的表格不符（seed 1 三对照全等价，seed 2 仅随机对照等价，seed 0 无）。需工程侧确认后改写，不得自行挑口径。

### P1 — 应修复
- **N-3** SQuAD 锚点未补入正文（匿名 222 等），且未用 `exploratory_disclosure` 定性。
- **N-4** "We release the repaired benchmark" 在补充包中无对应发布物，需删改或落实发布。
- **N-5** 四版本 p 值措辞不统一（见结论 5）。
- **N-6** cover letter 措辞上限与论文自述冲突（M3）。
- **N-7** 相关工作章节级细节未全文核验。
- **N-8** 摘要字数约 280–300 词（写作者估计），超 P5 的 200 词上限；终审对 arXiv 稿记账为 171/191 词，两版不同，须以 canonical 稿为准重新计数。

### P2
- **N-9** `fig5_controls.pdf` 未插入匿名稿，需插入或删除并同步 README。
- **N-10** 中文版 5 人署名与决策 6 冲突（工程线 P0，已核实）；若中文版随投须先解决。
- **N-11** 长稿结论段 "positive empirical results" 与负面稿定位冲突。
- **N-12** 匿名稿缺 Table 1（切片与分母）与预算表，读者难复核样本构成。

## 3. 优化建议（按优先级）

1. **PI 裁决 canonical 与 v3 去留**后，一次性统一所有稿件的「第二模型对 / held-out / 封存 test」叙事（N-1）。
2. 改写匿名稿 line 21 的等价检验表述，使用从 scores.jsonl 重算后的准确描述（N-2）。
3. 按写作线 §4 的草案补入 SQuAD 锚点，保留 `exploratory_disclosure` 与全部限定语（N-3）。
4. 删除或落实 "We release the repaired benchmark"（N-4）。
5. 四版本 p 值统一为 "exploratory, uncorrected for multiple comparisons"（N-5）。
6. cover letter 以 `main.tex:813–816` 为措辞上限，不写通用审计方法或一般泄漏教训（N-6）。
7. 相关工作改为摘要级措辞或完成全文核验并留痕（N-7）。
8. 以 canonical 稿重新计数摘要词数（N-8）。
9. 插入或删除 fig5，同步 README；清理白话版非冻结数字（N-9）。
10. 中文版署名由 PI 裁决（N-10）。

## 4. 不建议做的事

1. 不恢复贡献(1)(2)，不写方法增益、机制定位、跨源普适性。
2. 不把 SQuAD 锚点解读为外部效度验证，不与合成 CI 合并。
3. 不为了「显得更强」而删除 exploratory / 单信号 / 单对等限定语。
4. 不在 canonical 未定前同时修改四个版本（会造成新的漂移）。
5. 不把 "p=0.010" 写成「显著」而不加未校正说明。

## 5. 需 PI 裁决的开放问题

1. canonical 稿与 v3 去留（同前）。
2. 摘要词数上限按哪版执行。
3. 语料是否发布、以何种形式发布（影响 "We release" 的真实性）。
4. 中文版是否随投及署名处理。
5. 封面信 audience 顾虑与 modest contribution 措辞冲突如何解决。

## 6. 自我声明

- 撰写者：主会话（Hy4 flash Free），替代失败的 `paper-reviewer-a`。**非跨模型独立审稿**；公司独立性要求（协议 §6.8）仍未满足，建议 PI 在额度恢复后补一次真正的 Paper Reviewer A 独立审阅。
- 依据：`reports/review/paper_a_final.md` 全文、`paper_evidence_ledger.md`、`manuscript_final_compliance_review.md`、`reports/review/retro_2026-11-26/writer_paper_optimization_plan.md`，以及对匿名稿 line 21/222、arXiv 稿 held-out 段落的 grep 核验。
- 局限：未逐行通读匿名稿全文（依赖既有终审 + grep）；未联网核验 TMLR 政策与引用；本报告不替代 PI 签off。
