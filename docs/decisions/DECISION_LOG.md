# 决策日志（DECISION LOG）

> 单一真相源：所有「最终 / 签off / 收口」裁决的时间序索引。本文件只增不改，旧裁决文件正文一律不回写，只在文件头加 `STATUS` 行指向本日志。
> 当前 active 裁决：`p5_full_candidate_resignoff.md`（2026-11-24，CONDITIONAL，唯一残余条件=真实 PI 编译并复核）。
> 后续补充：`docs/decisions/pi_directive_2026-11-27.md`（真实 PI 对复盘的 8 项批复）。

## 1. 时间序索引

| # | 日期 | 文件 | 裁决要点 | 状态 |
|---|---|---|---|---|
| D1 | 2026-11-23 | `clean_data_reversal_ruling.md` | 数据修复后方向翻转；旧正向证据撤回 | active（历史起点，未被推翻） |
| D2 | 2026-11-23 | `final_boundary_study_signoff.md` | 项目定性为失败边界 / 数据教训研究；P2 取消；P5 暂缓 | superseded by D4 → D6 |
| D3 | 2026-11-23 | `research_scope_update.md` | 研究范围收口；贡献(1)(2) 撤回、(3) withheld | active（范围约束） |
| D4 | 2026-11-23 | `final_signoff.md` | P0–P1 放行、P2 有条件 GO | superseded by D2（P2 后续正式取消） |
| D5 | 2026-11-23 | `p5_final_signoff.md` | P5 附条件签 off；SQuAD 锚点待补 | superseded by D6 → D7 |
| D6 | 2026-11-23 | `p5_final_resignoff.md` | 2×2 后 P5 无条件 GO | superseded by D7（D7 明写取代） |
| D7 | 2026-11-24 | `p5_full_candidate_resignoff.md` | 完整候选评分后 CONDITIONAL FINAL SIGN-OFF | **ACTIVE（最新签off）** |
| D8 | 2026-11-23 | `final_project_closeout.md` | 项目收口、无遗留任务 | historical/superseded by D7、D9（计数与任务状态已过期） |
| D9 | 2026-11-27 | `pi_directive_2026-11-27.md` | 真实 PI 8 项批复：v3 标初步；arXiv 稿 canonical；修摘要；STATUS 头注；中文署名统一；补 SQuAD；重跑 reports 产物；pinned 审计 | **ACTIVE（执行指令）** |
| D10 | 2026-12-02 | `audit3_gpu_scope_ruling.md` | PI 批准 audit3 的 E1–E5 全范围；E4 本次不做（不新建密封集、不外部注册、无 confirmatory 主张）；运行前仍须 PI 冻结 v4.0 + 技术门 | superseded by D11（E4 范围已修订） |
| D11 | 2026-12-02 | `audit3_gpu_scope_amendment_e4.md` | PI 追加：E4 纳入，完整范围 E1–E5 / G0–G6；ModelScope 为模型来源，E4 密封集仍须新建（不可直接用公开数据集）；confirmatory 取决于 PI 外部注册 | active |
| D12 | 2026-12-02 | `audit3_e1_ruling.md` | E1 裁决：C2 中间态认定分解约束成立（C3 已证明置换注入）、C2 不作废、不按 D 停；R² 用逐层口径；授权进 E2（M0 复用 A11 须核验指纹，指纹不符则重跑不混算） | active |
| D13 | 2026-12-03 | `audit3_m6_ruling.md` | M6 s1 dual=0.3000 认定为边界现象（1/3 seed、CI 跨 0、另两 seed<0.30），解除 STOP、授权继续 M1（linear_fw×3），边界命中如实披露，不改判据 | active |
| D14 | 2026-12-03 | `audit3_e2_b2_ruling.md` | M1 中间档 dual=0.45/0.50/0.5333 暂不判分支；授权继续 E2 第二批 M2/M3/M4，完成全矩阵后统一判分支；不改判据、不预先认领分支/贡献 | active |
| D15 | 2026-12-03 | `audit3_e2_final_ruling.md` | E2 全矩阵定分支：分解+调参共同约束（M2≥0.60/M3调参/M4规模/D12），不走分支A；授权进 E3/E5 补证，出齐后 PI+审稿人定稿措辞 | active |
| D16 | 2026-12-03 | `audit3_e5_ruling.md` | E5：V0 前置 PASS、V1/V2 完成；V3/V4 训练对=0 接受现状（样本不足只描述、结论保持"未识别"）；实现差异记录到报告局限，不改代码/判据 | **ACTIVE（最新裁决）** |

## 2. 当前有效约束（合并 D7 + D9）

- **稿件**：`papers/readkv_v2_arxiv/` 为唯一 canonical 投稿包；其余目录为派生 / 历史，见 `docs/manuscript_versions.md`。
- **v3.0 GPU 波**：标为初步结果；G1 门控未放行、无独立 PI 授权文件、run provenance 不完整；不属主证据、不恢复任何已撤回贡献。
- **SQuAD 锚点**：已按冻结值（Self F1 0.1975；affine Joint 0.0051；kd Joint 0.0014；EM 全 0；seed0/240 例）以 `exploratory_disclosure` 补入正文 §`sec:squadanchor`。
- **贡献状态**：(1) 撤回、(2) 撤回 / withheld、(3) withheld；`real=0`；主终点未评估；封存 test 未评测。
- **署名**：Zhang Xuein `<zxm0813@gmail.com>`（单作者，真实 PI 决策 6；中文版已统一）。
- **venue**：TMLR（真实 PI 决策 5）。真实 PI 本人经 OpenReview 提交；agent 不代为提交、不代签。
- **残余条件**：真实 PI 在具备 LaTeX 的环境编译 canonical 稿并检查 overfull boxes；§9 章节级引用全文复核为非阻塞投递前项。

## 3. 维护规则

1. 新裁决只新增文件 + 在本日志追加一行；不得改写已签文件正文。
2. 被取代的裁决在文件头加 `> **STATUS: superseded** by ...`，并指向本日志。
3. 本日志的状态列只允许 `active` / `superseded by <id>` / `historical`。
4. 冲突升级由真实 PI 裁决，裁决理由写入新文件；不得取平均或自行合并口径。
