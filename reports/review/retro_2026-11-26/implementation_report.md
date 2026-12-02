# 复盘整改执行报告（2026-11-27）

> 依据：真实 PI 对 `FINAL_PI_SYNTHESIS.md` 的 8 项裁决（`docs/decisions/pi_directive_2026-11-27.md`）。
> 本报告只记录已落地改动与残留问题，不构成投稿 GO。

## 1. 八项裁决执行状态

| # | 裁决 | 状态 | 关键产物 |
|---|---|---|---|
| 1 | v3.0 标为初步结果 | 已完成 | `docs/decisions/v3_preliminary_results_ruling.md`；canonical 稿 8 处 preliminary 标注 |
| 2 | arXiv 稿为 canonical | 已完成 | `docs/manuscript_versions.md`；4 份 `VERSION_STATUS.md` |
| 3 | 摘要事实错误修正 | 已完成 | canonical 稿摘要 + 结论；匿名稿、中文稿同步 |
| 4 | 旧签off 加 STATUS 头注 | 已完成 | 5 份签off 头部 STATUS 行；`DECISION_LOG.md` |
| 5 | 中文署名与 arXiv 一致 | 已完成 | `papers/readkv_v2_zh/main.tex` 单作者 |
| 6 | SQuAD 锚点按冻结值补入 | 已完成 | canonical 稿新增 `sec:squadanchor` |
| 7 | 重跑顶层一致性 / bootstrap 产物 | 已完成（见 §3） | 两份 JSON 已刷新 |
| 8 | pinned 代码哈希审计 | 已完成 | `scripts/pinned_code_hash_audit.py`；`reports/pinned_code_hashes.json` |

## 2. 论文改动明细（canonical = `papers/readkv_v2_arxiv/main.tex`）

- 摘要：等价检验表述改为「边际 δ=2 内部设定、未外部注册；seed1 三对照成立、seed2 仅随机对照成立」（与 `docs/audit/reanalysis_results.md:23` 及 v2.9 冻结判据一致）；GPU 补充改为 preliminary / 非主证据；`We release` 改为「配套材料提供，不另作公开数据发布」。
- 贡献(5)、RQ5、残余边界、Results 数字来源段、`sec:v3gpu` 段首、结论、数据可得性：均加入 preliminary 与 G1 未放行 / 无独立授权文件限定。
- 新增 `sec:squadanchor`：SQuAD v2.0 dev，240 题、seed0、首参考答案；Self F1 0.1975 / EM 0；affine Joint F1 0.0051（2.6%，drop 0.1924）；kd Joint F1 0.0014（0.7%，drop 0.1961）；EM 全臂 0；明确定性为 exploratory_disclosure，不建跨源效度、不替代反事实评测、不与合成 CI 合并；数字来自 `reports/anchor_eval_summary.json`。
- 引言、局限、数据可得性段同步 SQuAD 表述；删除全部 "not used as evidence here"。
- 判据路径由不存在的 `configs/prereg/gpu_followup_v3.0.yaml` 更正为 `papers/readkv_v2_arxiv/supplement/v3_gpu/gpu_followup_v3.0.yaml`。
- 中文稿署名统一为单作者 Zhang Xuein `<zxm0813@gmail.com>`；中文摘要的等价检验与发布措辞同步。
- 非 canonical 的匿名稿同步修正两处摘要事实错误；所有版本加 `VERSION_STATUS.md` 标注非权威。

## 3. 顶层产物重跑结果（PI 授权决策 7）

| 产物 | 重跑前 | 重跑后 | 说明 |
|---|---|---|---|
| `reports/consistency_report.json` | 43 项，9 ok / 34 fail | **64 项，6 ok / 58 fail** | 覆盖增加；ok 下降 |
| `reports/bootstrap_summary.json` | 31 项 | **60 项**（含 12 个 2×2、12 个序列评分、6 个 `_b0`） | 覆盖率提升；v3 不在其中（其 run 不在 `reports/runs/`） |

**失败原因分布（consistency）**：50 项 `run-producing code differs between config.git_hash and HEAD`；17 项旧 commit 缺跑分代码路径；9 项 `unknown model_pair`；8 项 `no-git`；6 项 `protocol_version '1.0'`；3+3 项 teacher/student 路径与 pair 不符；3 项 layer_map 不符。

**解释与边界**：
- 主导失败项（50）来自 HEAD 相对判定：当前 HEAD `f782046` 之后 `gpu_backend.py` 增加约 392 行，导致大量旧 run 的 `run_code_unchanged_vs_head` 翻 false。这**不是新发现的科学失效**，而是审计基准随 HEAD 移动。
- pinned 审计（`reports/pinned_code_hashes.json`）为 27 个权威 run 各自记录其 commit 上的代码 SHA-256：全部成功钉住，21 个相对 HEAD 漂移。**未修改 `consistency_check.py` 的任何判定逻辑，未放宽门槛**；pinned 字段是独立信息源。
- 9 项 `unknown model_pair`、8 项 `no-git`、17 项旧 commit 缺路径是真实 provenance 缺口，如实保留，需 PI 后续裁决是否补元数据（不得为了让检查变绿而放宽判定）。

## 4. 残留问题与待裁决

1. **是否让 pinned 审计进入 consistency_check**：当前 consistency 仍以 HEAD 为基准，导致 50 项漂移失败。可选：把 pinned bundle 作为权威字段、HEAD 字段仅作信息（需 PI 批准改判定逻辑），或维持现状并在投稿说明中披露。
2. **9 项 `unknown model_pair` 与 8 项 `no-git`**：需 PI 裁决是否补元数据 / 追认 provenance；v3 的 no-git 已由决策 1 标为初步，不再补。
3. **canonical 稿未编译**：本机无 LaTeX 编译器；真实 PI 需在编译环境编译并复核 overfull boxes（active 签off 的唯一残余条件）。
4. **跨模型独立审稿未补足**：叙事线与研究路线线由主会话替代完成，不等同于独立跨模型审稿；额度恢复后建议补一次真正的 Paper Reviewer A 审阅。
5. **§9 章节级引用全文核验**：仍为非阻塞投递前项。

## 5. 硬约束遵守声明

- 未改 `configs/prereg/**` 任何冻结判据数值或规则。
- 未改 `reports/runs/**` 不可变产物；顶层两份 JSON 的重跑由 PI 决策 7 明确授权。
- 未取平均、未挑 seed、未删除 exploratory 标签；所有 seed 与两套 CI 口径保留。
- 旧裁决文件只加 STATUS 头注，正文未回写。
- agent 未代为投稿、未代签贡献表述。

## 6. arXiv PDF 生成（2026-11-27 补充）

- 本机原无 LaTeX 编译器；以**用户级** winget 安装 MiKTeX 25.12（未改系统级配置），配置 MPM AutoInstall。
- 在 `papers/readkv_v2_arxiv/` 执行完整编译序列 `pdflatex → bibtex → pdflatex ×2`。
- 产物：`papers/readkv_v2_arxiv/main.pdf`，**26 页，648,170 字节**。
- 日志核验：LaTeX Error = 0、undefined citation = 0、undefined reference = 0。
- 排版：修复了 4 处新增长路径的不可断行溢出（overfull hbox 19 → 15）；剩余 15 处均为正文宽表（最大 163.8pt，行 842 等），属既有表格宽度问题，需 PI 决定是否拆表或缩字号；agent 未擅自改表结构。
- PowerShell 返回的 exit code 1 仅源于 MiKTeX「未检查更新」提示被当作 stderr，非编译失败。

**签署：主会话（执行记录）；投稿授权仍归真实 PI。**
