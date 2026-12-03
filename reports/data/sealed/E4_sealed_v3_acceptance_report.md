# E4 密封评测集 `cf_pairs_sealed_v3` — 验收报告 + 数据哈希摘要

- **任务**：为 E4 生成密封评测集（PI D11 授权范围内；方案 `docs/audit/GPU_experiment_plan_audit2.md` §4 E4 + 冻结 prereg **v4.0** `configs/prereg/gpu_followup_v4.0.yaml` `E4_sealed_evaluation.acceptance_gate`，冻结于 2026-12-02 D10+D11，判据未改、只读）。
- **模式**：CPU-only。**不跑 GPU、不做评测、不判分支、不做科学判断。** 无 mock 数据。
- **日期**：2026-12-03

## 1. 生成

**成功。** 精确执行：

```bash
cd /root/readkv && OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 uv run python -m scripts.build_sealed_set \
  --out data/sealed/v3 --structures 24 --pairs-per-structure 10 --seed 2027
```

脚本输出 `{"n_pairs": 240, "n_structures": 24, "all_mandatory_pass": true, ...}`，返回码 0。

产物（**新建目录** `data/sealed/v3/`，不改 `data/` 下任何既有文件、不改 `cf_pairs_v2.1`）：

| 文件 | 说明 |
|---|---|
| `data/sealed/v3/cf_pairs_sealed_v3.jsonl` | 240 条样本（每行一对） |
| `data/sealed/v3/manifest.json` | manifest：每样本 sha256 + 文件 sha256 + 验收自检 + 计数 |
| `data/sealed/v3/acceptance_report.json` | 验收门自检报告 |

**完整性自证**：运行前对 `data/` 全部 29 个既有文件做 sha256 快照；运行后（排除新建 `data/sealed/**`）逐文件 `diff` → **无任何变化**。

## 2. 关键数值

| 字段 | 值 |
|---|---|
| **version_tag** | `cf_pairs_sealed_v3`（name 同） |
| **seed** | `2027` |
| **族数 n_families** | **24**（= n_structures 24；前缀 `X-SEALED-*`，24 个全新句式结构） |
| **pair 总数 n_pairs** | **240**（≥240；每结构 **恰 10** 对 ≥10） |
| slice_id / must_flip | `F1` / `true` |
| split | `test`（仅评测；绝不训练/调参） |
| 新实体池 | names `SN-###`(1–400)、projects `PRJ-###`、dates 2031+、numbers `1000+7k`、roles `XR-*`；400 个候选实体全部 sealed-only |
| **manifest sha256（文件本身）** | **`23fdf2c5eec35aac1072406cd2b3eeb9259e4db0b4a46531929347367600bd53`** |
| 每样本 sha256 | manifest `sample_hashes` 240 条；`sample_id = cf_pairs_sealed_v3\|<hash16>` |

## 3. E4 验收门（6 项，逐项）

来源：prereg v4.0 `E4_sealed_evaluation.acceptance_gate`（§4 E4 数据验收门同文）。脚本自检 `all_mandatory_pass=true`；以下为**独立复算**结果（不只信脚本输出）。

| # | 验收门 | 状态 | 证据 |
|---|---|---|---|
| **1** | 与 v2.1 `S-*`/`U-*` **结构骨架交集为 0**（骨架哈希比对） | **PASS** | `skeleton_intersection_empty=true`，detail `[]`；独立复算：skeleton-hash + base_structure 名交集 `[]`；v2.1 语料 `data/audit_2x2/{fixed,legacy}` + `data/tasks/cf_pairs.jsonl`（含 test，**仅零重叠核验，不用于评测/调参**）1600 条、32 个 base structure；sealed 24 个 `X-SEALED-*`，无 `S-*`/`U-*` |
| **2** | 与 v2.1 **逐字文档 / 查询串 / 候选实体交集为 0** | **PASS** | `verbatim_doc_overlap_empty=true`、`query_overlap_empty=true`、`entity_overlap_empty=true`，detail `[]`；独立复算 `0/0/0`；sealed 400 实体 vs v2.1 320 实体池 `all sealed-only` |
| **3** | **候选互异 + gold 100% 审计** | **PASS** | `candidate_distinctness=true`；`audit_gold` `n_pairs=240, n_problems=0, problems=[], passed=true`；独立复算 0 问题：candidate_A≠candidate_B、非空、correct_A/correct_B∈{A,B}、context_A≠context_B、must_flip→correct 互斥。注：prereg 另要求真实 E4 须做 100% 人工/规则审计（hook `gold_audit_hook`）；本任务只做规则自检，不代替人工审计、不做科学判断 |
| **4** | **每结构 ≥10 对；族数 = 结构数 = 24** | **PASS** | `n_pairs_per_structure_min=10`、`n_pairs_per_structure_ok=true`；每族**恰 10**；`n_structures=24`、`n_structures_ok=true`、`n_families_equals_structures=true`、`n_families=24`、n_pairs=240 |
| **5** | **评测器在公开 practice 集 dry run 通过**（该集不进入结果） | **待 dry run（PENDING）** | hook 留空：`evaluator_dry_run.status="NOT_RUN"`；**需要 GPU + 模型，本任务 CPU-only 不跑**；属后续注册前步骤，不计入结果。prereg 停止规则：E4 未完成注册→不得称 confirmatory |
| **6** | **manifest 记录每条样本 sha256 + 文件 sha256；评测目录只读** | **PASS（manifest 部分）+ 记录（只读由保管者设）** | manifest `sample_hashes` 240 条（**独立复算逐条一致**：sha256(规范化 JSON 去 sample_hash/sample_id)==记录==manifest）；`file_sha256` `cf_pairs_sealed_v3.jsonl`=`14e56b7f…574`（**独立复算一致**）；`readonly_recommended=true`；**脚本明确不设只读位，评测目录只读须由保管者（非项目参与者）设置——本任务仅记录，未 chmod** |

**未运行任何评测**；不判 E4 分支（reproduces/not_reproduced/affine_floor/single_look 均不适用）。

## 4. 注册时要锁定的"数据哈希"

供 PI 誊写注册表（OSF/AsPredicted，**注册之后**才可称 pre-registered/confirmatory；否则 exploratory）：

```
version_tag                    = cf_pairs_sealed_v3
seed                           = 2027
n_structures = n_families      = 24
n_pairs                        = 240   (>=240; 24 x 10)
manifest.json     sha256       = 23fdf2c5eec35aac1072406cd2b3eeb9259e4db0b4a46531929347367600bd53
cf_pairs_sealed_v3.jsonl sha256 = 14e56b7f59f23adb40947b8047ee44f237fd2f9b55e18968066f402967225574
acceptance_report.json sha256  = 63cc893e5c1623e73035584da3a2b92cd8f713a4a65fa8f3b9d2f15251552e4b
per-sample sha256              = manifest.sample_hashes (240 entries; recomputed match)
```

机器可读副本：`reports/data/sealed/E4_sealed_v3_hashes.json`；清单：`reports/data/sealed/E4_sealed_v3_sha256sums.txt`。

## 5. 冻结 prereg 文件哈希（追加项；只读，未改动）

```bash
cd /root/readkv && sha256sum configs/prereg/gpu_followup_v4.0.yaml
# ee99e4ff12b02d4a4d50976c5927063c8f22b7cda4d2c0bb6f8f242ada161b34  configs/prereg/gpu_followup_v4.0.yaml
```

- **`configs/prereg/gpu_followup_v4.0.yaml` SHA-256 = `ee99e4ff12b02d4a4d50976c5927063c8f22b7cda4d2c0bb6f8f242ada161b34`**
- 运行前/运行后两次计算一致；**未修改该文件**；`configs/prereg/**` 全程只读。
- E4 注册填充稿需要锁定该文件哈希。（仓库内已存在的未跟踪 `docs/audit/e4_preregistration_draft.md` **未被读改/写入**；本任务不写 `docs/**`。）

## 6. 写入边界遵守

- **仅新建**：`data/sealed/v3/**`（新目录）、`reports/data/sealed/**`（本报告 + 哈希摘要，只新增）。
- **未改**：`data/` 下任何既有文件（含 `data/audit_2x2/**`、`data/tasks/**`）、`cf_pairs_v2.1`、`configs/prereg/**`、`docs/**`、`scripts/**`、`src/**`、`reports/runs/**`、任何历史产物；脚本 `scripts/**` 与 `src/**` 只读。
- 仓库内其他已存在的未提交改动（`docs/**`、`reports/runs/**` 等，非本任务所为）**未触碰**。

## 7. 异常

**无。** 骨架重叠自检（gate 1）通过（交集为空）；无数据修改；无骨架/实体泄漏；无 mock。唯一"待办"为 **gate 5 evaluator dry run on public practice set（需 GPU/模型，本任务不跑，待 dry run）** 与 **gate 6 评测目录只读（由保管者设，本任务仅记录）**；E4 外部注册由 PI 本人完成。

## 8. 后续（非本任务）

1. 保管者（未参与项目的人）持有密封集，评测前**只公开 manifest 哈希 + 族计数**，不公开样本；设评测目录只读。
2. **Gate 5**：公开 practice 集 evaluator dry run（GPU+模型）。
3. gate 3 真实 100% 人工/规则审计。
4. PI 完成外部注册并锁定**代码 commit + 数据哈希**（含本报告 §4 与 §5 prereg 哈希）。
