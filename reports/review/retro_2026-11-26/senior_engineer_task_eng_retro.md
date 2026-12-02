# 任务线 · 工程实现与可复现性复盘

> 来源：子代理 `senior-engineer`（工程实现与可复现性审计）。该子代理达到步骤上限，未能自行落盘；本文件由主会话根据其最终回报整理写入。
> 核实状态：标注 **[已核实]** 的条目由主会话独立复核过；其余为子代理只读审计结论，未经脚本重跑。
> 只读复盘，不改代码、数据、判据、运行产物。本文件为批评候选与整改建议，不构成 GO。

## 1. 结论摘要

1. **[P0] 可追溯性随 HEAD 前进而失效**：commit `35e78e0` 为 `src/readkv/models/gpu_backend.py` 增加约 392 行，该文件属于 `consistency_check` 的 `RUN_CODE_PATHS`。在当前 HEAD 重跑一致性检查，权威 run 的 `run_code_unchanged_vs_head` 很可能翻为 false。冻结报告中的 head_hash（3ed85f0）已过时；`manifest.json` 只记产物哈希、不记代码哈希，无法做不随 HEAD 移动的 pinned 审计。
2. **[P0] v3.0 相关 Git 快照存在于孤儿分支**：`origin/master` 是孤立的 squash 单提交 `ab827c6`（"v3.0 GPU study: G0-G4 complete, 39 formal cells"，1351 文件），不在本地 `main` 的历史内。它与本地 `main` 无 merge-base，不可祖先校验，且存在被 GC 的风险。其 39 个 cell 与 `main` 中 audit_2x2 / audit_seq run 的对应关系未经机器核对。
3. **[P0 / 署名冲突，已核实]** `papers/readkv_v2_zh/main.tex:16` 署名为 5 人（Xuemin Zhang、Liangbin Hu、Kun Yi、Liheng Zhong、Junpeng Yu），与 `docs/decisions/human_decisions.md:14`（决策 6：单作者 **Zhang Xuein**）及其余所有英文稿冲突。姓名拼写亦不同。
4. **[P1] 测试计数过期**：README 写 53 passed；提交 `36e48fa` 写 58 tests；当前 `tests/` 为 15 个文件、79 个 `def test_`。README 数字已过时至少两次。
5. **[P1] dtype / kernel 只校验键是否存在，不校验值**：`consistency_check.py` 约第 324–326 行。`dtype=fp16` 的 run 也能通过，而 README 第 265 行声称校验了 dtype / kernel，表述过度。
6. **[P1] RUN_CODE_PATHS 遗漏真正产出结果的代码**：`src/readkv/evaluate/counterfactual.py`（E_CF 指标核心）、`controls.py`、`decision.py`、`evaluate/pipeline.py`、`cache/**`、`runtime/**` 均被导入但不在校验集中。当前这些文件自 efc3ba3 到 HEAD 无差异，因此现状无害，但契约存在缺口。
7. **[P1] 文档与磁盘现状脱节**：`docs/reproducibility.md` §6 称 `reports/data/gpu_experiments` 尚未产出，实际目录已存在（`v1/` 含 134 个文件）。`reports/runs/` 现有 67 个 run 目录，而 README 与 reproducibility §5.2 仍写「31 项」。
8. **[P1] README 与最新裁决链分叉**：README 指向 `p5_final_signoff`（TMLR）；而 git log 显示 `arxiv` 包、v2.8 重签 off，以及 `b457b4d` "unconditional GO for TMLR submission"，三者叙事不一致。
9. **[P2] 本地 main 与 origin/main 分叉**：本地 `main`（HEAD `f782046`，71 提交）比 `origin/main`（`cea92b2`）多 3 个未推送提交（f4a1770 / de78320 / f782046，均为 v3 证据整合与 arXiv 稿）。
10. **[P2] arXiv 包从未编译**：`arxiv_conversion_notes.md` 自认本机无 LaTeX 编译器；kd seed2 存在跨源差异（metrics.json 7.211 [6.078, 8.322] vs bootstrap_summary.json 7.210 [6.074, 8.331]），标注为「未裁定」。

## 2. 发现清单（附证据）

### 2.1 代码—文档—产物一致性
- `reports/runs/p1_clean_mvp_seed0/config.json`：`git_hash=efc3ba3`；teacher / student 路径为 `/root/.cache/modelscope/models/Qwen--Qwen3-{1.7B,0.6B}/snapshots/master`，与 README §3 一致。但 revision 为 `master`，未钉 commit，reproducibility §7.5 的限制仍在。
- `efc3ba3` 与 `6413ba0` 均为本地 `main` 的祖先（`merge-base --is-ancestor` 通过），ancestry 可追溯成立。
- `reports/environment.json`：Python 3.13.11、torch 2.15.0+cu132、transformers 5.24.0；**无驱动版本、无 uv 版本、无模型权重 commit 或文件哈希**。Qwen3-4B 未入 models 字段。
- **Python 版本不一致**：本机工作区的 `__pycache__` 全为 `cpython-314.pyc`，本机 `python --version` 为 3.14.3；README 与 environment.json 写 3.13.11（GPU 机）。README「本机实测」未区分机器，且无本地 `.venv`。

### 2.2 `hooks.py`（已核实函数存在，`hooks.py:467`）
- zero-re-prefill 三重断言（每次 forward 的 token 数 ≤ query_len+1；doc token 数为 0；forward 次数为 1+decode）实现正确；de-RoPE / re-RoPE 走 fp32；E0 bit-identical round-trip 已实证。
- **残余风险（P2）**：`verify_zero_re_prefill` 是**计数审计，而非内容审计**。若调用方喂入与 query 等长的错误 token，三项检查仍会通过。防护依赖 E0 与调用侧正确性，应在文档中明确披露。

### 2.3 统计实现
- `stats/bootstrap.py` 与 `bootstrap_ci_report.py`：template_family 主簇 + pair-level 敏感性双报；`exploratory=(n_clusters<24)`；seed 取自 `config.bootstrap_seed`；10,000 resamples。与 v2.3 口径一致。
- P2 缺陷：`cluster_bootstrap` 不校验簇内配对结构；`paired_bootstrap` 的 `stat=np.mean` 参数化过度，替换统计量可能悄悄改变口径。

### 2.4 `consistency_check.py`
- 覆盖：git ancestry、跑分代码 diff、code_tracked、zero_re_prefill=true、model_pair 路径标记与层数、protocol 白名单、v2.8 专用字段。
- 缺口：见结论 5（dtype / kernel 仅查键）与结论 6（RUN_CODE_PATHS 遗漏）。
- 时效性缺口：结论 1。

### 2.5 测试覆盖
- 79 个测试函数，但 `test_hooks.py` 仅约 3 KB、两个测试，覆盖远薄于实现复杂度。
- 数据泄漏检查（退化对、跨 split 重叠、实体池）在 manifest 层有记录，是否有专门单测未确认。

## 3. 优化建议

| # | 建议 | 优先级 | 负责角色 | 阻塞投稿 |
|---|---|---|---|---|
| E1 | 为 v3 / audit / B0 产物建立**pinned 代码哈希**（在 manifest 中记录所依赖源码文件的内容哈希，而不只是 HEAD），使审计不随 HEAD 移动；或以冻结报告的 head_hash 为基准重算 | P0 | engineer + PI 裁决口径 | 是 |
| E2 | 为 `origin/master` 孤儿快照建立可追溯引用：在本地保留分支或在 `main` 中加入证据指针（提交哈希、文件清单哈希），防止 GC 后不可追溯 | P0 | engineer | 是 |
| E3 | 署名冲突：`readkv_v2_zh` 的 5 人署名需由真实 PI 裁决并统一为决策 6 的单作者；英文稿已一致 | P0 | PI 裁决 + writer | 是（若中文版随投） |
| E4 | dtype / kernel 改为校验**值**（白名单：bfloat16 / sdpa），并同步修正 README 的表述 | P1 | engineer | 否 |
| E5 | 将 `counterfactual.py`、`controls.py`、`decision.py`、`evaluate/pipeline.py`、`cache/**`、`runtime/**` 纳入 RUN_CODE_PATHS，并加回归测试 | P1 | engineer | 否 |
| E6 | 更新 README 与 reproducibility：测试数（以一次实测为准）、run 数（67 目录，区分权威 / superseded / non-authoritative）、gpu_experiments 目录状态、python 版本的机器归属 | P1 | doc-engineer | 是 |
| E7 | 补全环境记录：驱动版本、uv 版本、模型 revision（commit 或文件哈希）；环境文件分机器记录 | P1 | engineer | 否（但建议） |
| E8 | 新增三个关键测试：（a）`verify_zero_re_prefill` 的负向 / 内容级测试，暴露「错 token 仍计数通过」的缺口；（b）dtype / kernel 值校验与 RUN_CODE_PATHS 回归；（c）2×2 / seq 审计产物与 bootstrap_summary 的数字一致性回归，防转录漂移（即 kd seed2 7.211 / 7.210 类问题） | P1 | engineer | 否 |
| E9 | 本地 main 与 origin/main 的 3 个未推送提交：推送或在报告中注明 | P2 | engineer | 否 |
| E10 | arXiv 包编译：在具备 LaTeX 的环境中编译并附 PDF 与日志；kd seed2 差异由 PI 裁定统一口径 | P2 | writer + PI | 否（arXiv 包本身） |
| E11 | CI 门禁：`consistency_check` 与 `pytest` 进入 CI（pre-commit 或 push 钩子）；`collect-only` 需在带 torch 的环境验证 | P2 | engineer | 否 |

## 4. 不建议做的事

1. 不要为了让 consistency 全部通过而放宽 `RUN_CODE_PATHS` 或 `run_code_unchanged_vs_head` 的判定；应补哈希而非删检查。
2. 不要改写已冻结的 head_hash 或 manifest 中的产物哈希，应以新增字段记录 pinned 哈希。
3. 不要把 `verify_zero_re_prefill` 的计数通过解读为内容正确，文档中须写明其边界。
4. 不要在未经 PI 裁决的情况下统一 seed2 的 7.211 / 7.210 数字，也不要取平均。
5. 不要删除 `origin/master` 孤儿分支，在建立可追溯引用前不得动它。

## 5. 需 PI 裁决的开放问题

1. 冻结审计的口径：以 head_hash 3ed85f0 为准，还是补做 pinned 代码哈希审计？（对应 E1）
2. `readkv_v2_zh` 的署名如何处理：统一为单作者，还是保留多作者并由 PI 另行决定？（对应 E3）
3. origin/master 孤儿快照的处置：保留为证据来源，还是合并进 main 历史？（对应 E2）
4. seed2 的 7.211 与 7.210 以哪一个为准？（与统计线 R7 一并裁定）
5. 测试数与 run 数在 README 中以哪个时点为准？

## 6. 自我声明

- 模型家族：MiniMax（`opencode-go/minimax-m3`），子代理执行。注意：原派 `senior-engineer` 配置为 glm-5.3，本次实际执行者的模型以运行记录为准，此处以子代理回报为准。
- 检查方式：只读。未运行训练或实验，未运行会覆盖 `reports/` 的命令，未在 GPU 上执行任何操作。
- 未完成项（因步数上限）：第二个权威 run（如 `p1_kd_clean_mvp_seed1` 或 anchor run）的三件套哈希核对；`runs_index.json` 与 67 个目录的逐条比对；`p5_final_signoff.md` 中 head_hash 的精确交叉引用；`supplement.zip` 与 `supplement/v3_gpu` 的一致性核对；pytest collect-only 验证。
- 主会话已核实：`readkv_v2_zh/main.tex:16` 为 5 人署名；`human_decisions.md:14` 为单作者决策；`hooks.py:467` 存在 `verify_zero_re_prefill`。其余条目为子代理审计结论，未经独立复核。
