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

"""Confidence scoring calculator for root cause hypotheses."""

from typing import Dict, Any


class ConfidenceCalculator:
    """
    Multi-factor confidence scoring for root cause hypotheses.

    Scoring factors:
    - Evidence strength (40%): Based on quantity and quality of supporting facts
    - Pattern matching (30%): Match against known issue patterns
    - Missing data penalty (20%): Reduction for unknowns and gaps
    - LLM base confidence (10%): Initial confidence from LLM provider

    The final score is normalized to [0.0, 1.0] range.

    Example:
        >>> calc = ConfidenceCalculator()
        >>> hypothesis_data = {
        ...     'supporting_evidence': ['fact1', 'fact2', 'fact3'],
        ...     'missing_data': ['unknown1'],
        ...     'llm_confidence': 0.8
        ... }
        >>> score = calc.calculate(hypothesis_data)
        >>> print(f"Confidence: {score:.2f}")
    """

    # Scoring weights (must sum to 1.0)
    EVIDENCE_WEIGHT = 0.4
    PATTERN_WEIGHT = 0.3
    MISSING_DATA_WEIGHT = 0.2
    LLM_WEIGHT = 0.1

    # Scoring parameters
    MAX_EVIDENCE_COUNT = 5  # Evidence count for perfect score
    MISSING_DATA_PENALTY_PER_ITEM = 0.05  # Penalty per missing data item

    def calculate(self, hypothesis_data: Dict[str, Any]) -> float:
        """
        Calculate confidence score for a hypothesis.

        Args:
            hypothesis_data: Dictionary containing:
                - supporting_evidence: List[str] (evidence items)
                - missing_data: List[str] (unknowns/gaps)
                - llm_confidence: float (LLM's confidence 0.0-1.0)
                - (optional) assumptions: List[str]

        Returns:
            Confidence score between 0.0 and 1.0

        Example:
            >>> calc = ConfidenceCalculator()
            >>> data = {
            ...     'supporting_evidence': ['fact1', 'fact2'],
            ...     'missing_data': [],
            ...     'llm_confidence': 0.7
            ... }
            >>> score = calc.calculate(data)
        """
        score = 0.0

        # 1. Evidence strength (40%)
        evidence_score = self._calculate_evidence_score(hypothesis_data)
        score += evidence_score * self.EVIDENCE_WEIGHT

        # 2. Pattern matching (30%)
        pattern_score = self._match_known_patterns(hypothesis_data)
        score += pattern_score * self.PATTERN_WEIGHT

        # 3. Missing data penalty (20%)
        missing_penalty = self._calculate_missing_data_penalty(hypothesis_data)
        # Apply penalty as reduction (not addition)
        score -= missing_penalty * self.MISSING_DATA_WEIGHT

        # 4. LLM base confidence (10%)
        llm_confidence = hypothesis_data.get('llm_confidence', 0.5)
        if not isinstance(llm_confidence, (int, float)):
            llm_confidence = 0.5
        score += llm_confidence * self.LLM_WEIGHT

        # Normalize to [0.0, 1.0]
        return max(0.0, min(1.0, score))

    def _calculate_evidence_score(self, hypothesis_data: Dict[str, Any]) -> float:
        """
        Calculate evidence strength score.

        Evidence scoring:
        - 0 items: 0.0
        - 1 item: 0.2
        - 2 items: 0.4
        - 3 items: 0.6
        - 4 items: 0.8
        - 5+ items: 1.0

        Args:
            hypothesis_data: Hypothesis data dict

        Returns:
            Evidence score between 0.0 and 1.0
        """
        evidence_list = hypothesis_data.get('supporting_evidence', [])
        if not isinstance(evidence_list, list):
            return 0.0

        evidence_count = len(evidence_list)

        # Scale linearly up to MAX_EVIDENCE_COUNT
        return min(evidence_count / self.MAX_EVIDENCE_COUNT, 1.0)

    def _match_known_patterns(self, hypothesis_data: Dict[str, Any]) -> float:
        """
        Match hypothesis against known issue patterns.

        This is a placeholder for future pattern matching logic.
        Currently returns a base score.

        Future enhancements:
        - Database connection patterns
        - Memory leak patterns
        - Network timeout patterns
        - Authentication failure patterns

        Args:
            hypothesis_data: Hypothesis data dict

        Returns:
            Pattern match score between 0.0 and 1.0
        """
        # Placeholder: return mid-range score
        # In production, this would analyze the hypothesis description
        # and evidence against known patterns
        return 0.5

    def _calculate_missing_data_penalty(self, hypothesis_data: Dict[str, Any]) -> float:
        """
        Calculate penalty for missing data.

        More missing data items = higher penalty (lower confidence)

        Args:
            hypothesis_data: Hypothesis data dict

        Returns:
            Penalty score (0.0 = no penalty, 1.0 = maximum penalty)
        """
        missing_data_list = hypothesis_data.get('missing_data', [])
        if not isinstance(missing_data_list, list):
            return 0.0

        missing_count = len(missing_data_list)

        # Each missing item reduces confidence
        penalty = missing_count * self.MISSING_DATA_PENALTY_PER_ITEM

        # Cap penalty at 1.0
        return min(penalty, 1.0)
