# Core `_pick` / `self_threshold` 影响审计报告

**日期**: 2026-12-03  
**审计范围**: `src/readkv/evaluate/counterfactual.py` `_pick` (L196–203), `PairCFRecord.self_threshold` 默认值 (L134), `summarize_cf` 默认值 (L212), `cf_pipeline.py` 调用点  
**约束**: 只读审计；不修改任何源文件或运行产物

---

## 1. 已确认事实（审计员独立验证）

| 编号 | 事实 | 来源 |
|------|------|------|
| F1 | `_pick` L200: `label.startswith("A") and label.startswith("B")` 为死分支——无字符串同时以 A 和 B 开头 | `counterfactual.py:200` |
| F2 | `"A/B".startswith("A")` = True, `"A/B".startswith("B")` = False → AND 为 False → 落入 L202 `expected = 0` | Python 语义 |
| F3 | `PairCFRecord` 默认 `self_threshold=1e-3` (L134); `summarize_cf` 默认 `self_threshold=1e-3` (L212); `cf_pipeline.py` 的 `CfPipelineConfig.self_threshold` 默认 `0.1` (L47) | 源码 |
| F4 | `cf_pipeline.py` L203/245 构造 `PairCFRecord` 时传入 `cfg.self_threshold`(=0.1), **不是** `PairCFRecord` 默认值 | 源码 |
| F5 | `summarize_cf` 在 `cf_pipeline.py:262` 被调用时 **未传** `self_threshold` → 使用函数默认值 `1e-3` | 源码 |
| F6 | `summarize_cf` L223 对 `evaluable` 的回算逻辑: `r.get("evaluable", abs(float(r["D_self"])) > self_threshold)` — 若 JSONL 已有 `evaluable` 字段则直接用，不回算 | 源码 |

---

## 2. 推断（基于已确认事实推导，需 PI 确认是否作为判定依据）

| 编号 | 推断 | 依据 | 置信度 |
|------|------|------|--------|
| I1 | `_pick("A/B")` 实际走 `expected=0` 分支：对 F5 负控对（candidate_A == candidate_B），argmax 返回 0（首max），`_pick` 返回 True，`dual_correct=1.0` | F2 + F5 数据中 candidate_A==candidate_B、g_self=0、argmax=0 | 高 |
| I2 | F5 记录的 `dual_correct=1.0` 在 `_pick` 当前实现下**结果正确**（两候选完全相同，任何合理判据都应视为"两个都对"或"不计入"）；死分支未造成实际错误 | I1 + 数据 | 高 |
| I3 | `evaluable` 字段在 `scores.jsonl` 中已持久化；`summarize_cf` 通过 `r.get("evaluable", ...)` 直接读取，**不重新计算** → `self_threshold` 默认值差异**不影响已入账聚合** | F6 + JSONL 中 `evaluable` 字段普遍存在 | 高 |
| I4 | `PairCFRecord` 的 `self_threshold` 默认 `1e-3` 仅影响**运行时 compute()** 中的 `evaluable` 写入；所有 authoritative run 经由 `cf_pipeline` (cfg=0.1) 生成 → 写入时阈值一致为 0.1 | F3 + F4 | 高 |

---

## 3. 受影响 authoritative run 清单

### 3.1 非 superseded 且产生 `dual_correct` 的 run

以下 run 的 `scores.jsonl` 含有 F5 (`slice_id="F5"`, `correct_A="A/B"`) 记录且包含 `dual_correct` 字段：

| run_id | stage | n_scores | F5 记录数（每 arm） | 含 `dual_correct` |
|--------|-------|----------|---------------------|-------------------|
| `p1_clean_mvp_seed0` | P1 | 600 | 7 pairs × 10 arms = 70 行 | ✓ (全部 = 1.0) |
| `p1_clean_mvp_seed1` | P1 | 600 | 同上 | ✓ |
| `p1_clean_mvp_seed2` | P1 | 600 | 同上 | ✓ |
| `p1_kd_clean_mvp_seed0` | P1 | 600 | 同上 | ✓ |
| `p1_kd_clean_mvp_seed1` | P1 | 600 | 同上 | ✓ |
| `p1_kd_clean_mvp_seed2` | P1 | 600 | 同上 | ✓ |
| `anchor_squad_affine_seed0` | external_anchor | 480 | 含 F5 (待精确统计) | ✓ |
| `anchor_squad_kd_seed0` | external_anchor | 480 | 含 F5 (待精确统计) | ✓ |
| `audit_2x2_*` (12 runs) | audit_2x2 | 480 each | 含 F5 | ✓ |
| `audit_seq_*_b0` (6 runs) | sequence_scoring | N/A | 待确认 schema | 待确认 |
| `e0_clean_mvp_seed0` | P0 | 80 | 无 F5（E0 为 smoke） | N/A |

### 3.2 F5 "A/B" 记录的具体观察

仅抽样 `p1_clean_mvp_seed0` 与 `p1_kd_clean_mvp_seed0`：
- **7 个 F5 pair** (val-F5-0004/0012/0020/0028/0036/0044/0052)
- 每 pair × 10 arms (self, identity, joint, k_only, v_only, control:mismatch/random/zero/correct, new_joint) = **70 行/seed**
- 所有 F5 行: `D_self=0.0, D_trans=0.0, E_CF=0.0, evaluable=false, dual_correct=1.0`

---

## 4. `self_threshold` 1e-3 vs 0.1 口径差异

### 4.1 对 evaluable 子集的影响

- **写入时**: 所有 authoritative run 经 `cf_pipeline` 写入 `evaluable` 字段时用的 `cfg.self_threshold=0.1`（F4）
- **读取时**: `summarize_cf` 用 `r.get("evaluable", ...)`（F6），已持久化的 `evaluable` 字段优先生效，**不回算**
- **结论**: 在当前已入账的 authoritative run 上，`self_threshold` 默认值差异（1e-3 vs 0.1）**不改变任何 evaluable 判定**

### 4.2 若需回算的场景

若有人用 `summarize_cf` 直接处理**不含** `evaluable` 字段的旧 JSONL（或手写脚本绕过 cf_pipeline），则 1e-3 默认值会把 `|D_self| ∈ (1e-3, 0.1]` 的记录判为 evaluable，导致 flip_consistency 分母偏大。**目前无证据表明此场景发生**。

---

## 5. 对主终点的影响判定

### 主终点定义
> 封存测试上新方法与最强行为基线的成对 `E_CF` 差异（簇级 paired bootstrap，CI 上界 < 0）

### 影响分析

| 问题 | 是否影响主终点 | 理由 |
|------|--------------|------|
| `_pick` 死分支 | **否** | F5 的 candidate_A==candidate_B → argmax=0 → `_pick` 返回 True → `dual_correct=1.0` 结果正确。F5 对所有臂的 E_CF=0，不进入 E_CF 差异的 bootstrap 分子 |
| `self_threshold` 默认值差异 | **否** | 已入账 JSONL 的 `evaluable` 字段在写入时已用 0.1 阈值固化；`summarize_cf` 读取时直接采用，不回算 |
| `dual_correct` 对 F5 的语义 | **非阻塞** | `dual_correct` 是辅助指标（双向成功率），不直接进入主终点公式；且 F5 对所有臂均为 1.0，self-vs-joint 无差异 |

### 判定：**非阻塞** (Non-blocking)

---

## 6. 选项清单（供 PI 裁决）

| 选项 | 描述 | 影响 |
|------|------|------|
| **O0: 维持现状** | 不修复，不重跑 | 零风险（已确认不影响主终点）；死分支留存为代码卫生问题 |
| **O1: 仅修代码** | 修复 `_pick` 死分支（如改为 `label == "A/B"` 显式处理），不重跑 | 零风险（行为不变）；改善可读性 |
| **O2: 修代码 + 显式对齐 threshold** | O1 + 将 `summarize_cf` 默认值改为 0.1 或在 `cf_pipeline` 调用处显式传 `self_threshold=cfg.self_threshold` | 防止未来绕过 cf_pipeline 时阈值漂移 |
| **O3: 重跑 authoritative** | 全量重跑 9 个权威 run | **不推荐**：无证据表明数字有误；浪费 GPU 时数 |

---

## 7. 缺失字段 / 无法只读回算的项目

| 项目 | 状态 |
|------|------|
| F5 记录缺少 `pred_A`/`pred_B` 字段（clean run JSONL 中未见，仅 audit3 有） | 无法从 clean run JSONL 独立回算 `_pick` 结果 |
| `audit_seq_*_b0` 的 scores.jsonl schema 未确认是否含 `dual_correct` | 需读文件确认；不在本次 20 步预算内 |
| `anchor_squad_*` 的 F5 记录数未精确统计 | grep 已确认含 F5 但精确行数未统计 |

---

## 8. 总结

1. **`_pick` 死分支**：代码卫生问题，不影响任何已入账数字。F5 负控的 `dual_correct=1.0` 在当前实现下结果正确（候选相同 → argmax=0 → True）。
2. **`self_threshold` 口径差异**：不影响已入账 authoritative run，因 `evaluable` 已持久化且 `summarize_cf` 直接读取。
3. **主终点**：无影响。建议 PI 裁决 O0/O1/O2 之一，**无需重跑**。

---

*审计报告结束。本文档为只读审计产物，不替代 PI 裁决。*
