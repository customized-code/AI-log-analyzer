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

"""Contract tests for output formatters."""

import pytest
from datetime import datetime
from typing import List
from src.log_analyzer.output.contracts import OutputFormatter
from src.log_analyzer.core.types import Hypothesis, ConfidenceScore, LogEntry, LogLevel


@pytest.mark.unit
@pytest.mark.contract
class TestOutputFormatterContract:
    """Contract tests ensuring all formatters implement required interface"""

    @pytest.fixture
    def sample_analysis(self):
        """Sample analysis text"""
        return "Analysis: Multiple database connection failures detected between 10:30 and 10:32."

    @pytest.fixture
    def sample_hypotheses(self):
        """Sample hypotheses for testing"""
        return [
            Hypothesis(
                description="Database connection timeout due to network issues",
                confidence=ConfidenceScore(value=0.85, reasoning="Strong evidence"),
                supporting_evidence=[
                    "Multiple connection timeout errors",
                    "All errors occurred within 2-minute window"
                ],
                missing_data=["Network topology"],
                assumptions=["Database was operational"],
                validation_steps=[]
            ),
            Hypothesis(
                description="Database server resource exhaustion",
                confidence=ConfidenceScore(value=0.65, reasoning="Moderate evidence"),
                supporting_evidence=["Connection timeouts indicate server not responding"],
                missing_data=["Database server CPU/memory metrics"],
                assumptions=["Database server has resource limits"],
                validation_steps=[]
            )
        ]

    @pytest.fixture
    def sample_log_entries(self):
        """Sample log entries for testing"""
        return [
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 30),
                level=LogLevel.ERROR,
                source="/var/log/app.log",
                message="Database connection failed"
            ),
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 31),
                level=LogLevel.ERROR,
                source="/var/log/app.log",
                message="Connection timeout"
            )
        ]

    @pytest.fixture
    def mock_formatter(self, sample_analysis, sample_hypotheses, sample_log_entries):
        """Create a minimal mock formatter for contract testing"""
        from src.log_analyzer.output.contracts import OutputFormatter

        class MockFormatter(OutputFormatter):
            def format(
                self,
                analysis: str,
                hypotheses: List[Hypothesis],
                log_entries: List[LogEntry]
            ) -> str:
                return f"Mock output: {len(hypotheses)} hypotheses"

        return MockFormatter()

    def test_output_formatter_is_abstract(self):
        """Contract: OutputFormatter must be abstract base class"""
        from src.log_analyzer.output.contracts import OutputFormatter
        import abc

        assert issubclass(OutputFormatter, abc.ABC)

    def test_output_formatter_has_format_method(self):
        """Contract: OutputFormatter must define format method"""
        from src.log_analyzer.output.contracts import OutputFormatter

        assert hasattr(OutputFormatter, 'format')
        assert 'format' in OutputFormatter.__abstractmethods__

    def test_format_returns_string(self, mock_formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Contract: format() must return string"""
        result = mock_formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        assert isinstance(result, str)

    def test_format_accepts_required_parameters(self, mock_formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Contract: format() must accept analysis, hypotheses, log_entries"""
        # Should not raise
        result = mock_formatter.format(
            analysis=sample_analysis,
            hypotheses=sample_hypotheses,
            log_entries=sample_log_entries
        )

        assert isinstance(result, str)

    def test_format_handles_empty_hypotheses(self, mock_formatter, sample_analysis, sample_log_entries):
        """Contract: format() must handle empty hypotheses list"""
        result = mock_formatter.format(sample_analysis, [], sample_log_entries)

        assert isinstance(result, str)

    def test_format_handles_empty_log_entries(self, mock_formatter, sample_analysis, sample_hypotheses):
        """Contract: format() must handle empty log entries list"""
        result = mock_formatter.format(sample_analysis, sample_hypotheses, [])

        assert isinstance(result, str)

    def test_format_handles_empty_analysis(self, mock_formatter, sample_hypotheses, sample_log_entries):
        """Contract: format() must handle empty analysis text"""
        result = mock_formatter.format("", sample_hypotheses, sample_log_entries)

        assert isinstance(result, str)

    def test_cannot_instantiate_abstract_formatter(self):
        """Contract: Cannot instantiate OutputFormatter directly"""
        from src.log_analyzer.output.contracts import OutputFormatter

        with pytest.raises(TypeError):
            OutputFormatter()

    def test_formatter_subclass_must_implement_format(self):
        """Contract: Subclass must implement format method"""
        from src.log_analyzer.output.contracts import OutputFormatter

        # Incomplete subclass (missing format implementation)
        class IncompleteFormatter(OutputFormatter):
            pass

        with pytest.raises(TypeError):
            IncompleteFormatter()

    def test_format_signature_matches_contract(self, mock_formatter):
        """Contract: format method signature must match specification"""
        import inspect

        sig = inspect.signature(mock_formatter.format)
        params = list(sig.parameters.keys())

        # Should have self, analysis, hypotheses, log_entries
        assert 'analysis' in params
        assert 'hypotheses' in params
        assert 'log_entries' in params
