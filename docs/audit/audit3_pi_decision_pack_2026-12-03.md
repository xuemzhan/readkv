# audit3 PI 决策包（lab-lead 汇总，2026-12-03）

> 性质：lab-lead 汇总现有裁决与未决事项，**只列选项与依据，不做科学裁决、不择支、不代签。**
> 依据：DECISION_LOG D10–D16；`audit3_spec_rulings.md`（27 项，科学家）；`audit3_orchestration_status.md` §3；`audit3_remaining_tasks.md`；`reports/review/dual_denominator_sensitivity_2026-12-03.md`。

## 0. 已有判断（本决策包直接沿用，不重新裁决）

| 来源 | 判断 | 本包的处理 |
|---|---|---|
| D12（PI） | C2 中间态认定分解约束成立；R² 用逐层口径 | 沿用；但其依据依赖 dual 口径（见 §1） |
| D13（PI） | M6 s1 dual=0.3000 认定为边界现象，解除 STOP | 沿用；依据依赖口径 a（见 §1） |
| D14（PI） | M1 中间档暂不判分支；授权 E2 其余 | 沿用 |
| D15（PI） | E2 定为分解+调参共同约束；不走分支 A；进 E3/E5 | 沿用；定稿措辞待 PI+审稿人 |
| D16（PI） | E5 接受现状，V3/V4 样本不足只描述 | 沿用 |
| 科学家 item 18 | F5 `"A/B"` 两候选都对、两 doc 分别判对；**F5 仍计入全体指标 + evaluable coverage（不静默剔除）**；不计入翻转分母 | **这是现行口径 a 的依据**（见 §1） |
| 科学家 27 项 | 26 项默认可接受；item 18 必须改实现 | item 18 的 audit3 侧已修（117 pytest 通过）；readkv 核心 `_pick` 的代码卫生修复待工程师（见 §5） |

## 1. dual 分母口径（已由科学家判断给出现行口径，需 PI 确认）

- **现行口径 a**：F5 计入全体指标（科学家 item 18 明文）。所有已入账数字（M6 0.3000、C2 中间态、E5 V0 复现）均基于口径 a。
- **敏感性（只作披露，不替代）**：口径 b（排除 F5）下，M6 s1 = 0.2075（不触发 STOP）；C2 p1/p2 = 0.264/0.226（落入 0.30 地板）；K1 与 M5 结论方向不变。
- **需要 PI 确认**：(a) 维持口径 a，并在论文中披露 F5 构造性判对对 dual 的抬升；或 (b) 改用口径 b，则 D12、D13、E5 V0 复现需按新口径重算并重报。**lab-lead 不替 PI 择定。**

## 2. G6 六项未决不一致（均未解决，需 PI 裁定口径）

1. K1 口径：self 行是否计入 kd 组（calA 0.49 / calB 0.17）。
2. M0 来源：归档 A11（0.417/0.283/0.383）与 audit3_M0（0.417/0.417/0.400）并列还是择一。
3. M3 λ=1e-3 缺格（统一表为 null）。
4. K3/K4 与 E5 V3/V4 无产物输入（已标 null / 待注册）。
5. E5 `n_train_families_actual=null`，与 docs 口径对齐。
6. E4 未运行。

## 3. E4 外部预注册（PI 专属）

- 注册填充稿已就绪：`docs/audit/e4_preregistration_draft.md`（哈希已回填）。
- 未注册则 E4 **只能标 exploratory**，不得称 confirmatory。
- **gate 5（practice dry run）尚未满足**：practice 集未构造（data-engineer 的上一次尝试因模型区域问题失败）。顺序必须是：注册 → dry run → 一次性评测。
- 决策：(a) PI 本人注册后推进；(b) 不注册，E4 降级 exploratory。

## 4. 论文与定稿（PI + 审稿人，lab-lead 不预先判定）

- 论文数字在 G6 六项与口径确定前**不得写入**。
- 分支判定与贡献措辞由 PI + 审稿人统一裁定（audit3_spec_rulings 第 7 项；D15）。
- 跨模型审稿：writer（claude-haiku）、paper-reviewer-a（mimo）、paper-reviewer-b（deepseek-v4-pro，当前区域报错）。**paper-reviewer-b 不可用，需 PI 选择：切换区域或改派。**
- 投稿定稿与提交：PI 本人。

## 5. 工程事项（需 PI 授权）

- readkv 核心 `_pick` 死分支修复（`src/readkv/evaluate/counterfactual.py` 196–203）：**不改变已入账数字**（见 core_pick_impact_audit），但修改 `src/**` 需要 PI 授权后由工程师执行。lab-lead 不改 src。
- 环境偏差披露（RTX 5090 + transformers 5.25.0，与方案 4090 + 5.24.0 不同）：写入报告与论文，PI 确认口径。

## 6. 模型与数据留存（需 PI 确认）

- 当前区域不可用的模型：deepseek 系列（reviewer、research-advisor、paper-reviewer-b、data-engineer）。
- 可用于低成本任务的模型：`opencode-go/qwen3.7-plus`（已验证可完成导出与分析任务）。
- 免费模型（engineer-3、doc-engineer）的数据留存政策未核实；agent_team §7.1 要求其产物标注“待复核”，是否切换由 PI 决定。

## 7. PI 需要一次性回复的清单

1. 口径：维持口径 a（F5 计入全体）还是改口径 b？如改，是否重算 D12、D13、E5 V0？
2. G6 六项：逐项给出口径（不得由 lab-lead 择定）。
3. E4：PI 是否外部注册？不注册则降级 exploratory。
4. paper-reviewer-b 的模型问题：切换区域还是改派？
5. 是否授权工程师修复 `_pick` 死分支（不改数字）？
6. 环境偏差披露口径确认。
7. 免费模型是否继续用于 doc-engineer 与 engineer-3。
