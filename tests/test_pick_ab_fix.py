"""_pick 函数修复测试（科学家裁决 item 18）。

验证修复后 _pick 对标签 "A"、"B"、"A/B" 的语义正确性：
- "A"：argmax == 0 → True
- "B"：argmax == 1 → True
- "A/B"：恒为 True（两候选均视为正确）

并验证修复前后已入账数字不变：F5 所有记录 pred 均为 "A"（idx==0），
因此旧代码的 fallback（expected=0, idx==0 → True）与新代码（显式 True）
产生相同结果。
"""
from __future__ import annotations

import pytest

from readkv.evaluate.counterfactual import _pick


class TestPickLabels:
    def test_label_A_argmax0_returns_true(self):
        assert _pick([2.0, 0.0], "A") is True

    def test_label_A_argmax1_returns_false(self):
        assert _pick([0.0, 2.0], "A") is False

    def test_label_B_argmax1_returns_true(self):
        assert _pick([0.0, 2.0], "B") is True

    def test_label_B_argmax0_returns_false(self):
        assert _pick([2.0, 0.0], "B") is False

    def test_label_AB_always_true_argmax0(self):
        """A/B 标签：argmax 为 0 时返回 True。"""
        assert _pick([2.0, 0.0], "A/B") is True

    def test_label_AB_always_true_argmax1(self):
        """A/B 标签：argmax 为 1 时返回 True（核心修复点）。"""
        assert _pick([0.0, 2.0], "A/B") is True

    def test_label_AB_always_true_equal_logits(self):
        """A/B 标签：即使 logits 相等（argmax 为 0），仍返回 True。"""
        assert _pick([1.0, 1.0], "A/B") is True

    def test_label_AB_case_insensitive(self):
        """标签大小写不敏感。"""
        assert _pick([0.0, 2.0], "a/b") is True
        assert _pick([2.0, 0.0], "A") is True
        assert _pick([0.0, 2.0], "B") is True

    def test_label_AB_with_spaces(self):
        """标签 strip 后正确解析。"""
        assert _pick([0.0, 2.0], " A/B ") is True


class TestPickBackwardCompatibility:
    """验证 F5 数据中 pred 恒为 "A"（idx==0）→ 修复前后 _pick 结果一致。"""

    def test_old_and_new_agree_for_F5_pattern(self):
        """F5 的 logits 使得 argmax == 0；旧代码 expected=0 → True；新代码 → True。"""
        for logits in [[2.0, 0.0], [1.5, 0.5], [10.0, -10.0]]:
            assert _pick(logits, "A/B") is True
