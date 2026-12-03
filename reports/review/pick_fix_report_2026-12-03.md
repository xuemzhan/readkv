# _pick 函数修复报告

**日期**: 2026-12-03  
**授权**: PI 授权（docs/audit/pi_reply_2026-12-03.md 第 5 项）  
**科学家裁决**: item 18（标签 "A/B" 语义）

## 1. 问题描述

`src/readkv/evaluate/counterfactual.py` 第 196–203 行 `_pick` 函数存在死分支：

```python
if label.startswith("A") and label.startswith("B"):
    return True  # 死分支：字符串不可能同时以 "A" 和 "B" 开头
```

对于标签 "A/B"（F5 非翻转负控），旧代码逻辑：
- `"A/B".startswith("A")` → True
- `"A/B".startswith("B")` → False
- 死分支条件为 False，跳过
- 进入 fallback：`expected = 0 if label.startswith("A") else 1` → `expected = 0`
- 返回 `idx == 0`

**目标语义**（科学家裁决 item 18）：标签含 A 与 B（即 "A/B"）时，两候选都视为正确，恒返回 True。

## 2. 数据证据（F5 pred 分布）

**数据源**: `reports/data/gpu_experiments/audit3_v1/processed/scores_tidy.jsonl`（只读）

**统计结果**:
- F5 记录总数: **2112**
- `pred_A == "A"` 且 `pred_B == "A"` 的记录: **2112** (100%)
- `pred_A == "B"` 或 `pred_B == "B"` 的记录: **0** (0%)

**结论**: F5 所有记录的 argmax 恒为 0（即 candidate A），因此：
- 旧代码：`expected = 0`, `idx = 0` → `idx == 0` → True
- 新代码：显式返回 True
- **两者结果完全一致，无数字变化**

## 3. 修复内容

### 修改文件
- `src/readkv/evaluate/counterfactual.py` 第 196–216 行

### 修复逻辑
```python
def _pick(logits: Sequence[float], correct: str) -> bool:
    """判断模型是否选出了正确候选。

    - 标签 "A"：argmax 必须为 candidate_a_index（默认 0）。
    - 标签 "B"：argmax 必须为 candidate_b_index（默认 1）。
    - 标签 "A/B"（F5 非翻转负控）：两候选都视为正确，恒返回 True。
      该标签表示两个文档均有效，因此无论 argmax 指向哪个候选，都判定为正确。
    """
    x = np.asarray(logits, dtype=float).reshape(-1)
    idx = int(np.argmax(x))
    label = correct.strip().upper()
    if "A" in label and "B" in label:
        # F5 非翻转负控：candidate A 与 B 均视为正确
        return True
    if label == "A":
        return idx == 0
    if label == "B":
        return idx == 1
    # Fallback：兼容 "A/B" 以外的复合格式，按首字符推断
    expected = 0 if label.startswith("A") else 1
    return idx == expected
```

### 变更要点
1. 用 `"A" in label and "B" in label` 替代死分支，正确识别 "A/B" 标签
2. 显式处理 "A" 和 "B" 标签，逻辑更清晰
3. 保留 fallback 以兼容可能的边缘格式
4. 添加详细 docstring 说明各标签语义

## 4. 测试覆盖

### 新增测试文件
- `tests/test_pick_ab_fix.py`

### 测试用例（10 个，全部通过）
1. `test_label_A_argmax0_returns_true`: 标签 "A"，argmax=0 → True
2. `test_label_A_argmax1_returns_false`: 标签 "A"，argmax=1 → False
3. `test_label_B_argmax1_returns_true`: 标签 "B"，argmax=1 → True
4. `test_label_B_argmax0_returns_false`: 标签 "B"，argmax=0 → False
5. `test_label_AB_always_true_argmax0`: 标签 "A/B"，argmax=0 → True
6. `test_label_AB_always_true_argmax1`: 标签 "A/B"，argmax=1 → True（核心修复点）
7. `test_label_AB_always_true_equal_logits`: 标签 "A/B"，logits 相等 → True
8. `test_label_AB_case_insensitive`: 大小写不敏感
9. `test_label_AB_with_spaces`: 标签带空格 → strip 后正确解析
10. `test_old_and_new_agree_for_F5_pattern`: F5 数据模式下修复前后一致

### 既有测试回归
- `tests/test_v2_counterfactual.py`: **16/16 通过**
- 无回归

## 5. 影响评估

### 已入账数字变化
**否**。依据：
1. F5 所有 2112 条记录的 `pred_A` 与 `pred_B` 均为 "A"（argmax=0）
2. 旧代码对 "A/B" 标签：`expected=0`, `idx=0` → `idx==0` → True
3. 新代码对 "A/B" 标签：显式返回 True
4. 两者在所有 F5 记录上产生相同结果

### 未修改内容
- `self_threshold`（1e-3）：保持原样（PI 确认口径 a：F5 计入全体）
- 分母逻辑：未改动
- `configs/prereg/**`、`reports/runs/**`、`data/**`、`docs/**`：未改动
- `summarize_cf` 与聚合函数：未改动

### 科学结论
**未改变**。修复仅修正死分支的逻辑错误，使代码语义与科学家裁决一致，但所有已入账数字（包括主终点 E_CF、dual_correct、flip_consistency 等）均未发生变化。

## 6. 备注

- `self_threshold` 的 1e-3 与 0.1 口径问题不在本次授权范围，保持原样
- 修复符合 PI 授权边界：仅改 `_pick` 函数及其直接相关注释，新增单测
- 修复前后行为一致性已通过数据证据（2112 条 F5 记录）与单元测试双重验证

## 7. 文件清单

### 修改文件
- `src/readkv/evaluate/counterfactual.py` (第 196–216 行)

### 新增文件
- `tests/test_pick_ab_fix.py` (10 个测试用例)

### 报告文件
- `reports/review/pick_fix_report_2026-12-03.md` (本报告)

---

**工程师**: readkv engineer  
**审核状态**: 待科学家与 PI 审核
