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

"""Unit tests for hypothesis engine."""

import pytest
from unittest.mock import Mock, MagicMock
from src.log_analyzer.analysis.hypothesis import HypothesisEngine
from src.log_analyzer.core.types import Hypothesis, ConfidenceScore
from src.log_analyzer.core.exceptions import AnalysisError


@pytest.mark.unit
class TestHypothesisEngine:
    """Test hypothesis generation engine"""

    @pytest.fixture
    def mock_llm_provider(self):
        """Mock LLM provider for testing"""
        provider = Mock()
        provider.generate_hypotheses.return_value = [
            {
                'description': 'Database connection timeout due to network issues',
                'confidence': 0.85,
                'supporting_evidence': [
                    'Multiple connection timeout errors',
                    'All errors occurred within 2-minute window',
                    'Previous successful connections before 10:30 AM'
                ],
                'missing_data': [
                    'Network topology between services',
                    'Firewall rule changes'
                ],
                'assumptions': [
                    'Database was operational during incident',
                    'No infrastructure changes occurred'
                ],
                'validation_steps': [
                    {
                        'command': 'ping db-server.example.com',
                        'purpose': 'Verify network connectivity',
                        'expected_output': 'Response time < 50ms'
                    }
                ]
            },
            {
                'description': 'Database server resource exhaustion',
                'confidence': 0.65,
                'supporting_evidence': [
                    'Connection timeouts indicate server not responding',
                    'Timing suggests sudden onset'
                ],
                'missing_data': [
                    'Database server CPU/memory metrics',
                    'Active connection count'
                ],
                'assumptions': [
                    'Database server has resource limits'
                ],
                'validation_steps': [
                    {
                        'command': 'top',
                        'purpose': 'Check resource usage on database server'
                    }
                ]
            }
        ]
        return provider

    @pytest.fixture
    def hypothesis_engine(self, mock_llm_provider):
        """Create hypothesis engine with mock LLM"""
        return HypothesisEngine(llm_provider=mock_llm_provider)

    def test_initialization(self, mock_llm_provider):
        """Test hypothesis engine initialization"""
        engine = HypothesisEngine(llm_provider=mock_llm_provider)

        assert engine is not None
        assert engine.llm_provider == mock_llm_provider

    def test_generate_with_default_count(self, hypothesis_engine, mock_llm_provider):
        """Test generate returns hypotheses with default count"""
        analysis_text = "Analysis: Multiple database connection failures detected"

        hypotheses = hypothesis_engine.generate(analysis_text)

        # Should call LLM provider with default count
        mock_llm_provider.generate_hypotheses.assert_called_once_with(
            analysis_text, count=3
        )

        # Should return list of Hypothesis objects
        assert isinstance(hypotheses, list)
        assert len(hypotheses) == 2
        assert all(isinstance(h, Hypothesis) for h in hypotheses)

    def test_generate_with_custom_count(self, hypothesis_engine, mock_llm_provider):
        """Test generate respects custom hypothesis count"""
        analysis_text = "Analysis: System performance degradation"

        hypotheses = hypothesis_engine.generate(analysis_text, count=5)

        # Should call LLM with custom count
        mock_llm_provider.generate_hypotheses.assert_called_once_with(
            analysis_text, count=5
        )

    def test_generate_parses_to_hypothesis_objects(self, hypothesis_engine):
        """Test generate converts LLM response to Hypothesis objects"""
        analysis_text = "Analysis: Database errors"

        hypotheses = hypothesis_engine.generate(analysis_text)

        # First hypothesis should be properly parsed
        h1 = hypotheses[0]
        assert h1.description == 'Database connection timeout due to network issues'
        assert isinstance(h1.confidence, ConfidenceScore)
        assert h1.confidence.value == 0.85
        assert len(h1.supporting_evidence) == 3
        assert len(h1.missing_data) == 2
        assert len(h1.assumptions) == 2
        assert len(h1.validation_steps) == 1

    def test_generate_sorts_by_confidence_descending(self, hypothesis_engine):
        """Test hypotheses are sorted by confidence (highest first)"""
        analysis_text = "Analysis: System failure"

        hypotheses = hypothesis_engine.generate(analysis_text)

        # Should be sorted by confidence descending
        assert hypotheses[0].confidence.value == 0.85
        assert hypotheses[1].confidence.value == 0.65
        assert hypotheses[0].confidence.value >= hypotheses[1].confidence.value

    def test_generate_with_empty_analysis(self, hypothesis_engine):
        """Test error handling for empty analysis text"""
        with pytest.raises(AnalysisError):
            hypothesis_engine.generate("")

    def test_generate_with_llm_error(self, mock_llm_provider):
        """Test error handling when LLM fails"""
        mock_llm_provider.generate_hypotheses.side_effect = Exception("LLM API error")
        engine = HypothesisEngine(llm_provider=mock_llm_provider)

        with pytest.raises(AnalysisError):
            engine.generate("Analysis text")

    def test_generate_with_malformed_llm_response(self, mock_llm_provider):
        """Test handling of malformed LLM response"""
        # LLM returns malformed data (missing required fields)
        mock_llm_provider.generate_hypotheses.return_value = [
            {
                'description': 'Test hypothesis',
                # Missing confidence, evidence, etc.
            }
        ]
        engine = HypothesisEngine(llm_provider=mock_llm_provider)

        # Should handle gracefully - either skip or use defaults
        hypotheses = engine.generate("Analysis text")

        # Should either return empty list or hypothesis with defaults
        assert isinstance(hypotheses, list)

    def test_generate_filters_low_confidence(self, mock_llm_provider):
        """Test optional filtering of low confidence hypotheses"""
        mock_llm_provider.generate_hypotheses.return_value = [
            {
                'description': 'High confidence hypothesis',
                'confidence': 0.85,
                'supporting_evidence': ['evidence'],
                'missing_data': [],
                'assumptions': [],
                'validation_steps': []
            },
            {
                'description': 'Low confidence hypothesis',
                'confidence': 0.15,
                'supporting_evidence': [],
                'missing_data': ['lots of missing data'],
                'assumptions': [],
                'validation_steps': []
            }
        ]
        engine = HypothesisEngine(llm_provider=mock_llm_provider)

        # Generate with confidence threshold
        hypotheses = engine.generate("Analysis", confidence_threshold=0.5)

        # Should filter out low confidence hypotheses
        assert len(hypotheses) == 1
        assert hypotheses[0].confidence.value == 0.85

    def test_generate_returns_empty_for_no_hypotheses(self, mock_llm_provider):
        """Test handling when LLM returns no hypotheses"""
        mock_llm_provider.generate_hypotheses.return_value = []
        engine = HypothesisEngine(llm_provider=mock_llm_provider)

        hypotheses = engine.generate("Analysis text")

        assert hypotheses == []
