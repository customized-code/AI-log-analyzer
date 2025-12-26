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

"""Hypothesis generation engine for root cause analysis."""

from typing import List, Dict, Any, Optional
from ..llm.contracts import LLMProvider
from ..core.types import Hypothesis, ConfidenceScore, ValidationStep
from ..core.exceptions import AnalysisError


class HypothesisEngine:
    """
    Generate ranked root cause hypotheses from log analysis.

    Uses an LLM provider to generate hypotheses with confidence scores,
    supporting evidence, missing data, assumptions, and validation steps.

    Example:
        >>> engine = HypothesisEngine(llm_provider=openai_provider)
        >>> hypotheses = engine.generate(analysis_text, count=3)
        >>> for h in hypotheses:
        ...     print(f"{h.description}: {h.confidence.value}")
    """

    def __init__(self, llm_provider: LLMProvider):
        """
        Initialize hypothesis engine.

        Args:
            llm_provider: LLM provider for hypothesis generation
        """
        self.llm_provider = llm_provider

    def generate(
        self,
        analysis_text: str,
        count: int = 3,
        confidence_threshold: float = 0.0
    ) -> List[Hypothesis]:
        """
        Generate ranked hypotheses from analysis text.

        Args:
            analysis_text: Log analysis text from LLM
            count: Number of hypotheses to generate (default: 3)
            confidence_threshold: Minimum confidence to include (default: 0.0)

        Returns:
            List of Hypothesis objects sorted by confidence (descending)

        Raises:
            AnalysisError: If analysis text is empty or LLM fails

        Example:
            >>> hypotheses = engine.generate(analysis, count=5, confidence_threshold=0.6)
            >>> high_confidence = [h for h in hypotheses if h.confidence.value > 0.8]
        """
        # Validate input
        if not analysis_text or not analysis_text.strip():
            raise AnalysisError("Analysis text cannot be empty")

        try:
            # Call LLM to generate hypotheses
            raw_hypotheses = self.llm_provider.generate_hypotheses(
                analysis_text, count=count
            )

            # Parse raw dictionaries to Hypothesis objects
            hypotheses = []
            for raw_hyp in raw_hypotheses:
                try:
                    hypothesis = self._parse_hypothesis(raw_hyp)

                    # Filter by confidence threshold
                    if hypothesis.confidence.value >= confidence_threshold:
                        hypotheses.append(hypothesis)
                except Exception as e:
                    # Skip malformed hypotheses but continue processing
                    continue

            # Sort by confidence (descending)
            hypotheses.sort(key=lambda h: h.confidence.value, reverse=True)

            return hypotheses

        except Exception as e:
            raise AnalysisError(f"Failed to generate hypotheses: {str(e)}")

    def _parse_hypothesis(self, raw_data: Dict[str, Any]) -> Hypothesis:
        """
        Parse raw hypothesis dictionary to Hypothesis object.

        Args:
            raw_data: Raw hypothesis data from LLM

        Returns:
            Hypothesis object

        Raises:
            ValueError: If required fields are missing or invalid
        """
        # Required fields
        description = raw_data.get('description', '')
        if not description:
            raise ValueError("Hypothesis description is required")

        # Parse confidence score
        confidence_value = raw_data.get('confidence', 0.5)
        if not isinstance(confidence_value, (int, float)):
            confidence_value = 0.5

        confidence = ConfidenceScore(
            value=float(confidence_value),
            reasoning=raw_data.get('confidence_reasoning', '')
        )

        # Optional fields with defaults
        supporting_evidence = raw_data.get('supporting_evidence', [])
        if not isinstance(supporting_evidence, list):
            supporting_evidence = []

        missing_data = raw_data.get('missing_data', [])
        if not isinstance(missing_data, list):
            missing_data = []

        assumptions = raw_data.get('assumptions', [])
        if not isinstance(assumptions, list):
            assumptions = []

        # Parse validation steps
        validation_steps = []
        raw_steps = raw_data.get('validation_steps', [])
        if isinstance(raw_steps, list):
            for step_data in raw_steps:
                if isinstance(step_data, dict):
                    validation_steps.append(ValidationStep(
                        command=step_data.get('command', ''),
                        purpose=step_data.get('purpose', ''),
                        expected_output=step_data.get('expected_output')
                    ))

        return Hypothesis(
            description=description,
            confidence=confidence,
            supporting_evidence=supporting_evidence,
            missing_data=missing_data,
            assumptions=assumptions,
            validation_steps=validation_steps
        )
