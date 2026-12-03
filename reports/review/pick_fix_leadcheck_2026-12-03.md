# _pick 修复 lab-lead 核对记录（2026-12-03）

> 性质：lab-lead 只读核对工程师修复（`reports/review/pick_fix_report_2026-12-03.md`）。不替科学家或 PI 审核，审核状态仍为“待科学家与 PI 审核”。

## 已核实

1. **代码**：`src/readkv/evaluate/counterfactual.py` 第 196–216 行。`"A" in label and "B" in label` 时恒返回 True；`"A"`、`"B"` 分支与原行为一致（`idx==0` / `idx==1`）；fallback 保持原样。只有 `"A/B"` 路径的代码形式变化，且在 F5 数据上结果相同。
2. **测试文件**：`tests/test_pick_ab_fix.py` 存在。工程师声称 10 个用例通过、`tests/test_v2_counterfactual.py` 16 个通过；**本核对未独立重跑 pytest**（lab-lead 无 shell）。
3. **F5 预测分布**：对 `scores_tidy.jsonl` 检索 `slice_id=F5` 且 `pred_A` 或 `pred_B` 为 "B" 的记录，**0 条**。与工程师报告一致。

## 限制（需要如实披露）

- 上述数据证据只覆盖 **audit3 导出**（55 个 run）。
- 历史已入账 run（P1 clean、anchor、audit_2x2、audit_seq）**没有 pred_A/pred_B 字段**（见 `core_pick_impact_audit_2026-12-03.md` §7）。它们的“修复前后不变”依赖论证：F5 的 g_self=0 ⇒ 两候选 logits 相等 ⇒ `argmax` 取 0 ⇒ 旧代码 `idx==0` 为真，与新代码一致。该论证在逻辑上成立，但**未经这些 run 的数据直接核验**。
- `self_threshold`（1e-3 与 0.1）未改，按授权范围保留，仍是待处理项。

## 结论（lab-lead 层面）

修复的代码形式与声称一致，在 audit3 数据上无行为变化；对历史 run 的“无变化”基于逻辑论证，已在本记录中标明。是否采纳，由科学家与 PI 审核决定。
