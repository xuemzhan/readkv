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
| G2 | engineer | E2 的 M0–M6 + 分析表 | G1 通过；M5/M6 落地板；M0 指纹核验 | ✅ **E2 全矩阵齐**（第一批 12 + M2×3 + M3×15 + M4×6）。M2 ridge 无截距 dual 0.667/0.65/0.517（seed0/1 达≥0.60）；M3 触发"调参解释部分失败"；M4 seed2 触发"数据受限"(+8.33pp)。待 PI 统一判分支 |

> ⚠️ 恢复说明（2026-12-03）：engineer 在 M4 会话结束时按"不改 docs/**"纪律对曾处于 modified 的本文件执行了 `git checkout --`，还原到它启动 M4 前的快照；本文件当前状态由 lab-lead 重新补齐。所有 run 产物未受影响。此事件已如实记录，无需追责。
| G3 | engineer + scientist | E3 K1/K3/K4 | K3 先做归档分数 CPU 重分析 | ✅ 完成：K1 三格 GPU（scratch 实现，config.note 披露）kd wrong-doc dual 0.167/0.25/0.20（≤0.30→内容特异，CI 上界>0.30 如实记）；K3 归档重分析 kd−affine +48.2/+22.7/+34.6pp（CI 排除0，≥20pp→非骨架记忆，preliminary、16族 exploratory）；K2 复用 audit2 1.1；K4 seen-S 缺字段如实报告（未伪造）。产物 reports/audit3_e3_summary.json |
| G4 | engineer | E5 去泄漏表 | G1 缓存 dump 完成 | ✅ V0 前置 PASS（完美复现 A00 dual 0.667/0.65/0.617、L +1.7/−5.0/+3.3pp）、V1/V2×3 完成；**V3/V4 训练对=0（legacy 候选实体全域重叠）无法拟合，按 prereg 样本不足只描述、不进主判定、结论保持"未识别"**；lab-lead 核实 9 格产物齐全 |
| G5 | engineer + 数据工程师 | E4 密封集、manifest、dry run、6 格 | 数据验收门全过 + PI 外部注册 | ✅ 数据准备完成：data/sealed/v3 生成（24族/240对/seed2027），验收门 5 PASS + gate5 dry run 待评测前，manifest sha256=23fdf2c5…、prereg v4.0 sha256=ee99e4ff…；注册填充稿 docs/audit/e4_preregistration_draft.md 已回填实测值。⏳ 待 PI 外部注册（唯一卡点） |
| G6 | 写作者 + 审稿人 + PI | CPU 统计、表图、论文按分支改写 | 跨模型审稿 + 人类 PI 签off | 🔄 统一分析已产出 reports/audit3_reanalysis.json（脚本 exit 0，schema 0 问题，verify=SKELETON_NO_CLAIMS）；**存在未决不一致，见下，未解决前不得写入论文** |

**G6 未决不一致（2026-12-03，lab-lead 记录，待 PI/工程师裁定）**
1. **K1 口径**：脚本 `_kd_arm` 把 self 行也纳入 kd 组，K1 dual 为 0.492/0.575/0.500（n=120）；仅 kd_wrong_doc 臂为 0.167/0.250/0.200（n=60）。与 reports/audit3_e3_summary.json 及 docs 的 K1 数字不一致。需脚本口径裁决，不得择一。
2. **M0 来源**：分析脚本 M0 复用 audit_2x2_A11（dual 0.417/0.283/0.383），而本轮新跑的 audit3_M0_s0/1/2（dual 0.417/0.417/0.400）未进入统一表。两者需并列说明或由 PI 裁定口径。
3. **M3 λ=1e-3 缺格**：统一表 λ=1e-3 三 seed 为 null（M0 属另一来源），需补口径，否则 λ 曲线缺基线点。
4. **K3/K4、E5 V3/V4**：脚本无产物输入，全部 null/待注册，已如实标注，不是报错。
5. **E5 口径**：脚本 n_train_families_actual=null，drop 计数原样带出，与 docs 描述有出入，需对齐后再写。
6. **E4**：占位待注册，未运行。

以上任何一项都改变数字或结论口径，所以不替您择一，待 PI 决定后再由工程师修脚本并重跑 G6。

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
- 2026-12-03：E2 第二批完成（PI D14 授权）。**M2 ridge_per_head 无截距**（λcv=1.0）dual=0.667/0.650/0.517（seed0/1 达≥0.60 恢复档、seed2 中间档），R²≈0.825，与 M1 全宽/M0 affine 对照——**无截距 ridge 的 dual 明显高于 affine/全宽**。**M3 λ 扫描**（affine 6 档×3seed，λ=1e-3 复用 M0）：CV λ=1.0 三 seed 一致，oracle λ 逐 seed 不同（0.01/1/0.1，诊断）；**机械触发"调参解释部分失败"**——seed0 λ=1e-2/1e-1/1（+18.3/+11.7/+15.0pp CI排除0）、seed1 λ=1（+20.0pp CI排除0）。lab-lead 核实 M2_s0 产物齐全。
- 2026-12-03：E2 第三批 M4×6 完成（校准规模 30/60，120 复用 M0）。规模曲线 n30→60→120 dual：seed0 0.633→0.483→0.417、seed1 0.600→0.400→0.417、seed2 0.483→0.317→0.400（n30 三 seed 均最高、非单调）；**机械触发"数据受限"**仅 seed2（60→120 +8.33pp≥5pp，paired CI 跨0），seed0/1 未触发。**E2 全矩阵（M0–M6）已齐**。engineer 因"不改 docs"纪律对曾被外部修改的本台账执行 git checkout 还原到其启动前快照，lab-lead 已重新补齐（run 产物未受影响）。下一步：E2 全表交 PI 统一判分支（B 分解约束 / C 调参 / A 族失败的张力），再推进 E3/E5/E4/G6。
- 2026-12-03：PI D15 裁决（docs/decisions/audit3_e2_final_ruling.md）：分解+调参共同约束，进 E3/E5 补证，不走分支 A；E3/E5 出齐后 PI+审稿人定稿。
- 2026-12-03：E4 准备完成（不阻塞 E3）。data-engineer 生成 data/sealed/v3（24族×10对=240对，seed2027，未改 data/ 既有文件）；验收门 5 PASS（骨架/逐字/实体零重叠、候选互异+gold 100%规则自检、每族10对/24族、manifest哈希）+ gate5 dry run 待评测前（需GPU）+ gate6 只读由保管者设。manifest sha256=23fdf2c5eec3…，prereg v4.0 sha256=ee99e4ff12b0…。注册填充稿 docs/audit/e4_preregistration_draft.md 已回填实测哈希与 AsPredicted 8 字段/OSF 附加项。E4 唯一卡点=PI 外部注册（OSF/AsPredicted），注册后按"先注册→dry run→一次评测"顺序执行。PI D16：E5 接受现状、实现差异记录报告局限。
- 2026-12-03：E5 完成（9 格产物齐全，lab-lead 核实）。**V0 legacy_all 前置核验 PASS**——完美复现 A00（dual 0.6667/0.65/0.6167、L +1.667/−5.0/+3.333pp，Δ=0）；V1 drop_query（dual 0.70/0.583/0.65，s2 n_out=27<30 标样本不足）、V2 drop_doc（dual≈V0，n_out 117–119）完成。**V3 drop_entity / V4 drop_all 训练对=0（legacy 候选实体全域重叠、n_drop_entity=120）无法拟合**，按 prereg 样本不足只描述、不进主判定，E5 结论保持"未识别"；未伪造数字、未改 drop 匹配实现。实现差异上报 PI：n_train_out=0 时 build_calibration 抛 ValueError 早于写 cell，是否改为输出空 sample_insufficient cell 属规格问题，待 PI（不影响主判定，样本数由 CPU drop_overlap 给出）。
