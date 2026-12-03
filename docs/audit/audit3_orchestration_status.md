# audit3 阶段编排与门控台账（2026-12-02）

> 维护者：lab-lead（主协调）。本文件只记录编排状态，不做科学裁决、不改判据、不改运行产物。
> 范围依据：`docs/decisions/audit3_gpu_scope_amendment_e4.md`（D11，E1–E5 / G0–G6 全范围）。

## 1. 执行纪律（用户/PI 2026-12-02 指示）

- 遇到**技术/实现/流程问题**：由 lab-lead 就地诊断并指派对应角色解决，解决后继续推进，不逐项回问。
- 写改审循环最多 **2 轮**；第 3 轮必须交 PI 裁决，不自行放宽判据。
- 统计只从 `scores.jsonl` 重算；mock 数字不是证据；所有 seed/失败/负结果入账。
- 冻结判据 `configs/prereg/gpu_followup_v4.0.yaml` 逐字不动；不按结果调 seed/λ/阈值/样本。

## 2. 不可由 lab-lead 自动跨越的门控（PI 专属）

| 门控 | 原因 | 处理 |
|---|---|---|
| C1 正控制失败 → 分支 D STOP | 属阶段 Go/No-Go 科学裁决 | 暂停，升级 PI；不自行决定修管线后是否续跑 |
| M5/M6 未落地板 → STOP 审计 | 同上 | 升级 PI |
| 预注册分支 A/B/C/E/F/G 判定与论文措辞改写 | 贡献表述门槛 | PI + 审稿人签off；lab-lead 不自行择支 |
| E4 外部注册（OSF/AsPredicted） | 外部提交 + 人类签off | PI 本人执行；未注册则 E4 只能标 exploratory |
| 论文投稿定稿 | 人类反馈点 | 暂停交 PI；不代提交 OpenReview、不代签 |

以上不是"可解决的问题"，而是权限边界：lab-lead 会把材料准备到门控前，再交 PI 裁决。

## 3. 阶段链（G0–G6）

| 阶段 | 主导 | 交付物 | 放行判据 | 当前状态 |
|---|---|---|---|---|
| G0 | PI + lab-lead | D11 范围授权；v4.0 冻结；指纹 | prereg status=frozen；decision_ref 含 D10/D11 | ✅ 完成：v4.0 已 frozen（frozen_on=2026-12-02，frozen_by 与头部均引用 D10+D11，decision_ref 含 D10/D11，判据正文逐字未动）；指纹待各 run config |
| G1 | engineer | smoke + C1/C2/C3 | 技术门全过；C1 不过即 STOP | ✅ 7/7 格完成、产物齐全（lab-lead 独立核实 π/R²/lam/params/technical_gate）。C1 PASS；C2 三格 dual=0.45/0.35/0.3167 未达 0.30 地板；C3 三格 dual=0.8333、R²≈1.0 全过。**C3 在同置换下完全恢复→证明头置换确已注入**，中间态待 PI 综合判定；未进 E2 |
| G2 | engineer | E2 的 M0–M6 + 分析表 | G1 通过；M5/M6 落地板；M0 指纹核验 | ✅ 第一批 12 格完成；🔄 第二批 M2/M3/M4 进行中（PI D14 授权，统一判分支）；M3 拟合可 CPU、GPU 只评分 |
| G3 | engineer + scientist | E3 K1/K3/K4 | K3 先做归档分数 CPU 重分析 | 待 G2（或并行） |
| G4 | engineer | E5 去泄漏表 | G1 缓存 dump 完成 | 待 G1（可并行） |
| G5 | engineer + 数据工程师 | E4 密封集、manifest、dry run、6 格 | 数据验收门全过 + PI 外部注册 | 脚本实现中；注册待 PI |
| G6 | 写作者 + 审稿人 + PI | CPU 统计、表图、论文按分支改写 | 跨模型审稿 + 人类 PI 签off | 待全部结果 |

## 4. 问题升级路径（技术问题就地解决）

| 问题类型 | 指派角色 |
|---|---|
| 新入口 / GPU hooks / 评分口径 | engineer（必要时 engineer-2/3 并行补跑） |
| 实现契约 / zero-re-prefill / 数值稳定 | senior-engineer、code-reviewer |
| 数据构造 / manifest / 零重叠核验 | data-engineer |
| 统计口径 / CI / 功效 | reviewer（运行 bootstrap_ci_report、consistency_check） |
| 规格歧义 | scientist；涉及判据 → PI |
| 论文声明—证据对应 | writer 运行 paper-evidence-ledger；审稿前 paper-reviewer-a/b（跨模型） |

## 5. 进展日志

- 2026-12-02：D10 批准 E1–E5；D11 追加 E4 纳入、ModelScope 来源确认、E4 密封集须新建。
- 2026-12-02：lab-lead 确认 v4.0 冻结事实并落盘；PI 角色写入 status=frozen / frozen=true / frozen_on=2026-12-02 / decision_ref=[D10,D11]，随后修正 frozen_by/头部措辞为 D10+D11。判据正文、E4 条款、阈值、预算逐字未动；G0 闭合。
- 2026-12-02：engineer 完成新入口实现（ablate_mapper_gpu / sealed_eval_gpu / build_sealed_set / audit3_analysis / audit3_verify + 共享 mapper 模块 + 28 单测），111 pytest 通过；未跑任何 GPU。留 27 项规格歧义 + 脚本头部旧措辞（仍写 prereg 未冻结）。
- 2026-12-02：27 项规格歧义已派 scientist 裁决（→ docs/audit/audit3_spec_rulings.md）；判定是否有"必须改实现"项，决定 G1 smoke 启动时机。
- 2026-12-02：engineer 完成脚本头部/状态报告的"未冻结"旧措辞修正（criteria_source→frozen；protocol_version 保留 4.0-draft 因 prereg version 未改）；grep 无残留、语法通过、判据/代码逻辑未动。
- 2026-12-02：scientist 完成 27 项规格裁决 → docs/audit/audit3_spec_rulings.md：26 项默认可接受、1 项【必须改实现】（item 18：F5 双正确/evaluable 阈值/flip 分母）；其余贡献/注册/Go-No-Go 标【需 PI 裁决】，结果后处理。lab-lead 核实 audit3 入口自带评分、不调 readkv _pick，故不碰 readkv 核心；item 18 修正已派 engineer（只改 audit3 入口 + 单测）。
- 2026-12-02：item 18 修正完成——阈值 0.1 与归档一致保持不变；F5/F6 flip 分母排除 + evaluable/coverage 保留；F5 双正确不变；readkv 核心 _pick 未动（audit3 隔离测试锁定）；117 pytest 通过。G1 前置全部满足。
- 2026-12-02：G1 启动——engineer 跑 smoke 技术门 + C1/C2/C3；C1 为 STOP 门。
- 2026-12-02：smoke 技术门通过（C1 smoke，reports/_non_authoritative/audit3_C1_s0_smoke）：zero-re-prefill=true、cache identity bitwise、Self/Identity anchor=0、K/V 28-8-128、§3.2 39 字段齐全、Self/Joint dual=1.0、R²min=0.99998、max|E_CF|=0.156。smoke 数字非权威、不进论文。正式 C1/C2/C3 因 steps 到限未开始，续派。
- ⚠️ 环境事实偏差（如实记录，不改判据）：实际 GPU 为 RTX 5090 32GB（非文档 4090 24GB）、transformers 5.25.0（非 5.24.0）、driver 580.142；engineer 通过 hf-mirror 下载 Qwen3-0.6B 到指定路径（modelscope 路径），并创建 initial commit 使 git 指纹可落盘。这些由脚本写入各 run config.json。方案 §3.1 要求"版本不同先过技术门、不跨版本混算"——smoke 已过门；后续 E2 M0 复用 A11 前须核验指纹一致，否则不跨版本混算。此偏差需在报告/论文中如实披露。
- 2026-12-02：G1 结果升级 PI（lab-lead 独立核实冻结产物）：**C1 PASS**（audit3_C1_s0：Joint dual 0.833≥Self 0.817−0.03、R²min 0.99999998/median 1.0、max|E_CF| 0.25≤0.5、240 forwards/2.27GiB/268s，technical_gate 全 true）；**C2 三置换 dual=0.45/0.35/0.3167 均 >0.30 地板**（π 为无不动点 derangement、train+eval 同置换、K/V 同换、teacher-only；per-head affine 在头置换下部分恢复、R²min 0.757–0.772）；**C3 p0** 后台超时转后台、目录未落盘、p1/p2 未跑。冻结判据仅定义"C2≤0.30 地板"与"C2 恢复到 C1 水平（≈0.83，头置换未注入）"，未覆盖 0.30<dual<C1 的中间态。所有 C1/C2 冻结产物已入账。lab-lead 不做科学裁决，暂停交 PI 定夺。
- 2026-12-02：PI 裁决"先补齐 C3 再综合判定"。engineer 串行补跑 C3 p0/p1/p2 全部完成（各 ~18–20 min，linear_fw ~58.8M params，λ=1e-3 默认）：三格 Joint dual=0.8333、per-layer R²min≈0.9999986、max|E_CF|=0.25（与 C1 一致）；**C3 在同一 derangement 下完全恢复**。lab-lead 独立核实 C3 p0：π=[6,2,7,4,5,1,0,3] 与 C2 p0 相同、lam=1e-3、R²≈1.0、params 58777600、technical_gate 全 true；7 格产物齐全、manifest 校验通过。全 7 格 exploratory=true（8 族<24），机理控制不进主表。关键事实：C3 恢复 ⇒ 头置换确已注入（非"置换未注入"）；C2 per-head affine 部分恢复未到地板；linear_fw cond_over_1e8=56/56（SVD 回退、R²仍≈1.0）。待 PI 综合判定分支/是否进 E2。
- 2026-12-02：PI 裁决 D12（docs/decisions/audit3_e1_ruling.md）：C2 中间态认定**分解约束成立**（C3 已证明置换注入）、C2 不作废、不按分支 D 停；R² 用**逐层**口径（逐输出维仅补充披露）；**授权进 E2（M0–M6）**，M0 复用 A11 须先核验指纹、不符则重跑不混算。裁决材料 docs/audit/audit3_e1_result_for_pi.md。
- 2026-12-03：E2 第一批 M0×3/M5×3/M6×3 完成并重算；M5 STOP PASS（dual 0.2167/0.25/0.2333）；M6 s1 dual=0.3000 命中≥0.30 STOP。PI 裁决 D13（docs/decisions/audit3_m6_ruling.md）：认定 s1=0.3000 为边界现象（1/3 seed、CI[0.105,0.534]跨0、另两 seed<0.30），解除 STOP、授权 M1，边界如实披露、不改判据。裁决材料 docs/audit/audit3_e2_batch1_m6_stop.md。
- 2026-12-03：M1_s0（linear_fw λ=cv）完整重算：Joint dual=0.45[0.242,0.667]、Self 0.8167、L+36.7pp、E_CF 5.725、R²med 0.983/min 0.930、params 58,777,600、CV 选 λ=1.0（网格最大）、cond min≈3.6e5/max≈7.7e13、cond_over_1e8≈35/56（SVD 回退）、solvers={gram,svd}。**dual 落 0.30–0.60 中间档**——按冻结规则"不判族失败、仅描述性"，不满足分支 B 的≥0.60 恢复条件；lab-lead 只机械记录、不判分支、不写论文。M1_s1/s2 后台链串行中。
- 2026-12-03：E2 第一批全部完成（12 格，lab-lead 核实产物齐全）。M1×3 dual=0.45/0.50/0.5333（全 0.30–0.60 中间档，CI 均跨 0 下界>0.24）、L+26.7…+40.0pp、R²~0.98、CV 各格选 λ=1.0、params 58.8M、cond>1e8 约 35-36/56/SVD 回退。STOP 门：M5 PASS、M6 曾触发经 D13 解除、M1 无 STOP 规则。**关键事实**：全宽 linear_fw 在真实 1.7B→0.6B 上重构 R²≈0.98 高，但行为 dual 仅 0.45–0.53（未达≥0.60 恢复、也未到≤0.30 地板），与 M0 affine（0.40–0.42）同量级——不满足分支 B 恢复条件。lab-lead 不判分支、不写论文，交 PI + 审稿人。
