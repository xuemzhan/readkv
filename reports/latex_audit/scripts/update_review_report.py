import re

p = r"reports\review\round2_arxiv_adversarial_review_2026-11-27.md"
t = open(p, encoding="utf-8").read()

# --- A: resolved in round 3 -------------------------------------------------
a_start = t.index("| A | **BLOCKER**")
a_end = t.index("| B | **MAJOR**")
t = t[:a_start] + (
    "| A | **BLOCKER**（已决议） | 被审计的 `cf_pairs` 基准与\"被撤回的旧结论\"没有可公开检索的出处：两篇前作都不含该语料 | 第三轮按用户授权改为\"本稿是首次公开描述\" | **已落地**：引言改为\"our own earlier counterfactual analyses on the paired benchmark cf_pairs\"，并明写 *this paper is the first public description of that analysis and of the corpus*；脚注删除（句子已承担该职责） |\n"
) + t[a_end:]

# --- B: resolved in round 3 --------------------------------------------------
b_start = t.index("| B | **MAJOR**")
b_end = t.index("| C | **MAJOR**")
t = t[:b_start] + (
    "| B | **MAJOR**（已决议） | 摘要原为 363 whitespace tokens（旧 notes 记作\"186 tokens、未超 200 词上限\"，属记账错误） | 第三轮压缩，边界陈述一条不删 | **已落地**：摘要压到 266 tokens，所有数字与边界句保留；见 `arxiv_conversion_notes.md` §4、§9 |\n"
) + t[b_end:]

# --- E: resolved in round 3 (framing only) ----------------------------------
t = t.replace(
    "| 移到附录（arXiv 版仍保留），或在 §6.10 开头一句把\"为何仍报告\"讲清（提供失败边界的独立证据，而非方法结论） |",
    "| **部分落地**：§6.10 开头已加\"为何仍报告\"（唯一关于 held-out 切分与第二个模型对的证据）并声明不支撑 §7--§9 任何结论；移附录未做（改结构会动全部交叉引用） |",
)

# --- D: margin interpretation added ----------------------------------------
d_old_start = t.index("| D | **MAJOR**")
d_old_end = t.index("| E | **MAJOR**")
t = t[:d_old_start] + (
    "| D | **MAJOR**（部分落地） | δ=2 的等价边际无来源、无敏感性 | 敏感性需重算；但边际的**含义**可直接解释 | **已落地一半**：§6.5 现在说明 2 个 log-probability 单位 = 候选 A/B 几率比 $e^2\\approx7.4$，即容忍七倍几率差；δ∈{1,2,3} 敏感性仍需重算 |\n"
) + t[d_old_end:]

# --- section 5: replace the "two things" advice with the current state ------
s5 = t.index("## 5. 如果只做两件事")
s6 = t.index("## 6. 本轮改动的可复核性")
t = t[:s5] + """## 5. 现在的关键路径

第三轮已把两件"一击致命"的事解决掉：**被审计对象钉死为本文首次公开描述**（§3-A），**摘要压到 266 tokens**（§3-B）。剩下真正影响审稿判断的只有一件：

- **推断单位（§3-C）**：8 簇下的"区间是否重叠"不是检验。要把它变成"统计上分不开"，需要在归档逐对分数上重算两件事：簇级检验（t 或 wild cluster bootstrap）与验证集上 affine−kd 的 E_CF 差值区间。这会**产生冻结产物之外的新数字**，按项目规则须 PI 授权后由统计脚本产出；论文正文已用 exploratory 标注并明确"不做总体推断"，因此这是加分项而非硬伤。

其余（表格合并、图 4(b) 图例重生成）属润色级，改的是已提交资产，收益小于风险。

""" + t[s6:]

open(p, "w", encoding="utf-8", newline="\n").write(t)
print("review report updated")
