# readkv 研究路线深度复盘：从 CF-RCT 到失败边界 / 数据审计研究

> 日期：2026-11-26  
> 范围：研究问题、路线、决策链、统计与协作流程；不审改论文正文，不替 PI 作 Go/No-Go。  
> 证据边界：只读仓库文档与已有分析；未运行训练、实验或统计脚本。下文 **P0/P1/P2 是复盘整改优先级，不是阶段编号，也不是新的阶段裁决**。P0 表示“若投稿材料仍有该问题，应在投稿前解决”。

---

## 1) 结论摘要（10 条以内）

1. **当前定位可以成立，但只能是很窄的描述性实证研究**：在一个合成反事实基准、固定模型/映射器与既定读数下，语料整版重建伴随结论翻转，并暴露基准构造与审计失误。它不支持“跨模型 KV 迁移普遍失败”“泄漏被证明是翻转原因”“通用数据审计方法”或“E_CF 已证明 utility–fidelity 解离”。
2. **最初的关键流程错误是数据就绪审计晚于 P1/P2 与贡献签 off**。V2.0 虽写了 split 隔离、退化对和簇级统计要求，但 P1 机器门只检查 `E_CF>0` 与一个含义狭窄的 `quality_pass`，没有真正检验“强基线下 utility-preserving distortion”。因此早期 GO 是“符合不完整机器规则”，不是充分科学识别。
3. **撤回旧贡献(1)(2)、暂停 P3、保留失败边界记录是正确且必要的**；但“P2 因机制对象不存在而必须立即取消”的理由过强。随后 kd_only 的情形 C 本身就是“utility 相对保持但 E_CF 非零”的探索性观察。永久取消 P2 可以是新颖性、资源与范围决策，不应再被叙述为逻辑上唯一选择；本报告不建议重开 P2。
4. **存在全局 forking-paths 风险，但不是所有后续分析都属违规**。v2.7/v2.8 在各自运行前冻结，属于局部前瞻；然而 2×2、整串评分、E3/E4/E7 重分析均是在看到负面结果或审稿批评后选择性追加。必须完整披露这条“选择性继续研究”链，不能把单次实验前冻结等同于整个研究项目被外部预注册。
5. **`E_CF` 的构念效度已成为比原始 gap 更重要的发现**。最新重分析显示它不能单独区分迁移效用，且在两个 mapper 上与 dual correctness 的秩相关方向相反；v3 的独立分析也出现 dual 差有支持而 `E_CF` 差不稳健。当前稿应把它降为描述性诊断量，绝不能事后把 dual 或 normalized E_CF 换名为原确认性主终点。
6. **2×2 只识别整体版本/任务构成敏感性，不识别单缺陷因果**。v3 的 E1 复核进一步显示，若校准端实际未发生单缺陷干预，就不能声称已估计去重、实体互斥或模板互斥的独立贡献。“数据缺陷制造/足以证明翻转”应改为“整版重建伴随翻转；缺陷归因未识别”。
7. **少簇统计不能靠计数技巧补救**。8 或 16 个 template family 的普通 percentile cluster bootstrap 只能作探索性不确定性描述；24 是本项目内部保守规则，不是统计学普适安全线。不得合并 val/test、pooled seeds、挑选 pair-level CI 或更换加权口径来“去掉 exploratory”。
8. **新颖性主要是具体、透明、可重算的自我审计案例，而不是首创泄漏教训、反事实评价框架或 affine 失败模式**。KV-Lingo/CacheLink 及 2026 年相近工作的全文、代码和实验口径仍未完成独立核验；不具备称当前内部 kd/MLP 为 faithful published baseline 的条件。
9. **TMLR 是条件性契合，不是低证据门槛的避风港**。modest contribution 可接受，但 claims 仍须 accurate、convincing、clear。该项目是对自身未发表管线的受控审计，不应仅靠“reproducibility of previously published claims”或 Reproducibility Certification 来论证 scope；更稳妥的是“controlled empirical audit / negative empirical result”。
10. **投稿前最重要的整改不是再跑实验，而是版本与主张收口**：统一“内部版本化前瞻计划 vs 回顾性审计”的表述，清理因果与完全可复现措辞，核对 P5 签 off 是否覆盖后续 v2.9 内容，并建立唯一决策/分析/证据清单。团队协作应从多角色反复签 off 简化为核心角色 + 风险触发的专项审查。

---

## 2) 发现清单

### 2.1 决策链复盘：每次转向的依据是否充分

| 决策节点 | 当时依据与合理性 | 复盘判断 |
|---|---|---|
| V2.0 提出反事实功能保真、三层贡献与决策树 | 事先明确若强基线接近 Self 或方法无效，应转边界/负面研究；也明确 `E_CF` 必须与 dual、flip、coverage、控制组同报（`docs/protocol.md:27–42,119–127,157–163,278–287`）。 | **问题选择可证伪，转向原则是好的**；但原则没有完全操作化进 P1 机器门，且新颖性调研未在投入 P2/P3 前形成足够强的否决门。 |
| 旧数据上 P1 GO、P2 放行与贡献签 off | kd 三 seed、provenance 修复与 E2 冻结判据被用来放行（`docs/decisions/final_signoff.md:26–46,50–59`；`docs/decisions/contribution2_final_form.md:11–35`）。 | **科学前提审查不足**。这些证据证明“通过既定计算与门槛”，不证明数据任务有效。完整泄漏/退化/结构模板审计在贡献签 off 后才完成，故早期正向签 off 过早。 |
| 数据就绪审计后暂停 P3、要求修复 | 发现 18 个退化对、至少 15 组逐字泄漏、实体共享、结构模板重合与簇退化；明确区分内部正确性与外部效度（`docs/decisions/data_readiness_ruling.md:9–17,25–38,47–59`）。 | **正确且避免了在污染 test 上继续消耗证据**。这也说明数据审计本应成为 P1 的硬前置，而非投稿前补救。 |
| 干净数据翻转后撤回贡献(1)(2)、取消后续正向路线 | affine 三 seed dual 坍塌，旧正向证据失去基础；事先给出 kd_only 的 A/B/C 三分支（`docs/decisions/clean_data_reversal_ruling.md:27–47,56–67,71–96`）。 | **撤回是充分的，A/B/C 预承诺有效防止看到 kd 后任意择支**。但在 kd 结果未知时宣称“机制对象已不存在”并立即取消 P2，科学理由不完全成立，见 P1-05。 |
| kd_only 情形 C 后转失败边界 + 数据教训 | kd 不 broken、仍有非零 `E_CF`；仅 8 族、单模型对、合成域，故只保留探索性观察（`docs/decisions/final_boundary_study_signoff.md:10–38`）。 | **处理总体克制**：没有借 C 恢复正式贡献(1)。后续仍须解决 `E_CF` 是否测到目标构念的问题，而不能仅靠“exploratory”保留 utility/fidelity 暗示。 |
| 2×2 与整串评分补充 | 2×2 回应“因果归因无对照”，整串评分回应读数稳健性；各自新增冻结版本后运行（`docs/decisions/gpu_supplement_ruling.md:23–52`；`docs/decisions/full_candidate_scoring_ruling.md:11–29`）。 | **局部先写后跑合规，但属于结果/审稿驱动的后续分支**。它们可增强描述性证据，不能追认原始翻转为外部预注册实验，也不能消除多重选择与选择性继续研究问题。 |
| v2.9 重分析与 v3 新研究 | E3/E4/E7 用归档数据重算；v3 另含 E1/E2/E5/E6，独立分析明确“当前 TMLR 稿维持只读”（`docs/audit/reanalysis_results.md:1–3`；`docs/audit/v3_gpu_analysis_2026-11-26.md:1–5,61–67`）。 | **必须保持研究对象与签 off 边界清晰**。v3 的 held-out 结果不能回流成 v2 “从未评测 sealed test”的证据，v2.9 新内容也不能默认被只覆盖 v2.8 的旧 P5 签 off 包含。 |

### 2.2 P0：投稿前阻塞级发现

#### P0-01　“预注册翻转”与项目自己的裁决直接冲突

- **发现**：`research_scope_update` 明确说，边界研究证据已经产出后再写 boundary prereg 属追溯性预注册，RQ1'–RQ4' 只是描述性重述（`docs/decisions/research_scope_update.md:172–182`）。但封面信上限仍写“具体预注册翻转案例 / a specific preregistered reversal case”（`docs/decisions/p5_cover_letter_cap.md:10–20,26–32`）。后续独立审稿也指出没有外部注册、权重约定事后变化，不宜统称 preregistered（`docs/audit/审稿意见：A Finding Reversed After Corpus Reconstruction A Controlled Version-Contras.md:44–48`；`docs/audit/修改方案.md:57–60`）。
- **判断**：这是研究诚信与证据等级问题，不是文字风格问题。局部版本冻结可证明“某次后续运行前有内部计划”，不能证明“数据修复—翻转这一研究问题事前已注册”。
- **需要的口径**：建议统一为“retrospective before/after audit with internally versioned protocols; follow-up v2.7/v2.8/v2.9 analyses were specified before their respective computations/runs, but were not externally preregistered”。若确有可公开验证的时间戳注册，应由 PI 提供证据后再使用更强措辞。

#### P0-02　`E_CF` 不能单独承载迁移效用或 utility–fidelity 主张

- **发现**：最新重分析显示，Joint 的 `E_CF` 并非统一等价于无信息控制；在 seed 0 对 mismatch/zero 还显著更小，但 dual correctness 同时坍塌。更重要的是，affine 与 kd 上 Spearman(dual, `E_CF`) 分别为 −0.436 与 +0.435，方向相反；两 mapper 的 `E_CF` CI 大幅重叠而 dual 差距很大（`docs/audit/reanalysis_results.md:5–23,25–35`）。v3 held-out 独立分析也出现 affine−kd 的 dual 差区间不含 0，而 `E_CF` 差的 family CI 全含 0（`docs/audit/v3_gpu_analysis_2026-11-26.md:39–45`）。
- **判断**：数值上的“非零 `E_CF`”可以报告为响应差，但“稳定非零 gap 证明 utility 保持而 fidelity 受损”的解释不再充分。早期协议已警告不能单看 `E_CF`（`docs/protocol.md:119–127`），后续数据进一步说明联合报告不仅是披露要求，也是构念效度问题。
- **需要的口径**：保留冻结定义和历史结果，**不换主终点、不重写历史判据**；在当前负面实证叙事中把 `E_CF` 限定为“descriptive counterfactual-response discrepancy”，迁移效用判断必须基于预先定义的 dual/Self 与有效覆盖。不得把 `normalized_E_CF`、full-string 或 dual 事后提升为原确认性主终点。

#### P0-03　“泄漏/退化/模板重合制造翻转”的因果措辞超过设计识别力

- **发现**：当前算法规格仍写“如何制造虚假的正向发现”“该前后对照证明数据缺陷可以制造虚假科学发现”（`docs/algorithm_spec.md:22–26,102–115`）。但 2×2 统计解读明确只能支持整体版本切换，不能归因于任一单项缺陷（`docs/audit_2x2_statistical_interpretation.md:56–80,96–105`）。v3 E1 进一步发现 Panel A 的若干“单缺陷”变体在校准端与 legacy 字节相同或仅改 val，因而并未真正实施所声称的校准干预（`docs/audit/v3_gpu_analysis_2026-11-26.md:28–37`）。
- **判断**：数据缺陷确实存在，整版重建后结果也确实翻转；但“缺陷集合被审计发现”与“每个缺陷各自导致多少翻转”是不同命题。整版生成器、RNG、实体池、模板和任务构成共同变化时，不能把全部差值命名为 leakage effect。
- **需要的口径**：可写“corpus reconstruction was accompanied by a reversal”及“the audit identified defects that threaten benchmark validity”；不可写“leakage was sufficient / directly produced / accounted for X%”或“缺陷交互贡献了 X”。若投稿稿仍有此强主张，应阻塞，而不是用 limitation 补救。

#### P0-04　P5 签 off 的稿件/分析范围需要重新对齐，旧签 off 不能自动覆盖 v2.9

- **发现**：目前较新的正式 P5 文件是 v2.8 完整候选评分后的附条件签 off，明确其范围为 B0、R1–R4、三稿静态检查和实际编译这一外部条件（`docs/decisions/p5_full_candidate_resignoff.md:22–46,60–66`）。之后仓库又记录 v2.9 equivalence margin、E3/E4/E7 重分析和四稿“正向叙事”重构（`docs/audit/revision_status.md:5–13`），并仍有编译与测试遗留（`docs/audit/revision_status.md:23–26`）。
- **判断**：这不是宣布 P5 NO-GO，而是一个**可审计的范围缺口**：若这些后续内容进入投稿稿，需明确其对应的人工复核与签 off；若未进入，应给出权威稿件 hash 与排除清单。不能继续用“所有 agent 任务已完成”覆盖后新增的科学分析。
- **需要的动作**：建立“投稿稿件 hash ↔ 数据/代码/协议版本 ↔ 分析清单 ↔ 审稿意见 ↔ 真实 PI 签 off”一行式映射。该映射未澄清前，旧 P5 文件不应被当作新内容的自动批准。

### 2.3 P1：重要科学与方法问题

#### P1-01　P1 机器判据没有操作化原 RQ1，导致 `distortion_exists` 名实不符

- **证据**：原 RQ1 要求“强 Mapper 的反事实误差显著大于原生/Identity 残差”，且主概念是 utility-preserving fidelity gap（`docs/protocol.md:27–42`）。实际 P1 仅以 `E_CF>0` 触发 `distortion_present`，`quality_pass` 又只代表数据质量，不包含迁移效用（`docs/decisions/p1_go_no_go.md:59–85`；`docs/decisions/clean_data_reversal_ruling.md:71–77`）。
- **影响**：broken transfer 与 utility-preserving distortion 都可能产生大 `E_CF`，机器 verdict 却能同判 `distortion_exists`。后续添加 `transfer_broken` 正交字段是诚实补救，但也增加了下游误读成本。
- **路线教训**：未来新研究应把“数据质量、迁移效用、响应差、信息归因”设为四个独立门，而不是把一个统称 quality 的布尔值与 `E_CF` 组合成科学结论。当前不得回改冻结判据。

#### P1-02　数据质量门在流程上后置，早期 P2 的 held-out 也不是结构独立验证

- **证据**：协作协议 P1 放行本已要求“数据切分无泄漏”（`docs/agent_team.md:82–91`），但数据审计在 P2 和贡献签 off 后才成为主线。此前数据复核还显示，P2 的 U 仅由 8 个训练对选择，held-out val 仍是同 8 个结构模板，不能支持跨模板外推（`docs/data_readiness_scientist.md:33–43`）。
- **影响**：早期“held-out predictive mechanism”只说明同分布模板上的局部预测，不足以支持强机制贡献。撤回旧机制结论是必要的；这也说明“满足机器门槛”不能替代任务级独立效度审查。
- **路线教训**：数据语义、退化样本、逐字/近似重复、结构模板、实体与聚类独立性必须在任何 mapper 拟合前由非跑分角色签核。

#### P1-03　全局 forking paths 与“保住强叙事”压力需要显式入账

- **证据**：2×2 是由审稿指出核心因果主张缺对照后追加；真实 PI 的决策记录直接写“做实验，保住强叙事”（`docs/decisions/gpu_supplement_ruling.md:12–25`；`docs/decisions/human_decisions.md:38–42`）。v2.8 又把 v2.7 原本“投稿后”的整串评分提前到本轮（`docs/decisions/full_candidate_scoring_ruling.md:3–15,19–29`）。2×2 没有 Holm 校正，多个区间与点估计被并列解读（`docs/audit_2x2_statistical_interpretation.md:109–116`）。后续审稿还指出 family-equal 到 sample-weighted 的约定变化（`docs/audit/审稿意见：A Finding Reversed After Corpus Reconstruction A Controlled Version-Contras.md:44–48`）。
- **判断**：没有证据表明结果文件被篡改，且单次运行前冻结值得肯定；但“看到哪条叙事受威胁，就增加最能修补它的分析”属于选择性继续研究。局部预承诺不能消除全局选择性，也不能把 9/9 或 12/12 个同号点估计当成独立重复证据。
- **需要补充**：一份从 V2.0 至当前的分析 ledger，记录每个分支由何结果/审稿触发、在何时冻结、看了哪些数据、使用了何 split、属于确认性还是探索性、所有不利结果在哪里报告。不得只保留支持最终叙事的分支。

#### P1-04　少簇 bootstrap、加权口径与 seed 独立性仍易被过度解释

- **证据**：val 只有 8 族；v3 held-out 为 300 对、16 族，仍低于内部 24 族线，三个 mapper seed 不是三份独立 test 样本（`docs/audit/v3_gpu_analysis_2026-11-26.md:39–45`）。序列评分的不同分析集分别只有 6/8 族，并同时使用样本加权主口径、pair 与族等权敏感性（`docs/audit_seq_statistical_interpretation.md:63–79,151–155`）。修改方案曾建议“val 8 + test 16 合并正好 24，从而去掉 exploratory”（`docs/audit/修改方案.md:20–25`）。
- **判断**：簇数少时，普通 percentile cluster bootstrap 的覆盖与端点可能不稳定；24 不是跨设计通用的统计学定理。合并 val/test 会改变估计量与数据角色，尤其在结果已知后为越过阈值而合并，是典型结果驱动分析。seed 重复评分不能增加独立文档簇数。
- **路线教训**：当前只报告预先约定的 exploratory 区间、实际簇数和所有敏感性；若未来新研究需要小簇推断，应在看结果前另行规定 wild cluster bootstrap-t、随机化推断或小样本修正及功效，不得回流改写当前确认性结论。

#### P1-05　P2 取消的科学理由与情形 C 存在张力，应修正历史解释而非重开实验

- **证据**：紧急裁决称“机制对象（干净失真）不存在”，故不等 P2 重跑（`docs/decisions/clean_data_reversal_ruling.md:39–47`）；随后 kd_only 恰好满足预承诺情形 C：不 broken 但仍有非零 gap，最终文件也承认这提示 utility 保持基线上仍可能有 fidelity gap（`docs/decisions/final_boundary_study_signoff.md:22–38`）。`algorithm_spec` 同时保留“对象不存在”和 kd 探索性 gap 两种表述（`docs/algorithm_spec.md:11–26`）。
- **判断**：立即节省 GPU 可以理解，永久取消也已由真实 PI 决定；但“对象必然不存在”不是当时证据能推出的结论。更准确的记录应是：affine 的旧机制证据失效；kd 尚待判读；后续基于新颖性、成本、统计效力和范围选择不再投入 P2。
- **边界**：本发现**不建议重启 P2**，只要求避免用事后确定论美化决策链，并保留“当时存在另一条可行研究路径”的事实。

#### P1-06　SQuAD 锚点处于地板效应，不能承担外部效度或 `E_CF` 效度证据

- **证据**：锚点最初被设为 P5 唯一收尾条件，并要求报告 Self EM/F1 0/0.1975、Joint EM/F1 近 0（`docs/decisions/p5_final_signoff.md:28–38,51–58`）。独立审稿指出其仅取文件顺序前 240 题、两篇文章、单 seed，Self 已触底，信息量接近零（`docs/audit/审稿意见：A Finding Reversed After Corpus Reconstruction A Controlled Version-Contras.md:39–42`）。最新修订状态已把它缩为地板效应说明而非证据（`docs/audit/revision_status.md:15–21`）。
- **判断**：这是正确的降级。若 cover letter 或正文仍把它作为“跨数据源复现”或 `E_CF` 外部锚点，应删除该证据功能，只保留为无信息/不适配评测的教训。
- **不建议**：为救锚点而事后挑 prompt、挑样本或只报告能复现预期方向的新切片；若重做必须是新授权、新设计与新稿件范围。

#### P1-07　新颖性只能保守主张，强基线与文献核验仍是实质缺口

- **证据**：本地范围裁决自己列出 2026 年工作：N1 涉及 utility≠fidelity，N2 为 substitute-cache 负面结果，N7 为因果审计，N6 已覆盖 affine 坍塌类失败，并据此撤回原三贡献空间（`docs/decisions/research_scope_update.md:27–31,156–168`）。可复现指南同时承认 KV-Lingo、CacheLink 与 N1–N9 只有标题/作者/摘要/日期级核验（`docs/reproducibility.md:259–269`）。v3 的外部方法复现门也未通过，预算匹配 MLP 只能称内部对照（`docs/audit/v3_gpu_analysis_2026-11-26.md:54–59`）。
- **判断**：当前可站住的新颖性是“一个完整留痕、方向翻转、公开审计轨迹的具体案例”，不是一般泄漏教训、反事实评价范式、机制或迁移失败类型的首次发现。没有全文与代码核验时，不应声称 KV-Lingo/CacheLink 已被公平复现，也不应把内部 kd_only 称为最强公开基线。
- **不确定性**：本轮子代理无法直连外部网页，因此这不是一次完成的系统查新；相近工作的标题与摘要内容均只按本地裁决二手转引，见第 6 节。

#### P1-08　“完全可复现”仍超过当前 provenance 的实际覆盖

- **证据**：P5 文件曾以固定 SHA 和 commit 链主张“完全可复现”（`docs/decisions/p5_final_signoff.md:60–64`），但 reproducibility 指南明确记录：模型只用漂移的 `snapshots/master` 别名、未钉权重 commit/文件哈希，驱动与 uv 版本未记录，cache npz 未随包发布，且引用未全文核验（`docs/reproducibility.md:259–269`）。
- **判断**：当前可以主张“在记录的代码/数据哈希与环境下可追溯、可重算”，不能直接推导为跨机器、跨时间的字节级完全复现。对以 reproducibility 为卖点的投稿，这一措辞差必须清楚。
- **低成本补强**：只补齐已有模型文件哈希、tokenizer 指纹、驱动/依赖锁、分析脚本与 manifest；不得为补技术量而重跑一次性 test 或修改旧 run。

#### P1-09　v3 是有价值的新证据，但属于新研究，不可静默并入当前稿

- **证据**：v3 独立分析认为 E2 的 300 对 held-out 方向复验最有信息量，E5 仅是一个额外模型对的方向复现，E1 的单缺陷识别力弱；并明确当前 TMLR 稿保持只读、若引用须另立任务与完整审稿（`docs/audit/v3_gpu_analysis_2026-11-26.md:39–67`）。其产物还在与 main 无共同历史的孤立根分支（同文件 `69–72`）。
- **判断**：v3 可改变未来研究设计，不能追溯改变 v2 的“test 未评”“P4 未做”“P5 覆盖范围”。孤立分支的证据导入也需 PI 决定溯源方式。
- **风险**：把 v3 的显著 dual 结果加入 v2、同时隐去 E1 未有效干预、E2 无控制、E5/E6 的探索性与分支问题，会构成选择性报告。

### 2.4 P2：治理与可维护性改进

#### P2-01　“冻结后同版本回填”虽留痕，仍削弱不可变判据的语义

- **证据**：v2.3 的 `recomputed_value` 从 null 回填为 398，但版本号保持 v2.3；后续用前后 SHA、commit 与 manifest 注记闭环（`docs/decisions/final_boundary_study_signoff.md:44–50`；`docs/data/data_card.md:69–75`）。
- **判断**：透明注记优于静默修改，且未显示结果导向调参；但“frozen 文件可同版本补内容”会让外部审计难以判断哪些字段何时可知。未来应坚持“文件内容任何变化都新版本，旧文件只读，勘误只在外部追加”。

#### P2-02　决策文档与“最终”签 off 过多，当前状态反而难定位

- **证据**：短时间内存在 `p5_final_signoff` 的附条件签 off、`p5_final_resignoff` 的无条件 GO、`final_project_closeout` 的全部完成，以及 `p5_full_candidate_resignoff` 再次附条件放行（`docs/decisions/p5_final_resignoff.md:10–15`；`docs/decisions/final_project_closeout.md:54–70`；`docs/decisions/p5_full_candidate_resignoff.md:40–46`）。运行数还经历 26→28→31，后续 B0 审计又报告 55 runs（`docs/decisions/run_count_erratum.md:9–28`；`docs/decisions/p5_full_candidate_resignoff.md:26–34`）。`docs/agent_team.md:3–5` 与 `docs/experiment_design_E0_E7.md:24–34` 仍保留较早的 P5 暂缓状态。
- **判断**：历史文件可以保留，但缺一个机器与人都能一眼定位的“当前有效状态 + supersedes 链 + 适用稿件 hash”。多个“最终”文件逐一分叉，增加而不是降低治理风险。

#### P2-03　角色编制与重复评审超过了当前小问题所需的治理带宽

- **证据**：协议定义主协调 + 核心五 + 扩展九，另有写作者、A/B 审稿、code/senior reviewer、data/doc、research advisor 等（`docs/agent_team.md:9–17,21–42,107–119`）。2026-11-26 的团队审计又指出，曾出现无 primary、自动审稿被误当验收门、重复 prompts 与模型同源风险；部分问题已修，但未实测完整编排（`docs/review/agent_team_audit_2026-11-26.md:23–38,40–64`）。
- **判断**：独立审计是必要的，角色数量本身不是质量。当前瓶颈是任务识别、统计效度与版本控制，不是缺更多评审意见。自动审稿只能是批评候选；多份相同模型的 GO 不能累加成人类证据。

---

## 3) 优化建议（低成本、不改判据、诚实补强）

> 工作量是粗略人日估计，不含 GPU，且不授权任何新实验。标记“阻塞=是”表示只在该问题仍存在于投稿材料时建议阻塞，最终由真实 PI 决定。

| 优先级 / 对应发现 | 建议动作 | 负责角色 | 工作量 | 是否阻塞投稿 |
|---|---|---|---:|---|
| **R0 / P0-01–04** | 建立一页 **claim-and-version freeze**：固定投稿稿 hash；逐句区分回顾性审计、内部前瞻 follow-up、探索性重分析；撤掉“preregistered reversal”、单缺陷因果、完全可复现及 `E_CF` 独立效用解释；核对 v2.9 是否被现有 P5 覆盖。 | 真实 PI + scientist + writer + reviewer | 1–2 人日 | **是** |
| **R1 / P0-02、P1-04** | 只使用已有 E3/E4/E7 结果做**完整、同口径披露**：同时展示 `E_CF` 与 dual 的张力、TOST 不一致、控制组 CI、first/full/length-normalized 差异。把结论写成“指标效度受限”，而不是选择某一 seed/control 支持“完全无信息”。 | scientist + reviewer | 0.5–1 人日 | **是，若仍以 `E_CF` 单独支撑主结论** |
| **R2 / P0-03、P1-03** | 建立**全研究分析 ledger**：从 V2.0、旧 P1/P2、数据修复、v2.7、v2.8、v2.9 到 v3，记录触发原因、时间、split 访问、预先/事后、权重口径、所有结果位置。把 2×2 定位为 `mixed_interaction / whole-version sensitivity`，不作缺陷贡献分解。 | scientist + 独立 reviewer | 0.5–1 人日 | **是，若仍声称确认性或单缺陷因果** |
| **R3 / P1-01–02** | 将“数据就绪包”固化为未来项目的 P1 前置模板：语义有效性、候选/金标签、逐字与近似重复、实体/模板结构、cluster 定义、split 访问日志、许可与哈希。当前只补文档，不回改数据或旧判据。 | data-engineer + scientist | 1 人日 | 否；对未来研究是硬门 |
| **R4 / P1-07** | 做一次**全文 + 代码级 novelty/baseline 核验**：KV-Lingo、CacheLink、N1/N2/N6/N7 至少覆盖方法、是否跨模型、是否严格 zero-re-prefill、训练信号、代码/权重、实验模型对。每项记录“已复现 / 不可复现 / 未复现”，不可由摘要重实现后称 faithful baseline。 | research-advisor 或 scientist；独立人工复核 | 2–4 人日 | **仅对强 novelty/strong-baseline 主张为是**；窄案例可降为披露 |
| **R5 / P1-08** | 把 reproducibility 表述降到实际覆盖，并补齐**非运行性 provenance**：已有权重文件 SHA、tokenizer 指纹、依赖 lock、驱动/CUDA、脚本入口、manifest 与孤立分支引用方式。不重跑旧实验。 | engineer + data-engineer | 1–2 人日 | **若声称 fully reproducible，则是** |
| **R6 / P1-06** | SQuAD 只保留为“地板效应使该锚点无信息”的限制说明；从外部效度证据链与 cover letter 卖点中移除。 | writer + paper reviewer | 0.25 人日 | **若仍用作外部效度证据，则是** |
| **R7 / P2-01–03** | 用单一 `current_status` + ADR 索引替代分散状态：每个决定包含 `id/date/scope/supersedes/manuscript_hash/evidence_hash/owner/human_approval`；旧文件不回写。角色精简为 PI、scientist、data/engineering、writer、独立 reviewer，其他角色按风险触发。 | lab-lead + PI + doc-engineer | 0.5–1 人日 | 否，但应在本轮完成 |
| **R8 / v3 开放问题** | 若 PI 选择以 v3 另立新研究，先写新研究问题与统计分析计划，特别规定有效单缺陷干预、held-out 控制、少簇推断、模型/分支溯源与失败 run 报告。**不得把 v3 当作当前稿的补丁包。** | 真实 PI + scientist + 新独立 reviewer | 设计 1–2 人日；执行另估 | 不阻塞当前 v2；阻塞任何 v3 投稿 |

### 对当前论文最稳妥的一句话贡献边界

> 在单一合成跨模型 KV handoff 基准与所测配置中，我们记录了一次由整版语料重建伴随的结论翻转，并公开使该翻转可重算的数据、代码与分析轨迹；结果揭示了该基准的构造与统计审计失误，但不识别任一单项缺陷的因果贡献，也不推广为跨模型迁移的一般失败规律。

---

## 4) 不建议做的事

1. **不得更换或偷换主终点**：不要因 `E_CF` 效度受质疑，就把 dual、normalized `E_CF`、整串评分或新 TOST 事后命名为原 V2.0 确认性主终点。正确做法是保留历史定义、声明未评估原方法主终点，并降低解释强度。
2. **不得重新挑 seed、split、control、模板或读数**：不得只保留支持“无信息”“跨评分一致”或“强 gap”的 seed/control；不得 pooled seeds 充当独立文档复制，不得只报较窄 pair-level CI。
3. **不得为越过 24 族而合并 val/test 或改变权重口径**：尤其不能在看到结果后以此去掉 exploratory；24 本身也不是普适安全阈值。
4. **不得把不显著写成等效，也不得选择性使用 TOST**：当前不同 seed/control 的 TOST 结果不一致，不能概括为“Joint 与所有零信息控制等价”。δ=2 也不能用于追溯证明最初研究假设。
5. **不得恢复旧贡献或重开已取消路线来救稿**：不在当前 P5 下重启 P2/P3/P4/G1，不恢复 V-consumption 机制、CF-RCT 方法增益或“reproducible utility-preserving gap”。P2 取消理由的文书修正不等于重启授权。
6. **不得把 2×2 或无效的 one-at-a-time 变体解释为单缺陷因果/交互定量分解**：没有真实校准端干预，就没有相应干预效应可估。
7. **不得把 v3 结果静默并入 v2**：不得一方面沿用“sealed test 从未评测”的旧签 off，另一方面引入 v3 held-out、第二模型对或 BM 数字；也不得隐去 v3 的负面/无效干预和孤立分支问题。
8. **不得把内部冻结称为外部预注册**：不得同版本回填 frozen 文件；后续修改必须新版本或外部 erratum。不要 retroactively OSF 注册后声称原研究早已注册。
9. **不得把内部 kd/MLP 称为已发表强基线的 faithful reproduction**：未完成全文、代码、权重、训练预算和 zero-re-prefill 核验前，只能准确命名为内部对照。
10. **不得继续用地板上的 SQuAD 结果证明外部效度**，更不得事后挑 prompt/样本直到出现期望方向。
11. **不得用 AI 生成数据伪装 real 或 human-seeded 外部证据，不得模拟人类标注**；自动 agent cross-check 必须如实标识，且不等同真人语义验证。
12. **不得让 LLM 审稿成为验收门或对分歧取平均**：每个批评候选应独立保留、由真实 PI 裁决；多模型自动 GO 不等于人类认可。
13. **不要再增加一轮只用于“让故事更强”的实验或签 off**：先解决现有主张、版本与证据映射。新增工作若没有预先明确的可证伪问题，边际收益很可能低于治理成本。

---

## 5) 需 PI 裁决的开放问题

1. **当前投稿对象究竟是哪一个版本？** 是仅含 v2.8/B0 的签 off 稿、加入 v2.9 E3/E4/E7 与叙事重构的新稿，还是维持旧稿并把后续内容全部留作后续研究？请指定唯一稿件 hash 与对应签 off 范围。
2. **是否采纳“描述性整版重建”作为最高主张？** 建议批准统一撤回“preregistered reversal”“数据缺陷制造/足以导致翻转”“general leakage lesson”，改为内部版本化的回顾性审计 + 前瞻 follow-up。若坚持因果主张，需另立研究，而非在本稿补措辞。
3. **`E_CF` 在当前论文中的角色如何封顶？** 建议仅作描述性反事实响应差，不再承担迁移效用、信息有无或 utility–fidelity 解离的证据功能；原冻结主终点仍记为未评估，不作替换。
4. **v2 与 v3 是否严格分稿？** 建议 v3 另立研究与证据链，尤其处理孤立分支、E1 未有效干预、E2 无控制与 test 已访问等事实。若 PI 决定合并，则必须视为新稿件、重新确定范围并完整审稿，不能沿用旧 P5。
5. **TMLR 投稿定位是否从“reproducibility study”改为“controlled empirical audit / negative empirical result”？** 当前不是对已知已发表外部结论的独立复现；是否先做短 editorial inquiry，以避免 scope 与 AI/human-sourced 要求误判，可由 PI 决定。
6. **P2 永久取消的历史理由是否允许更正为“范围、 novelty、统计效力与资源决策”？** 不建议重开，只建议撤掉“情形 C 下机制对象仍必然不存在”的确定论。
7. **谁负责最终人类科学所有权与核验？** 包括全文文献/代码核验、模型权重哈希、编译与溢出、LLM 使用披露、所有 ideas/claims/results 的 human-sourced 确认。自动 agent 不能代签。

---

## 6) 自我声明、外部来源与不确定性

### 6.1 执行者与本次核查边界

- **模型家族 / 身份**：Kimi K3.1 Pro（provider `opencode-go`），以 scientist 角色的研究路线复盘子代理执行。本报告是单一模型视角，不是跨模型共识，不构成独立人类审稿或 PI 裁决。
- **仓库操作**：未修改 `src/**`、`configs/prereg/**`、`data/**`、`reports/runs/**`、论文正文或任何判据；未运行训练、实验或统计脚本；只新增本文件。
- **指定报告的读取限制**：当前环境对 `reports/review/research_advisor/*` 与 `reports/review/meta_review/*` 的直接 read 返回 `Permission denied`。因此本报告没有冒充逐行读完这三份文件，而是使用 `research_scope_update.md` 等 PI 决策文档对它们的转引，以及可读取的 `docs/audit/*` 独立分析。相关 novelty 与 meta-review 结论均按**间接证据**降级处理。
- **PDF 限制**：本地 PDF 读取接口提示当前模型不支持 PDF 输入，故未声称读过 `docs/raw/*.pdf` 全文。

### 6.2 联网尝试与失败说明

本轮于 **2026-11-26** 尝试直接抓取以下 8 个一手页面：TMLR acceptance criteria、editorial policies、author guide，以及 arXiv `2609.32610`、`2610.15509`、`2611.14051`、`2610.22016`、`2608.04893`。所有请求均返回 **`Permission denied: webfetch`**。尝试启动嵌套文献核验子代理又受到 `Subagent depth limit reached (1)` 限制。因此：

- **本报告没有完成新的独立在线全文检索，也没有读取上述网页正文**。
- 下文 URL/DOI 是“供 PI/写作者复核的来源清单”，不是“本轮已在线核验清单”。2026 年 arXiv 工作的题名与内容仅按仓库既有裁决二手转引；经典文献 DOI 来自模型知识，须用出版社/Crossref 再核。
- 新颖性判断是**条件性、非穷尽**的；不能据此证明没有更早或同期工作。TMLR 政策也须在真实投稿日由人类重新读取官方页面。

### 6.3 外部来源 URL / DOI（按本轮证据等级标注）

| 主题 | 来源 | 与本复盘的关系 | 本轮证据等级 / 不确定性 |
|---|---|---|---|
| KV-Lingo | https://arxiv.org/abs/2609.32610 | 原协议视为行为蒸馏强对照候选 | 本地 `docs/reproducibility.md:268` 记录 ID；题名、作者、DOI、代码与全文口径本轮未独立核验 |
| CacheLink | https://arxiv.org/abs/2610.15509 | 跨模型 KV 迁移对照候选 | 同上；不得由摘要重实现后称 faithful baseline |
| Functional Cache Divergence / model updates | https://arxiv.org/abs/2611.14051 | 本地裁决称其已覆盖 utility≠fidelity | 题名与内容来自 `research_scope_update.md:158–166` 二手转引；未读全文 |
| Fidelity–consumability negative result | https://arxiv.org/abs/2610.22016 | 本地裁决称其为 substitute-cache 负面结果 | 同上；对当前 novelty 的影响是条件性判断 |
| RaReCache | https://arxiv.org/abs/2610.11358 | 本地裁决称 affine 坍塌类失败已属已知模式 | 同上；未核全文、代码和是否同一任务 |
| Causal audit of latent communication | https://arxiv.org/abs/2608.04893 | 本地裁决用以限制因果审计与预注册 novelty | 同上；不能据此声称本项目方法首创或已被完全覆盖 |
| Kapoor & Narayanan, leakage | https://arxiv.org/abs/2207.07048 ；DOI https://doi.org/10.1016/j.patter.2023.100804 | 说明一般数据泄漏与可复现性教训早已建立，当前只能主张具体案例 | 经典来源的模型知识候选；DOI 与出版版本待 Crossref/出版社复核 |
| Gardner et al., Contrast Sets | DOI https://doi.org/10.18653/v1/2020.findings-emnlp.117 | 成对局部反事实/决策边界评测的相关先前工作 | 同上；需核全文后确定与 `E_CF` 的具体差异 |
| Kaushik et al., shortcut learning | https://arxiv.org/abs/1909.11221 | 支持合成/标注数据中的 shortcut 风险并非新一般教训 | 同上；未在本轮读取全文 |
| Geirhos et al., shortcut learning | DOI https://doi.org/10.1038/s42256-020-00237-z | 提供“表面相关特征可主导模型决策”的一般背景 | 同上；不应把一般结论直接当作本 KV 设置的实证证据 |
| Cameron, Gelbach & Miller (2008) | DOI https://doi.org/10.1162/rest.90.3.414 | clustered errors 的 bootstrap 改进与少簇问题 | 统计文献候选，待出版社复核；不意味着某一方法可自动修复当前 8 簇设计 |
| Cameron & Miller (2015) | DOI https://doi.org/10.3368/jhr.50.2.317 | cluster-robust inference 的实践指南 | 同上；支持“簇数与抽样设计重要”，不支持神秘化的统一 24 簇安全线 |
| MacKinnon & Webb, wild cluster bootstrap | DOI https://doi.org/10.1002/jae.2508 | 未来小簇、不等簇设计可事先评估的候选方法 | 同上；只能在新的前瞻分析计划中采用，不得事后用来升级当前结论 |
| TMLR acceptance criteria | https://jmlr.org/tmlr/acceptance-criteria.html | modest contribution 与 accurate/convincing/clear evidence 的标准 | 本轮直连失败；官方措辞由本地 `docs/decisions/venue_recommendation.md:19–26` 与 `docs/review/agent_team_audit_2026-11-26.md:18` 转引，投稿前须复核 |
| TMLR editorial policies | https://jmlr.org/tmlr/editorial-policies.html | scope 包含 learning-system 实证、方法强弱与已发表结果的可复现研究 | 同上；本项目是否构成后者不确定，不宜只靠该标签 |
| TMLR author guide | https://jmlr.org/tmlr/author-guide.html | 投稿流程与 AI/LLM 使用、人类科学所有权要求 | 本轮未读官方正文；本地团队审计提示需 LLM 脚注及 human-sourced ideas/claims/results，须由真实 PI 在投稿日确认 |

### 6.4 最终不确定性声明

1. 本报告最可靠的部分是**仓库内部决策链、口径矛盾和设计识别力分析**；最不确定的是 2026 年外部工作的全文内容、代码可复现性与相对 novelty。
2. 对 v3 的讨论仅用于防止证据串用和提出未来设计约束，**不建议把 v3 数字转入当前稿**。
3. “P0 阻塞”是复盘建议的条件性整改级别，不是撤销或替代真实 PI 的 P5 决议；若主会话能提供更新的人工签 off、权威稿件 hash 或指定评审原文，应据此更新本报告的事实状态。
4. 未对审稿分歧取平均：早期贡献签 off、后续撤回、2×2 的克制解释、独立审稿要求单缺陷归因、v3 对 E1 无效干预的反驳均分别保留。尤其“需要更强归因证据”与“当前只能做描述性版本研究”是两种不同路线，不能合并成一个虚假的共识。
