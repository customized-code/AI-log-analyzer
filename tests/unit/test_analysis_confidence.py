# Copyright 2025 Roy Kim - Customized Code
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Unit tests for confidence calculator."""

import pytest
from src.log_analyzer.analysis.confidence import ConfidenceCalculator


@pytest.mark.unit
class TestConfidenceCalculator:
    """Test confidence scoring for hypotheses"""

    @pytest.fixture
    def calculator(self):
        """Create confidence calculator instance"""
        return ConfidenceCalculator()

    def test_initialization(self):
        """Test calculator initialization"""
        calc = ConfidenceCalculator()

        assert calc is not None
        # Verify scoring weights are defined
        assert calc.EVIDENCE_WEIGHT == 0.4
        assert calc.PATTERN_WEIGHT == 0.3
        assert calc.MISSING_DATA_WEIGHT == 0.2
        assert calc.LLM_WEIGHT == 0.1

    def test_calculate_with_strong_evidence(self, calculator):
        """High evidence count should increase confidence"""
        hypothesis_data = {
            'supporting_evidence': ['fact1', 'fact2', 'fact3', 'fact4', 'fact5'],
            'missing_data': [],
            'assumptions': [],
            'llm_confidence': 0.8
        }

        score = calculator.calculate(hypothesis_data)

        # With 5 pieces of evidence (0.4) + pattern (0.15) + LLM (0.08) = 0.63
        assert score > 0.6
        assert 0.0 <= score <= 1.0

    def test_calculate_with_weak_evidence(self, calculator):
        """Low evidence count should decrease confidence"""
        hypothesis_data = {
            'supporting_evidence': ['fact1'],
            'missing_data': [],
            'assumptions': [],
            'llm_confidence': 0.5
        }

        score = calculator.calculate(hypothesis_data)

        # With only 1 piece of evidence
        assert score < 0.6
        assert 0.0 <= score <= 1.0

    def test_calculate_with_missing_data_penalty(self, calculator):
        """Missing data should decrease confidence"""
        hypothesis_with_missing = {
            'supporting_evidence': ['fact1', 'fact2', 'fact3'],
            'missing_data': ['unknown1', 'unknown2', 'unknown3'],
            'assumptions': [],
            'llm_confidence': 0.8
        }

        hypothesis_without_missing = {
            'supporting_evidence': ['fact1', 'fact2', 'fact3'],
            'missing_data': [],
            'assumptions': [],
            'llm_confidence': 0.8
        }

        score_with_missing = calculator.calculate(hypothesis_with_missing)
        score_without_missing = calculator.calculate(hypothesis_without_missing)

        # Missing data should lower the score
        assert score_with_missing < score_without_missing

    def test_calculate_evidence_weight_40_percent(self, calculator):
        """Evidence should contribute 40% to final score"""
        # Perfect evidence score (5+ items = 1.0 * 0.4 = 0.4)
        hypothesis_data = {
            'supporting_evidence': ['e1', 'e2', 'e3', 'e4', 'e5'],
            'missing_data': [],
            'assumptions': [],
            'llm_confidence': 0.0  # Set to 0 to isolate evidence contribution
        }

        score = calculator.calculate(hypothesis_data)

        # Evidence (0.4) + Pattern (0.15 = 0.5*0.3) + LLM (0.0) = 0.55
        assert 0.5 <= score <= 0.6

    def test_calculate_llm_weight_10_percent(self, calculator):
        """LLM confidence should contribute 10% to final score"""
        hypothesis_high_llm = {
            'supporting_evidence': [],
            'missing_data': [],
            'assumptions': [],
            'llm_confidence': 1.0
        }

        hypothesis_low_llm = {
            'supporting_evidence': [],
            'missing_data': [],
            'assumptions': [],
            'llm_confidence': 0.0
        }

        score_high = calculator.calculate(hypothesis_high_llm)
        score_low = calculator.calculate(hypothesis_low_llm)

        # Difference should be approximately 0.1 (10%)
        assert abs(score_high - score_low - 0.1) < 0.05

    def test_calculate_returns_valid_range(self, calculator):
        """Score should always be between 0.0 and 1.0"""
        # Extreme case: lots of evidence, high LLM confidence
        hypothesis_high = {
            'supporting_evidence': ['e1', 'e2', 'e3', 'e4', 'e5', 'e6', 'e7'],
            'missing_data': [],
            'assumptions': [],
            'llm_confidence': 1.0
        }

        # Extreme case: no evidence, lots of missing data, low LLM
        hypothesis_low = {
            'supporting_evidence': [],
            'missing_data': ['m1', 'm2', 'm3', 'm4', 'm5'],
            'assumptions': [],
            'llm_confidence': 0.0
        }

        score_high = calculator.calculate(hypothesis_high)
        score_low = calculator.calculate(hypothesis_low)

        # Should be clamped to [0.0, 1.0]
        assert 0.0 <= score_high <= 1.0
        assert 0.0 <= score_low <= 1.0

    def test_calculate_with_empty_hypothesis(self, calculator):
        """Empty hypothesis should have low confidence"""
        hypothesis_data = {
            'supporting_evidence': [],
            'missing_data': [],
            'assumptions': [],
            'llm_confidence': 0.0
        }

        score = calculator.calculate(hypothesis_data)

        # Base pattern score (0.5 * 0.3 = 0.15)
        assert 0.0 <= score <= 0.3

    def test_calculate_with_missing_fields(self, calculator):
        """Should handle missing fields gracefully"""
        # Hypothesis with some fields missing
        hypothesis_data = {
            'supporting_evidence': ['fact1', 'fact2']
            # missing_data, llm_confidence not provided
        }

        score = calculator.calculate(hypothesis_data)

        # Should use defaults and not crash
        assert 0.0 <= score <= 1.0

    def test_calculate_evidence_scaling(self, calculator):
        """Evidence scoring should scale properly up to 5 items"""
        # 1 evidence item
        hyp1 = {
            'supporting_evidence': ['e1'],
            'missing_data': [],
            'llm_confidence': 0.5
        }

        # 3 evidence items
        hyp3 = {
            'supporting_evidence': ['e1', 'e2', 'e3'],
            'missing_data': [],
            'llm_confidence': 0.5
        }

        # 5+ evidence items (should max out)
        hyp5 = {
            'supporting_evidence': ['e1', 'e2', 'e3', 'e4', 'e5'],
            'missing_data': [],
            'llm_confidence': 0.5
        }

        score1 = calculator.calculate(hyp1)
        score3 = calculator.calculate(hyp3)
        score5 = calculator.calculate(hyp5)

        # More evidence should increase score
        assert score1 < score3 < score5

    def test_calculate_missing_data_penalty_scales(self, calculator):
        """Missing data penalty should increase with more missing items"""
        base_hypothesis = {
            'supporting_evidence': ['e1', 'e2', 'e3'],
            'llm_confidence': 0.8
        }

        hyp_missing_1 = {**base_hypothesis, 'missing_data': ['m1']}
        hyp_missing_3 = {**base_hypothesis, 'missing_data': ['m1', 'm2', 'm3']}
        hyp_missing_5 = {**base_hypothesis, 'missing_data': ['m1', 'm2', 'm3', 'm4', 'm5']}

        score1 = calculator.calculate(hyp_missing_1)
        score3 = calculator.calculate(hyp_missing_3)
        score5 = calculator.calculate(hyp_missing_5)

        # More missing data should decrease score
        assert score1 > score3 > score5
