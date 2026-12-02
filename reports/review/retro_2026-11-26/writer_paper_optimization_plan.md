# 论文线 · 写作与版本治理优化方案

> 来源：子代理 `writer` 的回报。该子代理因 `reports/review/**` 写入权限被拒未能落盘，由主会话代为整理写入。
> 核实状态：标注 **[已核实]** 的由主会话独立复核；其余为写作者只读检索结论。
> 写作者已声明：未修改任何论文、代码、数据、判据或运行产物；未运行编译。
> 重要：写作者与 writer 同模型自审，不构成独立审稿意见。

## 1. 结论摘要

1. **[已核实 — 阻塞] 版本冲突**：`readkv_v2_arxiv/main.tex` 把 v3 GPU 补充（4B→1.7B、300 对 held-out、13 格）写入正文与摘要；而 v3 判据 `gpu_followup_v3.0.yaml` 写明「结果另立新研究、不纳入当前稿件」，且把三份论文目录列为只读。匿名稿与长稿则写「第二模型对、封存测试未评测」。**需 PI 裁决。**
2. **[已核实 — 阻塞] SQuAD 锚点未补入匿名稿**：匿名稿 line 222 仅写 "floor-limited... not used as evidence"；冻结值 0.1975 / 0.0051 / 0.0014 见 `reports/anchor_eval_summary.json:59`。白话版给出的 21.78 / 0.82 / 0.14 不是冻结产物，不可引用。
3. **[已核实] 匿名稿摘要存在事实错误**：line 21 写 "A pre-declared equivalence test ... succeeds in one of three seeds"，与写作者核对的表格不一致（seed 1 三对照全等价、seed 2 仅随机对照等价）；并写 "We release the repaired benchmark"，但补充包内无对应发布物。
4. **[已核实] 数字冲突**：A11 seed 0 的 first-token 差距，长稿为 43.5、匿名稿为 45.7，需工程侧从 `audit_seq_A11_s0_b0/scores.jsonl` 复算统一，**不得取平均**。
5. **[写作者自述] 记录失实**：`readkv_v2_draft/notes.md` 声称锚点数值、`tab:anchor`、squad 引用「已补入」，经 grep 核实均不存在。
6. canonical 建议：`papers/readkv_v2_tmlr_anonymous/`（TMLR 模板、匿名、数字由 `reproduce.py` 生成宏）；切换需 PI 确认，并由审稿人重出 compliance note。
7. 工时估计：阻塞项约 20–28 人时；P0+P1 合计约 30–40 人时（粗估）。

## 2. 版本治理

| 目录 | 建议状态 | 处理 |
|---|---|---|
| `readkv_v2_tmlr_anonymous/` | CANONICAL（待 PI） | 唯一正文源 |
| `readkv_v2_arxiv/` | DERIVED-HOLD | 含 v3，PI 裁决前不公开；不单独改数字 |
| `readkv_v2_zh/` | DERIVED-NON-AUTHORITATIVE | canonical 冻结后同步；白话版标「非权威」 |
| `readkv_v2_draft/` | HISTORICAL-REFERENCE | 不再编辑；`notes.md` 不再作数字来源 |

- 只加不删：新增 `docs/manuscript_versions.md` 登记状态；各目录新增 `VERSION_STATUS.md`；旧 `main.pdf` / `supplement.zip` 移入归档目录。
- README line 76、81、193 更新：「权威数字来源」改为 `reproduce.py` 输出与 `anchor_eval_summary.json`，而非 `notes.md`。
- 数字单一来源：主结果走 `reproduce.py → evaluation.json → results*.tex`；SQuAD 建议新增生成分支；prose 数字用 `scripts/check_manuscript.py` 扩展检查。

## 3. 逐节修改清单（阻塞项）

| ID | 位置（匿名稿行号） | 问题 | 建议 | 工时 |
|---|---|---|---|---|
| B1 | 全局 | 无 canonical | 按 §2 | 1h + PI |
| B2 | arxiv 多处 + 摘要 | v3 内容与冻结 invariants 冲突 | 派生稿移除 v3；由 PI 决定 | 1–2h |
| B3 | 匿名 222；长稿 170–171、899–900；arxiv 172–173、1247；zh 242；白话 184 | SQuAD 未补 | 插入 exploratory 表与段（§4） | 3–4h |
| B4 | 匿名 21 | seed 表述错 | 改为「seed 1 全部三对照、seed 2 仅随机对照；seed 0 无」 | 0.5h |
| B5 | 匿名 21、34 | 发布承诺无物可依 | PI 决定发布方式，或删去 "release" | 0.5h + PI |
| B6 | 匿名 `SequenceRows` vs 长稿 `tab:seqL`/`tab:seqdiff` | A11 s0 first 45.7 vs 43.5 | 工程侧从 scores.jsonl 复算，各版本统一 | 工程 2–3h |
| B7 | 白话版 184、393 | 非冻结数字 | 删除，改冻结口径 | 1h |
| B8 | 匿名稿全篇 | 缺 real=0 / M4 受阻披露 | 从长稿 353–356 移植 | 1h |
| B9 | 匿名 21 | 摘要约 280–300 词，超 P5 的 200 词 | 压缩并计数 | 1.5h |
| B10 | 全篇 | 缺 LLM 使用披露 | PI 提供事实；核验 TMLR 当期政策；agent 不代签 | 0.5h + PI |
| B11 | 匿名 40；长稿 141–168 | 相关工作对未全文阅读的论文作章节级描述 | 降级为摘要级描述 | 2h |
| B12 | 补充包与 README | zip 与当前生成物不一致；README 含 "named drafts/arXiv" | 重建补充包；删除该表述 | 2–3h |

**P1 要点**：贡献(1) 的 "defect taxonomy and audit protocol" 边界过近，改描述性；引言写明两项撤回论断；补独立相关工作与结论节；方法节加「预先规定 vs 事后审计」时间线（日期需 git 核实）；δ 边界的「声明先于查看」说法需核实；多重比较 p 值标未校正；长稿 2×2 下界措辞错误；"four-fold" 与 "3.5–4×" 统一；匿名稿缺 Table 1（切片与分母）和预算表；`fig5_controls.pdf` 未插入，需插入或删除并同步 README；长稿结论段 "positive empirical results" 属包装。

## 4. SQuAD 锚点补入草案（需 PI 确认）

- **数字口径**：Self F1 0.1975；affine Joint F1 0.0051（2.6%）；kd Joint F1 0.0014（0.7%）；EM 全为 0；n=240，seed 0，首参考答案。全参考重算（0.2178 / 0.0082 / 0.0014）无冻结产物，**暂不引用**。
- **§4.1 五要求**：(1) 数值入表；(2) `exploratory_disclosure`，写明 affine 方向复现、kd 同样坍塌；(3) 有限标准 QA 观察，不替代反事实评测、不恢复贡献、不与合成 CI 合并；(4) 删除所有 "not used as evidence" 句；(5) 补引用（匿名稿需加 `squad16`，`squad18` 已在 bib 未引用）。

草案段落（英文，供 PI 确认，非定稿）：

> To check whether the affine failure appears on a standard extractive QA task, we evaluated the native reader and two transferred arms on 240 answerable questions from two articles of the SQuAD 2.0 development set (CC BY-SA 4.0; used for evaluation only), seed 0, first reference answer per question. The affine Joint F1 falls from 0.1975 to 0.0051, in the same direction as the synthetic failure. The distillation Joint F1 also falls, to 0.0014, so this anchor does not reproduce the synthetic contrast in which distillation retains more of the native score. EM is zero in every arm; we do not identify the cause. With one seed and 240 questions from two articles, we report the anchor as an exploratory disclosure. It does not establish cross-source external validity, does not replace counterfactual evaluation, and is not pooled with the synthetic confidence intervals.

- **删除清单**：匿名 222；长稿 170–171、899–900；arxiv 172–173、1247–1256；zh 242；白话 184。P5 原指 line 380 的 "any future external anchor evidence" 已不在稿件中，但其替代句同样需删。

## 5. 编译与排版检查清单（临时目录执行，不覆盖正式 PDF）

- TMLR：核对 `tmlr.sty` revision；匿名字段为空；`pdfinfo` 检查元数据；grep `Zhang / Xuein / zxm0813 / gmail / /root/ / E:\ / Workspace / readkv_v2_arxiv / readkv_v2_draft`。
- 日志：无 undefined refs、无 "Missing $"、bibtex 无 empty / not-found 警告。
- 宽表：`tab:control-test`（6 列，高风险）、`tab:sequence`（8 列，高风险）、`tab:datafix`（中）、`tab:gpu-supplement`（随 B2 处理）、`tab:factorial`（中）。
- 图：匿名稿 6 图已接入（主会话 grep 确认 fig1/2/3/4/6/7 的 `\includegraphics`，**fig5 不在其中**）；长稿 `\fbox` 文字示意不得出现在投稿稿。
- 产物：`main.pdf`、`supplement.zip` 移入归档；`__pycache__` 投稿前删除（先确认未被 git 跟踪）。

## 6. 不建议做的事

1. 不把 v3 结果放入任何论文稿件（除非 PI 另行裁决）。
2. 不恢复 CF-RCT 方法段（从未训练或评测）。
3. 不把 SQuAD 与合成 CI 合并；不用 "floor-limited" 或 "because the base model…" 因果句。
4. 不写 "we release"，除非发布物已存在。
5. 不取 43.5 与 45.7 的平均，不自行选择其一。
6. 不删除任何版本目录。
7. 不在 cover letter 写 "general audit methodology" / "new audit method" / "general leakage lesson"。

## 7. 写作者自我批评

1. `notes.md` 的「已补入」声明未核实即写入，属失实记录。
2. 白话版「数字完全一致」的自称未核实。
3. Related work 对未全文阅读论文作方法级描述，属包装。
4. 长稿结论段 "positive results" / "establishes" 不符合负面结果稿定位。
5. 对未校正 p 值使用「显著」。
6. 遗漏 real=0、LLM 披露、第二模型对口径统一。

## 8. 需 PI 裁决的问题

1. canonical 切换。2. v3 是否移出所有稿件。3. 是否公开 arXiv 及用哪版。4. SQuAD 全参考重算是否纳入。5. 语料发布方式。6. 标题是否去 "Reverses"。7. 摘要 200 词上限是否执行。8. 多重比较是否校正。9. LLM 使用事实与披露。10. 白话版是否保留。11. δ 时间线是否核实。12. `submission_gate.md` 的 reproducibility 依据是否需重判。

## 9. 自我声明

- 模型：Claude Haiku 5.5（`opencode-go/claude-haiku-5-5`），同源自审，不构成独立审稿。
- 已读：`papers/readkv_v2_tmlr_anonymous/main.tex` 全文、`results*.tex`、README；`readkv_v2_draft/main.tex` 与 `notes.md` 关键行；arxiv、zh、白话版关键行；`p5_final_signoff.md`、`p5_cover_letter_cap.md`、`gpu_supplement_ruling.md`、`protocol.md §10`、`submission_gate.md`、`anchor_eval_summary.json` 等。
- 未核实：arxiv 全文、文件 mtime、TMLR 当期政策、全部 bib 条目、所有数字重算；未编译。
- 主会话已核实：`anchor_eval_summary.json:59` 的冻结值；匿名稿 line 21 的 "succeeds in one of three seeds" 与 "We release the repaired benchmark" 原文；匿名稿 6 图接入（fig5 未接入）；arxiv 稿的 held-out / 第二模型对段落。
