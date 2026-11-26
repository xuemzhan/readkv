# v3.0 GPU 实验独立分析（2026-11-26）

**范围**：GPU 实验产物位于另一分支 `origin/master`（commit `ab827c6`），本工作区通过 `.worktrees/gpu-v3` 只读查看。分析脚本 `scripts/analyze_v3_gpu.py` 从 `scores.jsonl` 重算，输出 `reports/v3_gpu_independent_analysis.json`。**没有运行 GPU，没有改动 v3 冻结产物，也没有改动当前 TMLR 稿件。**

**结论概览**：v3.0 是执行合规、产物可追溯的新研究；但其核心 E1 实验对“哪一缺陷造成翻转”的识别力很弱，E2 对 held-out split 的方向复验是本次最有信息量的新证据，E5/E6 则主要再次确认了“`E_CF` 不能单独代表迁移效用”。下列结论均按新研究边界，不回写当前稿件。

## 1. 产物完整性核验

- 39 个 `v3_*` 目录：38 个含 `scores.jsonl`，1 个 `v3_E1_B_entity_disjoint_only_s0` 保留为 ABORTED；6 个 `_r2` 为显式授权的数据任务改变重跑；E2 是单一目录 6 格、一次权威评分。
- 按 LF 规范化逐文件 SHA-256 重算：126 个 manifest 登记文件中 122 个一致；4 个不一致均为 E5/pilot 的 `manifest.json` 自引用哈希（已知 schema 设计，非内容改动）。E2 的 config/metrics/scores/manifest 哈希与 G4 独立审阅报告逐字一致。
- 全部 39 个 config 的 `zero_re_prefill=true`；模型引用为文件 SHA 钉扎链接（E5 pilot 除外，已标 NON-AUTHORITATIVE）。
- **Windows 注意事项**：本工作区的 CRLF checkout 会让未规范化的 SHA 校验显示 126/126 mismatch；须按 LF 归一化后比较，不能据此判定产物被篡改。

## 2. 独立重算与科学家签署报告的一致性

`scripts/analyze_v3_gpu.py` 从逐对分数重算 dual、`E_CF` 均值、family 簇 bootstrap 与 pair-level bootstrap。主要结果：

| 包 | 独立重算（sample-weighted family CI，seed 0 示例） | 签署报告 | 判断 |
|---|---|---|---|
| E1-A legacy joint | dual .4833；E_CF 5.3633 [2.925, 7.527]；L .3333 | 5.3633 [2.921, 7.588] | 一致（RNG 差异） |
| E1-A s2 legacy vs fully | E_CF 6.4262 [3.827, 8.861] vs 8.4304 [5.268, 11.428]（样本加权） | 6.4262 [3.752, 8.860] vs 8.4304 [5.094, 11.426] | 点估计一致；区间差来自 bootstrap 实现，见 §2 注 |
| E2 affine/kd seed0 | dual .28 / .7633；E_CF 8.5007 / 7.0169 | 同值 | 精确一致 |
| E5 joint seed0 | dual .15；E_CF 6.9854 | 同值 | 一致 |
| E6 BM seed0 | dual .2167；E_CF 8.2173 | 同值 | 一致 |

注：签署报告的 E1 family CI 与本文 sample-weighted 重算有小幅差异，因 bootstrap 实现/RNG 不同；点估计一致。family-equal 与 sample-weighted 两种估计量在少数格有差别，但都不改变结论方向。

## 3. E1：单缺陷干预的识别力不足（最重要的新判断）

签署报告的分支裁定是 `single_defect_associated` 不成立、`interaction_or_combination` 与 `seed_or_composition_sensitive` 成立。独立核验支持这一字面裁定，但需要补足一个关键限定：

1. **Panel A 的三个“单缺陷”变体对校准端没有实际干预。** `dedup_only` 在 seed 0/2 的训练文件与 legacy 字节相同；`entity_disjoint_only` 与 `template_disjoint_only` 的规则明确写“VAL only; TRAIN verbatim”。Panel A 又固定用 `fully_repaired/val_seed{k}` 评测，所以这三个变体在 Panel A 使用的 mapper 输入与 legacy 完全相同，指标当然相同。它们不能被解释为“已单独测试过去重/实体重叠/模板重叠对校准的影响”。seed 1 的 dedup 仅删 1 行（119/120），样本均值 E_CF 为 6.3286 对 legacy 的 6.3203，差 0.008 点，也不足以支持实质结论。
2. **唯一显著变化来自 `fully_repaired`，但它是整版重建。** 生成器 commit、RNG 流、实体池、模板族标签均改变（manifest 明确标为“版本差异”）。因此 E1 识别到的是“全版本变化伴随指标变化”，不是某一缺陷的因果贡献，也不是可定量分解的交互。
3. **`degenerate_only` 不可估计**是正确且重要的边界：标签缺陷不进入 ridge 拟合，而归档 `scores.jsonl` 缺逐对 logits，CPU replay 无法执行。结果目录中没有该变体，不是漏报。
4. **Panel B 的实体互斥重跑不能直接解释为缺陷效应。** `entity_disjoint_only _r2` 的 coverage 从约 .80 降到 .2333、可评估对从 48/49 降到 14；逐对记录显示 46/60 对 `evaluable=false`，且多为 `candidate_A==candidate_B` 或实体替换后金标签失效的任务退化。签署报告已标 `data_task_change=true`，正确避免将其当作纯效应；但它也说明该变体的构造质量不适合回答“实体泄漏贡献多少”。`template_disjoint_only _r2` 的 E_CF ~5.2–5.4 与 legacy ~4.9–5.1 接近，属验证文本扰动下的描述性对照。

**可用结论**：这批实验没有发现“单一缺陷即可解释翻转”的证据；但它们也没有对校准端单缺陷给出公平、有效的检验。常规写法应限于“在这些预定义变体和操作化下，未观察到单缺陷关联；整版重建伴随指标变化，构成/任务改变会显著影响可评估样本”。不能写成“泄漏/重叠不是原因”或“缺陷交互贡献了 X”。

## 4. E2：held-out split 方向复验（最有价值的新证据）

- 300 对、16 个 template family，仍低于 24 族门槛，必须标 exploratory；三个 seed 是 mapper/校准 seed，不是三份独立 test 样本，不能 pooled。
- 逐格：Self dual 恒为 .9467；affine Joint dual .2800/.3667/.3200，kd_only .7633/.5933/.6667；affine `L` .6667/.5800/.6267，kd_only .1833/.3533/.2800。方向与验证集一致：affine 迁移质量明显低于 kd_only。
- **新增配对比较**（同一 test 对，逐 seed，family 簇 bootstrap；本文重算）：affine−kd_only 的 dual 差（family 等权点估计）分别为 −0.482 / −0.227 / −0.346，family 95% CI 分别为 [−0.632,−0.316] / [−0.336,−0.115] / [−0.487,−0.199]，均不含 0。对应 `E_CF` 差值 +1.48 / +0.76 / +1.01，family CI [−1.02,3.97] / [−1.86,3.33] / [−1.58,3.55]，均含 0。
- **含义**：held-out 上“affine 的双侧正确性更差”是有统计支持的；但“affine 的 `E_CF` 更高”在 family 簇口径下并不稳健。这再次支持当前稿件 E4 的判断：`E_CF` 对迁移是否有用的区分力弱，不能作为单独终点。
- 限制：E2 未包含 mismatch/zero/random 控制，所以不能回答 held-out 上 Joint 是否携带信息；one-shot 纪律下不应为补控制或技术量重跑。

## 5. E5：额外模型对复现失败方向，不是泛化证据

- 4B→1.7B、36→28 proportional layer map、仅 affine × 3 seed。Self dual .8167/.8667/.8333，Joint dual .1500/.1833/.1667，`L`≈.667/.683/.667；`E_CF` 6.9854 / 7.6323 / 7.6615，family CI 与 pair CI 均宽。
- 本文重算的配对对照（family 簇）：Joint 的 `E_CF` 与 zero 对照差为 −0.140 / +0.297 / −0.135，与 mismatch 差为 −0.289 / +0.340 / −0.173；所有 CI 均跨 0。也就是说，Joint 的 `E_CF` 与无信息控制没有可区分的稳健优势或劣势。
- `transfer_broken=true` 由 Joint 质量坍塌触发，但 `E_CF` 并未支配控制。**可写**：“在一个额外模型对上复现了迁移失败的方向”；**不可写**：“跨模型泛化”“信息被正确利用”“E_CF 表明保真”。
- 配置字段 `protocol_version=2.0` 是复用入口 schema 的陈旧字符串；G4 R1 已以 prereg SHA `d8c2321f…` 钉住判据身份。本报告按该裁定处理，不把字段误读为 v2 实验。

## 6. E6：预算匹配内部对照再次证明 `E_CF` 不是效用指标

- 复现门 NOT PASSED，故 `v3-BM-MLP-KD` 只能称内部预算匹配对照，不能称 KVLingo/CacheLink 的 faithful baseline。
- 参数量 7,340,032，与 kd_only 相同；每 seed 960 optimizer steps、1,920 训练 forward、约 472–495 s、峰值显存约 4.61/4.67 GiB，均披露。
- Joint dual .2167/.3667/.2167，`E_CF` 8.2173/8.5934/9.4987，均高于 E1-A legacy affine 的 `E_CF`（5.36/6.32/6.43）而 dual 更低。这是“`E_CF` 更高却迁移更差”的直接实例。
- 签署报告称“BM 与 kd_only 同对排序不可核验”，因为其 staged 输入不含 kd_only 的双 CI；但完整仓库有 `p1_kd_clean_mvp_seed{0,1,2}`。本文补充配对重算：BM−kd_only 的 `E_CF` family 等权点差 +1.82/+2.10/+2.26，pair-level CI 均完全为正（如 seed0 [1.40,2.25]），family 簇 CI 因仅 8 族而跨 0（seed0 [−2.60,6.09]）。dual 方面 BM 明显更差。结论仍是描述性，不升级为方法增益，也不能把 BM 当强基线。

## 7. 对新研究写作与当前稿件的建议

1. **E1 若要进入论文，必须重写关于“单缺陷”的措辞**：当前变体只支持“整版变化/构成变化伴随结果变化”，不足以回答哪一缺陷贡献多少。若仍要追求归因，需要新设计和新 pre-reg：校准端真正只改一个缺陷、验证端保持同一任务与 gold 可评估性、保存逐对 logits 以支持 degenerate CPU replay。
2. **E2 应作为新研究主结果之一**：它把“affine 在 held-out 上 correctness 更差”从验证集扩展到此前未评测的 300 对；同时显式报告 `E_CF` 差在 family 口径下跨 0，强化当前稿件的指标效度论点。
3. **E5/E6 作为边界与诊断证据**：E5 写一个额外模型对上的失败方向复现；E6 写预算匹配内部对照与 `E_CF` 的失真案例，不写基线超越。
4. **当前 TMLR 稿件维持只读**：v3 裁决已明确另立新研究；若要引用这些结果，须另立写作任务、重新冻结措辞和判据并走完整审稿。
5. **复现注意**：所有重算需用 LF 规范化哈希；不要把通用 `bootstrap_ci_report.py` 对 E2 六格的 `arm="unknown"` 聚合当 E2 结果；不要 pooled E2/E5；不要把 E2 三个 mapper seed 当独立 replicate。

## 7.1 仓库历史注意事项

- GPU 产物所在的 `origin/master`（`ab827c6`）是一个**无父提交的根提交**，与 `main`（根提交 `bf2a2c06`）没有共同历史，二者不能直接 merge 或 rebase。本分析未合并该分支，只通过临时 worktree（`.worktrees/gpu-v3`，已加入 `.gitignore`）只读使用。
- 若要把 v3 产物纳入 `main` 作为可追溯证据，需由 PI 决定是以文件方式导入（保留逐文件哈希清单）还是保留孤立分支并在文档中注明引用方式。

## 8. 仍需如实标注的缺口

- E1 `degenerate_only` 不可估计；无逐对 logits 是根本限制。
- E1 Panel A 的单缺陷校准干预实际上未发生（train 文件相同）。
- E2 未记录峰值显存/耗时/forward/cache 形状/Self–Identity 技术量（one-shot 不补测）；无 held-out 控制。
- E5 仅一个额外模型对、仅 affine、8 family；config 的 `protocol_version` 陈旧字段需随结果一起披露。
- E6 外部方法复现门未过；BM 与 kd_only 的 family-簇差值不显著，pair-level 显著但仅描述性。
- 所有包 <24 family，全部 exploratory；无外部注册；agent 不代为投稿。
