---
name: Paper Submission Gate
description: readkv 论文投递前的最终 gate：核对声明—证据对应表、跨模型审稿有效性、引用核验、可复现性、贡献表述门槛（docs/protocol.md §10）、负面结果披露与人类 PI 签off。输出 READY / CONDITIONAL / BLOCK 判定与阻塞清单。
---

# Paper Submission Gate（投稿门控）

## 用途

在论文进入 OpenReview 提交之前运行。**只做检查与报告，不代替 PI 签off，不代为提交。** 目标是把"证据强度—声明范围—投稿材料"的一致性用可核查的清单固定下来，避免带病投稿。

## 前置条件

- 论文目录已定（默认 `papers/readkv_v2_tmlr_anonymous/`）
- `@paper-evidence-ledger` 已运行且报告存在
- 已有一轮以上 paper-reviewer-a / paper-reviewer-b 审稿报告（写入 `reports/review/`）

## 检查清单

按顺序逐项检查，任一项失败即记入阻塞清单：

1. **声明—证据对应表**
   - 读取 `reports/review/paper_evidence_ledger.json`；若不存在或 verdict=`FAIL`，阻塞。
   - 确认所有 `no_evidence` / `config_mismatch` / `scope_overclaim` / `hidden_negative` 项已修复或已由 PI 书面接受。
2. **跨模型审稿有效性（自动审稿 ≠ 验收门）**
   - **自动 / LLM 审稿只能作为"批评候选生成器"，不得单独给出 GO。** 实证依据：Agent Laboratory（arXiv:2501.04227）自动评分 6.1/10 vs 人类 3.8/10 且不相关；MLReplicate（2605.16616）自动审稿接受的稿件 59% 含捏造或无支撑声明；SoundnessBench（2605.30329）标准提示下平均 74% 假阳性率；LLM-REVal（2510.12367）LLM 审稿人系统性偏好 LLM 写的论文。
   - 确认 writer、paper-reviewer-a、paper-reviewer-b 三者来自不同模型家族（查 `.opencode/agents/*.md` 的 `model` 字段）；同为 `opencode-go` 视为同源，标注为证据强度不足。
   - 确认至少两份独立审稿报告写入 `reports/review/`，**记录自动与人类评审的分歧而非取平均**；模型审稿再高也不能替代人类 PI 签off。
   - 审稿状态应标注 `自动/待人类复核`，不得写成"已通过同行评审"。
3. **引用核验（检索 + 原文定位，禁止仅 LLM-as-judge）**
   - GhostCite（arXiv:2602.06718）测得 13 个模型的引用幻觉率 14.23%–94.93%，且 76.7% 审稿人不细查参考文献。因此必须逐条验证 DOI / 题名 / 作者 / 年份，并**打开原文定位支撑该句的具体段落**；不确定才升级到全文段落复核，不得仅凭模型记忆判定。
   - 确认 `citation-audit`（或 `verify-citations`）已运行，报告写入 `reports/review/`。
   - 任何 `hallucinated` / `wrong_context` / 缺失 DOI/arXiv 的引用必须修复；`[PLACEHOLDER]` 残留直接阻塞。
4. **可复现性**
   - 核对论文中每个 run_id 在 `reports/runs/<run_id>/` 下存在，且含 `config.json`、`metrics.json`、`scores.jsonl`。
   - 核对 git hash、协议版本、数据 manifest sha（`data/tasks/manifest.json`）、zero-re_prefill 标志与 `reports/consistency_report.json` 一致。
   - 区分权威 run 与 `superseded` / mock / 非权威产物；论文不得引用后者作为科学证据。
5. **贡献表述门槛（docs/protocol.md §10）**
   - 逐条核对摘要与结论中的贡献措辞；项目已 PIVOT 为失败边界 / 数据教训负面实证研究，贡献(1)(2) 撤回、贡献(3) withheld、`real=0`，不得出现未证实的机制 / 方法改善措辞。
6. **负面结果与不利证据披露（不做 positive spin）**
   - 确认 dual 坍塌、`transfer_broken=true`、kd_only 情形 C（仅探索性观察）、`real=0` 受限披露等均已在正文出现，且未被放入附录掩盖。
   - 按 TMLR Acceptance Criteria，失败边界与可复现性研究是合法贡献；不得把负面结果改述成"improvement"，不得把"旧信号源于数据泄漏"弱化为方法局限的一句话。
7. **TMLR 身份合规**
   - 首页须有 LLM 使用脚注（TMLR author guide / FAQ）；ideas / claims / results 必须由人类 PI 提供并签字，agent 只做批评、核验与排版。
8. **人类反馈点**
   - 确认 P5 附条件签off（`docs/decisions/p5_final_signoff.md`）与真实 PI 决策记录存在；每阶段（数据 / 实验 / 初稿 / 终稿）的 PI 反馈已落实并留痕；投稿由真实 PI 本人完成，agent 不代提交。
9. **格式与篇幅**（TMLR）
   - 检查匿名化（无作者信息、无自引暴露）、字体/图表可读性、references 完整性；若使用 TMLR 模板，确认 `main.pdf` 可编译且图表无裁切。

## 输出

写入 `reports/review/submission_gate.md` 与 `.json`：

```json
{
  "verdict": "READY | CONDITIONAL | BLOCK",
  "checks": [{"id": "...", "status": "pass|warn|fail", "evidence": "path:line", "note": "..."}],
  "blockers": ["..."],
  "conditions": ["..."],
  "automated_review_is_gate": false,
  "human_vs_automated_disagreements": ["..."],
  "human_signoff_required": true,
  "generated_at": "ISO-8601"
}
```

- `BLOCK`：存在任何硬失败（如声明无证据、伪造引用、贡献表述越界）。
- `CONDITIONAL`：仅有 WARN（如跨模型审稿同源），列出条件后可由 PI 决定是否放行。
- `READY`：所有机械检查通过，**仍不等于科学上可投**；必须真实 PI 完成人类签off与提交。模型审稿再一致也不能替代这一环节。

## 硬约束

- 只读冻结产物；不修改论文正文、`.bib`、判据或运行产物。
- 不替 PI 做科学裁决；`READY` 不等于可代提交。
- 检查失败时如实标注，不因"接近投稿"而降低门槛。

## 交付

- `reports/review/submission_gate.json`
- `reports/review/submission_gate.md`
