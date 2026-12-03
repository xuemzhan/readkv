# arXiv 稿审查报告（lab-lead 内部预审，2026-12-03）

> 稿件：`papers/readkv_v2_arxiv/main.tex`（含 2026-12-03 措辞修订）。
> 性质：**内部预审，不是 protocol §6.8 要求的跨模型独立审稿。** 本预审由与写作者同属 Claude 系的模型完成，不能替代 paper-reviewer-a / paper-reviewer-b 的独立审阅（后者需换用不同模型家族，当前为 qwen3.7-plus，待启用）。
> 方法：通读全文（第 1–1038 行）；逐条核对文中算术与表格（缩放表、控制表、分解表、序列评分表、映射表）；与 `protocol.md`、`pi_directive_2026-11-27.md`、`pi_reply_2026-12-03.md` 交叉比对。**未重算任何统计量，未编译 LaTeX（无 shell）。**

## 一、结论

**不可投稿，需先解决 B1 与 B2。** 其余 M 项要么是可直接修改的措辞与算术错误，要么需要 PI 授权。

| 等级 | 数量 | 含义 |
|---|---|---|
| B（阻断） | 2 | 不解决不得对外提交 |
| M（重要） | 7 | 影响结论表述或数字准确性 |
| m（次要） | 5 | 润色与一致性 |

## 二、阻断项

**B1. 附录 A 的“held-out 300 对”可能是封存测试集。**
- 附录 A（第 1020–1021 行）写道：“a previously unevaluated held-out split (300 pairs, 16 families)”，并报告了 affine 与 kd-only 在该切分上的 dual 与差值及区间。
- 数据卡中 test 切分为 300 对、16 个 structure；Limitation 2（第 976–980 行）却写“The held-out test split (300 pairs) is not evaluated here”。两处直接矛盾。
- `docs/protocol.md` 规定封存测试是“终稿主结果，禁止反复根据结果调超参”，且运行前须完成预注册（第 5、91 行）。若附录所用切分即 test，则它已被评测，即使标注为 non-evidence，也会污染后续的 test 结论。
- **需要做的事**：由数据工程师确认附录 A 所用切分的确切文件与 manifest；若确为 test，需向 PI 报告，并决定是删除附录数字、改为披露“该切分已评测”，还是调整限制段表述。在确认之前，Limitation 2 与附录 A 不能同时保留。

**B2. 作者署名与 PI 指令不一致。**
- `pi_directive_2026-11-27.md` 第 5 项：中文署名“与 arXiv 一致，单作者 Zhang Xuein”。
- 当前 arXiv 稿为五位作者（Zhang Xuemin、Zhong Liheng、Hu Liangbin、Yu Junpeng、Yi Kun），`VERSION_STATUS.md` 也记录按前作写法列五人。
- 两处的名字拼写也不同（Xuein / Xuemin）。
- **需要 PI 确认**最终作者列表与姓名拼写。这一项直接影响投稿身份，lab-lead 不能自行决定。

## 三、重要项

**M1. 序列评分的“21.7 点”算术错误（第 905–911 行）。**
- 正文写 seed 1 的 A11−A00 从 +0.747 降到 +0.506，是“21.7-point reduction”。但 0.7474 − 0.5062 = **0.2412，即 24.1 点**（表 `tab:seq` 的数值）。
- 第 911 行又说“the seed-1 reduction is the same 21.7 points”。21.7 只对应 60 对扩展中的 A11 的 L（61.7 → 40.0），不是对比量。
- 另外，`tab:seq` 中的值是比例（0.7474 = 74.7 点），正文却不标单位。
- **修改**：主分析应写 24.1 点，并标明单位；60 对扩展写 21.7 点，两者分开说明。

**M2. dual 口径（F5 计入）的数值影响未量化。**
- 第 417–419 行已披露 F5 构造性判对计入全体均值。但全文所有 dual、L、Self 数字都受此影响，而正文没有给出口径 b（排除 F5）的敏感性数字。
- F5 对两个臂都贡献 dual = 1，会系统性地拉高 Self 与 Joint，并使 L 被稀释；稀释程度取决于 F5/F6 的比例，验证集 60 对中有 14 对不属于 F1–F4。
- 审计已经显示两种口径的差距不小（例如 M6 seed 1 的 joint dual 为 0.300 对 0.208）。
- **需要 PI 授权**：在 `audit2` 归档逐对分数上重算口径 b 的 L 与 dual，并作为敏感性表加入正文或附录。这会产生新数字，按项目规则须授权。
- 在此之前，摘要中的 “23.3–61.7 points” 应注明为口径 a 的结果。

**M3. “What we did not run” 已经过时（第 760–770 行）。**
- 正文写：正阳性对照、全宽 ridge、λ 扫描、校准规模曲线、打乱目标对照都“需要 GPU，本审计没有”，并称这是“single largest open item”。
- 项目内已有 audit3 GPU 波次，其中 C1（正对照）通过、M1（全宽）、M3（λ 扫描）、M4（规模）、M5（打乱目标）均已完成。PI 裁定暂不并入该波次。
- 论文此处的陈述在该论文自身的证据范围内是准确的，但读者会误以为这些问题无人处理过。
- **需要 PI 决定**：(a) 在限制段增加一句，说明另有一个尚未并入的 GPU 波次，结果待 PI 决定；或 (b) 并入 audit3 详细节（见 `papers/readkv_audit3_detailed_DRAFT/`）。两者都需要 PI 授权。

**M4. SQuAD 锚点的处理与 PI 指令相反（第 996–1000 行）。**
- `pi_directive_2026-11-27.md` 第 6 项：“SQuAD 锚点补入：是的，按冻结值 0.1975 / 0.0051 / 0.0014，exploratory_disclosure”。
- 随后的 audit2 修订（`VERSION_STATUS.md`）删除了该节，改为“不作为证据”，且正文写 EM 0.0。
- 两份文件都是 2026-11-27。哪一份生效，需要 PI 确认。若采用 audit2 的处理，需在 `pi_reply` 中记录该变更。

**M5. 过强表述与残留的“reversal”措辞。**
- 第 575–576 行：“a mapper fitted on the rebuilt corpus transfers worse … on either validation set”。这是因果式的陈述，但只有 6 个比较中的 3 个区间排除零。应加入“在点估计层面”的限定。
- 第 838 行与第 935 行仍使用 “reversal”，而第二轮审查（§2 第 2 项）要求改为点估计措辞。摘要已改，正文未改。

**M6. 零缓存恒等式的定义错误（第 783–785 行）。**
- 正文写：Joint 与零缓存误差之比“is exactly this normalized quantity”，并给出 0.804、0.900、0.882。
- 但 `tab:scale` 中，这些比值在 “ratio” 列（0.80、0.90、0.88）；“normalized” 列是 0.606、0.665、0.744。两者定义不同（后者分母多了 τ=1）。
- 零缓存误差 = |D_self|，所以比值是 E_CF / |D_self|，即 ratio 列，不是 normalized 列。
- **修改**：改为 “is exactly the ratio column”。

**M7. 测量精度与数据类型的矛盾（第 357–361 行 与 第 474–475 行）。**
- 第 359 行：“a measurement-error ceiling of 2.2×10⁻¹⁶”。这是 float64 的机器 ε，不是 bf16 内核的残差。
- 第 474–475 行：“All runs use CUDA, bfloat16 and sdpa”。
- 两处不能同时成立，除非该检查在 float64 CPU 上完成。需要确认该检查的运行环境，并在正文说明。`gpu_handoff.md` §2.1 明确要求对 bf16 内核的残差做测量，因此这个数字不能直接用于说明 bf16 运行。

## 四、次要项

- **m1.** 第 291 行“53-test unit suite”与项目其他位置的测试数量（117 pytest）不一致。请以当前版本为准更新，或删去该数字。
- **m2.** 第 291 行“Acceptance checks pass 11/11”，请与 `acceptance_checks.json` 核对。
- **m3.** 第 780–783 行 “Normalising by |D_self| still raises the ratio” 是循环表述；比值本身已经是对 |D_self| 的标准化，应改为“the ratio rises”。
- **m4.** 第 780 行 “roughly four-fold” 对应的实际倍数为 3.5–4.2，建议写 “three- to four-fold”。
- **m5.** 第 674–676 行列出了等价性结论，但漏掉 seed 0 的 random 对照（TOST p = 0.062，未等价），应补充，以免读者误以为三个对照在 seed 0 上都不等价的原因不同。

**已核实无误的数字**（仅列出，供 PI 参考）：
- 摘要 “23.3–61.7 points”、“−5.0 to 3.3” 与 A00/A01/A10/A11 的区间值一致。
- 参数量 7,397,376（affine）与 7,340,032（kd）与公式 28×8×2×129×128 与 28×8×2×128×128 一致；相对差 0.78%，与正文 0.8% 一致。
- 映射表中 Δdual 与两臂 dual 差一致（−28.3、−45.0、−38.3 点）。
- `tab:scale` 中 |D_self| 与 E_CF 的每 seed 比值（0.32–0.33 与 0.80–0.90）与正文一致；“factor 1.4–1.5”按同一 seed 配对计算成立。
- `tab:control-test` 的符号与 p 值与正文“seed 1 全部等价”“seed 2 仅 random 等价”一致。
- 验证集 60 对 = 46（F1–F4）+ 14（F5/F6）；flip 分母 398；语料 520 = 40+120+60+300。

## 五、需要 PI 决定的事项（汇总）

1. B1：附录 A 所用切分是否为测试集；是否删除附录数字或改写限制段。
2. B2：最终作者列表与姓名拼写。
3. M2：是否授权重算口径 b 的敏感性数字。
4. M3：是否在限制段提及未并入的 GPU 波次，或并入 audit3 详细节。
5. M4：SQuAD 锚点按 2026-11-27 指令补入，还是按 audit2 删除。
6. M7：该精度检查的运行环境是否可以说明。

## 六、下一步

- 修改可直接执行的项：M1、M5、M6、m1–m5（纯措辞与算术），需你确认后执行。
- 必须等待的项：B1、B2、M2、M3、M4、M7。
- 完成上述修改后，仍需启用跨模型独立审稿（paper-reviewer-a 与 paper-reviewer-b，且二者与写作者模型家族不同），protocol §6.8 明确要求。
