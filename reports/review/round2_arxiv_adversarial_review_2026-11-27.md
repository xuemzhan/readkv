# 第二轮审稿报告 — arXiv 稿（含前作自引后）

日期：2026-11-27
稿件：`papers/readkv_v2_arxiv/main.pdf`（22 页，五作者署名 + 两篇前作自引后的版本）
方法：独立审稿 agent（无本项目上下文，仅读 PDF 与 `docs/raw/` 两篇前作）+ 主线 agent 逐条复核（对照冻结产物、源码实现、表格数值）；**先复核、后采信**，独立意见中被证伪的条目在下文明确标注。

---

## 1. 结论

| 维度 | 独立审稿人评分 | 主线复核后判断 |
|---|---|---|
| Soundness | 4/10 | 5/10：数值与自身表格一致，但推断单位（8 簇）、等价性检验（δ=2、未校正）与"反转"的措辞仍弱于同行评审线 |
| Significance | 3/10 | 4/10：这是基准审计论文，价值在缺陷分类与版本对照，而非新方法 |
| Clarity | 4/10 | 6/10：桌面排版已修好（0 overfull、0 重叠），但 17 表 6 图 / 22 页 + 394 词摘要仍偏"实验报告"体 |

独立审稿人给 **reject（main track）**。我的判断：以当前形态投 main track 风险确实高；若定位为 **benchmark-track / 负结果审计**，并完成下节"未处理项"中的 1--2 项，可到 major revision 水平。已按本轮意见修掉 7 处可安全修正的问题（见 §2），其余 5 项属"需 PI 决策或需重算"，未擅自改动（见 §3）。

---

## 2. 本轮已修（可直接复核）

| # | 问题（来源） | 修法 | 位置 |
|---|---|---|---|
| 1 | **自引过度归属**：原句把"affine 保持双侧正确率 + value-consumption 机制"直接挂在 `zhang2026beyond` 上，但该 PDF 全文 0 次 "counterfactual"、0 次 "dual"（审稿人 + 我各自复核一致） | 引文只承担它确实说过的话（修正评测器下的负结果、routing/consumption 分解；`zhang2026cache` 的 identity-control 审计）；被撤回的反事实结论改述为"我们自己在 `cf_pairs` 上的早期分析"，并加脚注说明该语料与旧分析记录在配套包内、不在两篇前作中 | §1 第 2 段 + 脚注 1 |
| 2 | **"Reverses" 强于区间证据**：正文 §6.7 自述"稳定正向方向并未由区间确立"，标题/摘要则说反转 | 摘要改为 "reverses … at the point-estimate level"；结论段同步；标题保留（反转是对"点估计层面旧结论"的陈述，且文中已披露区间） | Abstract, §9 |
| 3 | **摘要括号里的量对不上**：说 contrast 幅度降 21.7 点，括号却写 A11 的 `L` 61.7→40.0；对比表 16 应为 66.7→45.0 | 改为 `(66.7→45.0 on all 60 validation pairs)` | Abstract |
| 4 | **摘要与补充材料口径冲突**："at most eight template families" vs §6.10/§8 的 16 | 改为 "at most eight template families **in the main analysis**" | Abstract |
| 5 | **"no larger than" 读作已确立**：seed-2 zero-cache 差为 −1.09 [−2.25,+0.07]，区间含正值 | 摘要、§7、结论均加 "at the point-estimate level / in point estimate" | Abstract, §7, §9 |
| 6 | **9 个 TOST 未校正**：最小 p=0.014，Holm 下无一存活（复算：0.05/9=0.00556） | 正文补一句"按单检验报告、未做多重校正；Holm 校正下无一存活，故不在 family-wise 层面主张等价"（不引入新数字） | §6.5 |
| 7 | **等价性结论表述不一**：摘要"seed 1 三对照 + seed 2 随机对照"vs §7/§9"succeeds in only one of three seeds" | 统一为"succeeds for all three controls in only one of the three seeds, and no verdict survives a multiplicity correction" | §7, §9 |
| 8 | **`dual_correct`/`coverage` 从未定义** + 排版出现 "coverage coverage" | 依据实现 `src/readkv/evaluate/counterfactual.py:170,240` 补定义：dual_correct = 接收方 argmax 在两份文档上都选对的配对比例；coverage = 落在 Self-valid 子集的比例 | §5.3 |
| 9 | **图 1 与表 1 计数口径被误读**（审稿人把 4/4/5 与 18、2/5/1 与 ≥15 当作矛盾） | 复核结论：图 1 是"每个 seed、验证集侧"的计数，表 1 是全语料（含 train↔test）计数，二者不可相加；已在图 1 题注写明 | Fig. 1 caption |

复核后**不成立**的审稿意见（记录以免误导 PI）：

- "18 (7 in test) 与图 1(a) 的 4/4/5 相加为 20，矛盾"：三个 seed 是不同数据种子，计数不可相加；图 1 也明写是 validation 侧。
- "≥15 groups 与图 1(b) 的 2/5/1 矛盾"：同上，且 ≥15 含 train↔test 整对重叠，图 1(b) 只数 calibration↔validation 的文档字符串。
- "正文自相矛盾（摘要说 seed 1+seed 2 成功，结论说只有一个 seed）"：语义可通（"三个对照全部成功"只发生在一个 seed），但表述确实含糊——已按第 7 条统一。

---

## 3. 未处理、需要决定的事项

| # | 严重度 | 事项 | 为什么没动 | 建议 |
|---|---|---|---|---|
| A | **BLOCKER**（已决议） | 被审计的 `cf_pairs` 基准与"被撤回的旧结论"没有可公开检索的出处：两篇前作都不含该语料 | 第三轮按用户授权改为"本稿是首次公开描述" | **已落地**：引言改为"our own earlier counterfactual analyses on the paired benchmark cf_pairs"，并明写 *this paper is the first public description of that analysis and of the corpus*；脚注删除（句子已承担该职责） |
| B | **MAJOR**（已决议） | 摘要原为 363 whitespace tokens（旧 notes 记作"186 tokens、未超 200 词上限"，属记账错误） | 第三轮压缩，边界陈述一条不删 | **已落地**：摘要压到 266 tokens，所有数字与边界句保留；见 `arxiv_conversion_notes.md` §4、§9 |
| C | **MAJOR** | 推断单位只有 8 个 `template_family` 簇（序列主分析 6 簇），百分位 bootstrap 在 8 簇下覆盖不足；"区间重叠"不是检验，验证集上缺 affine−kd 的**差值区间** | 需从归档逐对分数重算统计量（会产生新数字，按项目规则须 PI 授权） | (a) 补做簇级 t / wild cluster bootstrap；(b) 报 affine−kd 的 E_CF 差值 95% 区间（held-out 已有 +1.48 [−0.98,3.94]，可作模板） |
| D | **MAJOR**（部分落地） | δ=2 的等价边际无来源、无敏感性 | 敏感性需重算；但边际的**含义**可直接解释 | **已落地一半**：§6.5 现在说明 2 个 log-probability 单位 = 候选 A/B 几率比 $e^2\approx7.4$，即容忍七倍几率差；δ∈{1,2,3} 敏感性仍需重算 |
| E | **MAJOR** | §6.10 GPU 补充自曝"G1 未放行、无 PI 授权文件、无 git commit、外部方法复现门未过"，却占约 1.5 页 | PI 裁决要求"保留并标 preliminary" | **部分落地**：§6.10 开头已加"为何仍报告"（唯一关于 held-out 切分与第二个模型对的证据）并声明不支撑 §7--§9 任何结论；移附录未做（改结构会动全部交叉引用） |
| F | MINOR | 17 表 6 图 / 22 页，表 3--5、7--9、12--16 可合并或移附录；§4.2 缺陷分类只占 1 页却承载核心贡献 | 结构调整影响所有交叉引用，且需 PI 同意 | 投期刊版时把「权重约定表、扩展序列评分两表」移附录，正文只留主对照表 |
| G | MINOR | Table 15 缺 A00 列，读者无法用 Table 16 自查对比（seed 1 的 A00 在三种 reading 下恒为 −5.0） | 该数字是推导量，不在冻结表中单列 | 若允许，在 Table 15 增 A00 行；否则在题注说明对比 = A11 − A00 |
| H | MINOR | 图 4（fig7_ecf.pdf）子图 (b) 的图例压在 A11 折线上，末字被线穿过，读作 "rebuilt / rebuild" | 该 PDF 是冻结资产，canonical 包内没有生成脚本（生成脚本在 `papers/readkv_v2_tmlr_anonymous/figures/gen_fig7_ecf_validity.py`，属派生目录）；重生成会改动已提交的二进制图，需 PI 同意 | 若重生成，只需把该子图 `ax.legend(loc="lower right")`；数据不变 |

---

## 4. 关键论断与证据对照（复核结论）

| 论断 | 证据 | 结论 |
|---|---|---|
| 18 个退化必翻转对、≥15 组跨切分逐字重叠 | Table 1（全语料）与 Figure 1（验证集逐 seed） | 一致，但**口径不同**（已加题注） |
| gap 从 −5.0--3.3 变为 23.3--61.7 点 | Table 10 的 12 个 cell--seed | 数值一致；区间层面 3/6 跨零，措辞已限定为点估计 |
| seed 0 对 zero-cache 名义更小（p₂=0.010） | Table 6 | 一致（p=0.0099） |
| 等价性：seed 1 三对照、seed 2 随机对照 | Table 6 | 一致；但 9 检验未校正（已补说明） |
| 秩关联 −0.436 vs +0.435 | Table 8 | 一致（pooled 180，描述性、无 p 值） |
| 序列评分使对比幅度降 21.7 点 | Table 15/16 | 一致，摘要括号已改正为 66.7→45.0 |
| 8/6/16 个簇、均 <24 | §5.4、Table 3/5/17 | 一致 |
| 61 个长度失配对全在 F5 | `reports/data/data_fix_report.md:75` | 一致 |

---

## 5. 现在的关键路径

第三轮已把两件"一击致命"的事解决掉：**被审计对象钉死为本文首次公开描述**（§3-A），**摘要压到 266 tokens**（§3-B）。剩下真正影响审稿判断的只有一件：

- **推断单位（§3-C）**：8 簇下的"区间是否重叠"不是检验。要把它变成"统计上分不开"，需要在归档逐对分数上重算两件事：簇级检验（t 或 wild cluster bootstrap）与验证集上 affine−kd 的 E_CF 差值区间。这会**产生冻结产物之外的新数字**，按项目规则须 PI 授权后由统计脚本产出；论文正文已用 exploratory 标注并明确"不做总体推断"，因此这是加分项而非硬伤。

其余（表格合并、图 4(b) 图例重生成）属润色级，改的是已提交资产，收益小于风险。

## 6. 本轮改动的可复核性

- 重编译：`reports/latex_audit/scripts/build_paper.ps1` → 22 页、**0 overfull**、0 未解析引用；
- 版面审计：`reports/latex_audit/scripts/audit_layout.py` → 0 重叠、0 出界，仅 5 项"图表距首次提及 2--3 页"；
- 逐页渲染：`reports/latex_audit/v3/`；
- 摘要词数：394（脚本 `count_abstract.py` 与 PDF 实测一致，换算说明见 `arxiv_conversion_notes.md` §4）。
