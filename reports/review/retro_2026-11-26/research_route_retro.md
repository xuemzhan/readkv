# 任务线 · 研究路线与决策链复盘

> 来源说明：原派 `research-advisor`（改派 `scientist`）因额度不足失败。本文件由主会话基于仓库冻结产物撰写，**不是独立的新联网审稿**，也不替代 PI 裁决。联网文献部分仅引用仓库现有审稿中已记录的来源，未做新的检索。
> 只读复盘；不改代码、数据、判据、论文与运行产物。

## 1. 结论摘要

1. **方向翻转本身证据充分**：从 V2.0「反事实功能保真」到「失败边界 + 数据泄漏教训」的 PIVOT，由 `clean_data_reversal_ruling.md` 支持，前后对照（E_CF 1.93–2.12 → 6.90–8.54；dual 0.62–0.67 → 0.28–0.42；`broken=false → true`）连续、可追溯。
2. **决策链已被多次「重新签off」覆盖，且多数未标注 superseded**（与统计线 P0-1 同一发现）：`final_signoff`（放行 P2）→ `final_boundary_study_signoff`（P2 取消、P5 暂缓）→ `p5_final_signoff`（附条件）→ `p5_final_resignoff`（无条件 GO）→ `p5_full_candidate_resignoff`（CONDITIONAL，2026-11-24）。当前有效者应为最后一份。
3. **v3.0  GPU 波是一段未裁决的「第二条研究线」**：判据写在 `papers/.../supplement/v3_gpu/`，引用不存在的授权文件，G1 未放行，13 个 run 未登记，却已进入 arXiv 稿正文与摘要。这是研究路线中最需要 PI 裁决的分叉。
4. **研究问题层面的核心贡献仍然成立，但措辞上限必须守住**：真正站得住的是「具体预注册翻转案例 + 单合成基准上的成对 E_CF 审计轨迹」，不是通用审计方法或一般泄漏教训（见 `paper_a_final.md` §1.3、M3）。
5. **主终点始终未评估**：CF 方法 vs kd_only 在封存 test 的成对 E_CF 差异从未计算，封存 test 全程未碰。贡献(3) withheld、P3 永久放弃有据。
6. **外部效度非常薄**：`real=0`；SQuAD 锚点仅 seed0 / 240 例、EM 全臂触底、kd 对照未复现合成域「保持效用」，按 v2.4 只能作 `exploratory_disclosure`。
7. **团队协作编排偏重**：14 个子代理 + 2 个项目 skill + 多轮签off，对一个最终定位为 modest contribution 的负面研究，流程成本偏高；且与「写改审循环最多 2 轮」的规定相比，签off 文档已达 5 代。
8. **「不另立修复 broken transfer 新课题」是正确边界**，但 v3.0 波客观上重新打开了这条线（4B→1.7B、300 对 held-out），两者需在 PI 层面统一。

## 2. 发现清单

### P0
- **R-1 未裁决的 v3.0 分叉**（详见统计线 P0-4）：授权文件 `docs/decisions/gpu_v3_scope_ruling.md` 不存在**[已核实]**；判据不在 `configs/prereg/`；G1 `进行中 / gpu:false`；产物写在声明只读的 `papers/` 目录；13 个 run 未入 index；`git_hash: "no-git"`**[已核实]**。arXiv 稿 line 62、128、141、333、1078–1115 已将其写入正文。
- **R-2 稿件定位冲突**：匿名稿 / 长稿称「第二模型对、封存 test 未评测」，arXiv 稿称「previously unevaluated held-out split and one additional model pair」并报告结果。两种叙事不能同时成立。

### P1
- **R-3 决策链无单一真相源**：见结论 2；读者无法仅凭目录判断哪份裁决有效。
- **R-4 贡献措辞上限易被突破**：`p5_final_signoff.md:61` 建议 cover letter 强调「可复现的数据审计方法论」以规避 audience-too-narrow，与论文 `main.tex:813–816`（"nor do we claim ... a new audit method or general leakage lesson"）冲突。
- **R-5 相关工作的章节级细节未经全文核验**：`paper_a_final.md` M2 点名 CacheLink 四臂诊断等，仓库内已有如实披露，但正文以既定事实陈述。
- **R-6 统计口径在决策层未统一**：`final_boundary_study_signoff.md` 的 kd 表仍为 pair-level CI，论文已并列双口径；7.211 / 7.210 的舍入差异未由 PI 裁定。

### P2
- **R-7 流程开销**：签off 5 代、报告目录 33+ 个文件，与 modest contribution 的定位不匹配；建议将「决策日志 + preflight 门控」作为单一真相源，旧文件只保留链接。
- **R-8 负面结果强度边界已经正确设定**：`transfer_broken` 单信号、8 族 exploratory、单等深对、合成域、封存未评测——后续任何稿件都不得删减这些限定。

## 3. 优化建议

| # | 建议 | 优先级 | 负责角色 | 是否阻塞投稿 |
|---|---|---|---|---|
| D1 | 对 v3.0 作出 PI 裁决（追认 / 撤出 / 标为初步），并据此统一 arXiv 稿与匿名稿的「第二模型对」叙事 | P0 | PI | 是 |
| D2 | 建立单一决策日志，旧签off 文件加 STATUS 头注（见统计线 R1） | P0 | doc-engineer + PI | 是 |
| D3 | 把 cover letter 措辞上限写死为 `main.tex:813–816`，禁止升格为通用审计方法 | P1 | writer + PI | 是（若投稿） |
| D4 | 统一四版本 p 值措辞为「exploratory, uncorrected」（见论文线 B 审稿 P2-2） | P1 | writer | 否 |
| D5 | 建立 `docs/manuscript_versions.md` 与 per-dir `VERSION_STATUS.md`，只加不删 | P1 | writer + doc-engineer | 是 |
| D6 | 将 §9 章节级引用核验降为摘要级措辞，或做一次全文核验并留痕 | P1 | writer | 否 |
| D7 | 未来若重启方向，必须先由 PI 新裁决并冻结新 prereg；不得在现有稿件上追加结果 | P1 | PI | 是 |

**不建议为了补强而做的事**：事后更换主终点、重新挑 seed、恢复贡献(1)(2)、把 kd 的 exploratory gap 升格为正式发现、把 SQuAD 解读为外部效度验证、启动 real 数据收集以「补」外部效度（当前 M4 已受阻且 PI 已裁定不启动）。

## 4. 需 PI 裁决的开放问题

1. v3.0 波三选一（同统计线 Q1）。
2. 当前唯一 active 裁决的正式确认（`p5_full_candidate_resignoff.md`？）。
3. canonical 稿件确认（匿名稿 vs arXiv 稿）。
4. cover letter 的「audience too narrow」应对方式：在保持 modest contribution 措辞下如何写。
5. 是否公开 arXiv 预印本；若公开，用哪一版。
6. 研究范围是否正式收口为「never reopen」；v3.0 是否算例外。

## 5. 自我声明

- 撰写者：主会话（Hy4 flash Free），非独立子代理；未联网检索。
- 依据：`README.md`、`docs/decisions/**` 关键裁决、`reports/review/paper_a_final.md`、`reports/review/meta_review/current_task_meta_review.md`、`reports/review/research_advisor/**`、`reports/review/retro_2026-11-26/**` 的已核实条目，以及对 `papers/readkv_v2_arxiv/main.tex`、`papers/readkv_v2_tmlr_anonymous/main.tex`、`anchor_eval_summary.json` 的 grep 核验。
- 局限：联网新颖性与 TMLR 政策部分未做新检索，沿用仓库既有审稿结论；本文件不替代研究问题顾问的独立评估或 PI 的方向裁决。
