# Agent Team 与 Skills 审查与改进报告（2026-11-26）

> 范围：`.opencode/agents/*.md`（14 个 subagent）、`prompts/*.md`（11 个模板）、`docs/agent_team.md`、项目级与全局 skills。
> 状态：审查完成，改进已实施；未修改论文正文、冻结判据或运行产物。

## 1. 网上最佳实践依据（访问日期 2026-11-26）

| 来源 | 与本团队相关的结论 |
|------|------------------|
| [OpenCode Agents 文档](https://opencode.ai/docs/agents/) | V2 frontmatter：`permissions` 为 `{action, resource, effect}` 有序列表（后者覆盖前者）；`model` 用 `provider/model[+variant]`；`mode` 支持 `primary/subagent/all`；可用 `steps` 限制模型步数；不建议 V1 字段 `temperature/prompt/tools/maxSteps`。**当前项目的 permissions 写法正确。** |
| [OpenCode Skills 文档](https://opencode.ai/docs/skills/) | 项目级 skill 放 `.opencode/skills/<id>/SKILL.md`，靠 `description` 被模型发现；支持 `metadata.opencode/autoinvoke: false`。说明不必把所有 skill 塞进每个 agent 的 prompt。 |
| [NeurIPS Paper Checklist](https://neurips.cc/public/guides/PaperChecklist) | 摘要/引言声明必须与结果和泛化范围匹配；需报告局限性、可复现性细节，缺失项可用 "no + 理由" 而非隐瞒。 |
| [TMLR](https://jmlr.org/tmlr/) | 强调技术正确性优先于主观 significance，接受尚未被主流 venue 接纳但重要的工作；OpenReview 公开评审。适合本项目的失败边界 / 负面实证定位。 |
| [Lipton & Steinhardt, arXiv:1807.03341](https://arxiv.org/abs/1807.03341) | 四类高发问题：解释与推测不分、增益来源不清、mathiness、术语误用。 |
| [Agent Laboratory, arXiv:2501.04227](https://arxiv.org/abs/2501.04227) | 三阶段（文献—实验—写作）+ 阶段性人类反馈显著提升产出质量；代码仓库与报告共同交付。 |
| [The AI Scientist, arXiv:2408.06292](https://arxiv.org/abs/2408.06292) | 自动审稿器 + 迭代修订构成闭环；审稿与写作分离。 |
| [Fujimura, arXiv:2610.39620](https://arxiv.org/abs/2610.39620) | 跨模型家族 critique、预注册、可重算论文、报告所有 run（含失败）；审稿人从记录重跑研究后再修订论文。 |
| [TMLR Acceptance Criteria](https://jmlr.org/tmlr/acceptance-criteria.html) / [Author Guide](https://jmlr.org/tmlr/author-guide.html) | 首要是"声明是否有准确、令人信服的证据支撑"；不用 significant/novel 作拒稿理由，可复现性研究在范围内；LLM 辅助须首页脚注声明，ideas/claims/results 须 human-sourced；"几乎无人类参与的 AI 生成论文"不太可能达标。 |
| [MLReplicate, arXiv:2605.16616](https://arxiv.org/abs/2605.16616) / [SoundnessBench, arXiv:2605.30329](https://arxiv.org/abs/2605.30329) / [LLM-REVal, arXiv:2510.12367](https://arxiv.org/abs/2510.12367) | 自动审稿接受的稿件 59% 含捏造/无支撑声明；标准提示下 74% 假阳性率；LLM 审稿人系统性偏好 LLM 写的论文 → **自动审稿不能当验收门**。 |
| [GhostCite, arXiv:2602.06718](https://arxiv.org/abs/2602.06718) | 13 个模型引用幻觉率 14.23%–94.93%，76.7% 审稿人不细查参考文献 → 引用核验须"检索 + 原文定位"，禁止仅 LLM-as-judge。 |
| [DiscoveryAgent, arXiv:2611.21950](https://arxiv.org/abs/2611.21950) / [DeepQuest, arXiv:2611.26343](https://arxiv.org/abs/2611.26343) / [DeepSciVerify, arXiv:2605.27710](https://arxiv.org/abs/2605.27710) | checkpoint 化记录 + 审计代理有效（有效错误 14×）；两层审计分离"实验可靠性"与"知识贡献"；"保守 vs 果断"模型互补。 |

## 2. 审查发现（改进前）

| 严重度 | 发现 | 位置 |
|--------|------|------|
| 阻塞 | 14 个 agent 全为 `subagent`，无 `primary` 主代理；阶段链、写改审循环无人编排，`docs/agent_team.md §3–§4` 的协作流程无法自动执行 | `.opencode/agents/*.md` |
| 高 | 所有 agent 无 `steps` 上限，子代理可能无监督循环消耗额度 | 同上 |
| 高 | `reviewer` 的 `shell: "*" allow` 过宽（可运行任意命令，含训练/修改产物），与"不改数据、不跑实验"的硬约束矛盾 | `reviewer.md:22–24`（改进前） |
| 中 | 缺声明—证据对应表机制；论文数字核对依赖写作者自述，易受确认偏误影响 | `writer.md`、`reviewer.md` |
| 中 | 缺跨模型审稿有效性检查；writer 与两个 paper-reviewer 可能同模型同源 | `agent_team.md §6` |
| 中 | 缺投稿前的结构化 gate（引用核验 / 贡献表述门槛 / 负面结果披露 / 人类签off 汇总） | `agent_team.md §4 P5` |
| 低 | 协议写"核心五角色 + 扩展五角色"，实际有 14 个 subagent，文档与实现不一致 | `agent_team.md:11` |
| 低 | `prompts/` 有 11 个模板，但 `engineer-2/3`、`doc-engineer` 无对应模板；两套描述重复维护 | `prompts/` vs `.opencode/agents/` |
| 阻塞 | 默认把自动/LLM 审稿通过视为可投；但实证显示自动审稿过度乐观（59% 接受稿含无支撑声明、74% 假阳性率），不能单独给出 GO | `paper-submission-gate`（改进前）、`lab-lead`（改进前） |
| 高 | 引用核验仅依赖 LLM-as-judge；13 模型幻觉率 14.23%–94.93%，须改为"检索 + 原文定位" | `paper-submission-gate`（改进前） |
| 中 | 缺 TMLR 身份合规（LLM 使用脚注、ideas/claims/results 须 human-sourced、agent 不代提交） | `paper-submission-gate`、`writer`（改进前） |
| 信息 | 全局 `webfetch: deny`；`research-advisor` 的 agent 级 `webfetch: allow` 按 V2"后者覆盖前者"可生效，但应实测 | `~/.config/opencode/opencode.jsonc` |

## 3. 已实施改进

1. **新增 `lab-lead` primary 主代理**（`.opencode/agents/lab-lead.md`）：编排阶段门控与写改审循环（最多 2 轮），按节点调度 skills；明确人类反馈点与"不代提交"边界；shell 仅开放状态查询、CI 复核脚本与测试；显式列出可启动的子代理白名单。
2. **全部 15 个 agent 加 `steps`**（25–60）：pi/doc-engineer 25，engineer/engineer-2 60，writer 50，其余 30–40。
3. **收紧 `reviewer` shell 权限**：由全放行改为仅 `bootstrap_ci_report` / `consistency_check` / `git status|diff|log`，与"审稿人不跑实验、不改产物"一致。
4. **新增两个项目级 skill**：
   - `paper-evidence-ledger`：声明—证据对应表，含四类偏误专项检查；
   - `paper-submission-gate`：READY / CONDITIONAL / BLOCK 投稿门控，汇总 8 类检查。
5. **更新 `docs/agent_team.md`**：修正编制描述；加入 lab-lead 与模型分配；§6 增加跨模型审稿、人类反馈点、步骤上限；§7.2 说明 skills 使用节点。
6. **新增 `.opencode/opencode.json`**：`default_agent: lab-lead`，使本项目默认启用主协调代理。
7. **修正权限顺序**：`lab-lead` 的 `subagent` 规则原为 `allow...` 后接 `deny *`，因 OpenCode "最后匹配生效" 会导致无法启动任何子代理；已改为 `deny *` 在前、逐项 `allow` 在后。
8. **第二轮增强（据P0/P1调研发现）**：
   - `paper-submission-gate`：明确自动审稿只是"批评候选生成器"、不得单独给 GO；要求记录自动与人类分歧而非取平均；引用核验改为"检索 + 原文定位"、禁止仅 LLM-as-judge；新增 TMLR 身份合规（LLM 脚注、human-sourced ideas/claims/results）；负面结果不做 positive spin；JSON 增加 `automated_review_is_gate=false` 与 `human_vs_automated_disagreements`。
   - `paper-evidence-ledger`：把 Lipton 四病变制度化（解释/推测、增益来源+ablation、mathiness 可检验性、术语一致性）。
   - `paper-reviewer-a/b`：分别设为"保守型 / 果断型"以形成互补，并声明通过意见不构成验收门。
   - `lab-lead`：自动审稿不构成验收门；人类 checkpoint 扩展到数据/实验/初稿/终稿每个子任务。

## 4. 剩余风险与建议

- **未实测运行**：模型 ID 已对可用列表核对，但未实际启动会话调用 agent/skill。建议先用 `@lab-lead` 做一次小规模任务验证编排、权限与 skills 加载。
- **跨模型审稿同源风险**：writer（claude-haiku-5-5）、paper-reviewer-a（mimo-v2.6-pro）、paper-reviewer-b（deepseek-v4-pro）已属不同家族；但 reviewer 与 research-advisor 同为 deepseek-v4-pro，若需独立复审应换模型。
- **免费模型数据政策**：`engineer-3`、`doc-engineer` 使用免费模型，数据留存/训练政策未核实；不宜外发内容时改为 `opencode-go/deepseek-v4.1-flash`。
- **Go 额度**：一个并行子代理因 5 小时额度用尽失败，另一个改用 `curl.exe` + arXiv API 完成调研；大规模并行 agent 编排需注意额度。
- **TMLR 身份合规需人工落实**：首页 LLM 使用脚注、ideas/claims/results 的人类签字无法由 agent 完成；须真实 PI 在投稿前补齐。
- **prompts 重复维护**：`.opencode/agents/*.md` 与 `prompts/*.md` 内容重复，后续改动需同步；可考虑以 agent 文件为单一来源。
- **`papers/readkv_v2_arxiv/main.tex` 的改动不在本次范围**，保留为既有用户工作。
