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

"""Contract tests for LLM provider interface compliance."""

import pytest
from abc import ABC
from typing import List, Dict, Any
from src.log_analyzer.core.types import LogEntry, LogLevel
from datetime import datetime


@pytest.mark.contract
class TestLLMProviderContract:
    """
    Contract tests to ensure all LLM providers implement required interface.

    These tests verify that any class claiming to be an LLMProvider:
    - Implements all required methods
    - Returns correct types
    - Handles errors appropriately
    """

    def test_llm_provider_is_abstract(self):
        """Contract: LLMProvider must be an abstract base class"""
        from src.log_analyzer.llm.contracts import LLMProvider

        assert issubclass(LLMProvider, ABC)

        # Should not be instantiable directly
        with pytest.raises(TypeError):
            LLMProvider()

    def test_llm_provider_has_required_methods(self):
        """Contract: LLMProvider must define required abstract methods"""
        from src.log_analyzer.llm.contracts import LLMProvider

        # Check abstract methods exist
        abstract_methods = LLMProvider.__abstractmethods__

        assert 'analyze_logs' in abstract_methods
        assert 'generate_hypotheses' in abstract_methods
        assert 'health_check' in abstract_methods

    def test_analyze_logs_signature(self):
        """Contract: analyze_logs must accept log_entries and prompt"""
        from src.log_analyzer.llm.contracts import LLMProvider
        import inspect

        sig = inspect.signature(LLMProvider.analyze_logs)
        params = list(sig.parameters.keys())

        assert 'log_entries' in params
        assert 'prompt' in params

    def test_generate_hypotheses_signature(self):
        """Contract: generate_hypotheses must accept analysis and count"""
        from src.log_analyzer.llm.contracts import LLMProvider
        import inspect

        sig = inspect.signature(LLMProvider.generate_hypotheses)
        params = list(sig.parameters.keys())

        assert 'analysis' in params
        assert 'count' in params

    def test_health_check_signature(self):
        """Contract: health_check must exist and return boolean"""
        from src.log_analyzer.llm.contracts import LLMProvider
        import inspect

        sig = inspect.signature(LLMProvider.health_check)
        # Should have minimal parameters (just self)
        params = [p for p in sig.parameters.keys() if p != 'self']
        assert len(params) == 0


@pytest.mark.contract
class TestLLMProviderImplementation:
    """
    Contract tests for concrete LLM provider implementations.

    These tests use a mock provider to verify the contract behavior.
    """

    @pytest.fixture
    def mock_provider(self):
        """Create a minimal mock LLM provider for contract testing"""
        from src.log_analyzer.llm.contracts import LLMProvider

        class MockLLMProvider(LLMProvider):
            def analyze_logs(self, log_entries: List[LogEntry], prompt: str) -> str:
                return "Mock analysis result"

            def generate_hypotheses(self, analysis: str, count: int = 3) -> List[Dict[str, Any]]:
                return [
                    {
                        'description': f'Hypothesis {i}',
                        'confidence': 0.8,
                        'supporting_evidence': ['evidence1'],
                        'missing_data': [],
                        'assumptions': []
                    }
                    for i in range(count)
                ]

            def health_check(self) -> bool:
                return True

        return MockLLMProvider()

    @pytest.fixture
    def sample_log_entries(self):
        """Sample log entries for testing"""
        return [
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 30),
                level=LogLevel.ERROR,
                source="app",
                message="Connection timeout to database"
            ),
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 31),
                level=LogLevel.WARNING,
                source="app",
                message="Retrying connection"
            )
        ]

    def test_analyze_logs_returns_string(self, mock_provider, sample_log_entries):
        """Contract: analyze_logs must return a string"""
        result = mock_provider.analyze_logs(sample_log_entries, "Analyze these logs")

        assert isinstance(result, str)
        assert len(result) > 0

    def test_analyze_logs_with_empty_logs(self, mock_provider):
        """Contract: analyze_logs should handle empty log list"""
        result = mock_provider.analyze_logs([], "Analyze these logs")

        assert isinstance(result, str)

    def test_generate_hypotheses_returns_list(self, mock_provider):
        """Contract: generate_hypotheses must return a list"""
        result = mock_provider.generate_hypotheses("Test analysis", count=3)

        assert isinstance(result, list)
        assert len(result) > 0

    def test_generate_hypotheses_respects_count(self, mock_provider):
        """Contract: generate_hypotheses should respect count parameter"""
        result = mock_provider.generate_hypotheses("Test analysis", count=5)

        assert len(result) == 5

    def test_generate_hypotheses_structure(self, mock_provider):
        """Contract: Each hypothesis must have required fields"""
        result = mock_provider.generate_hypotheses("Test analysis", count=1)

        assert len(result) >= 1
        hypothesis = result[0]

        # Required fields
        assert 'description' in hypothesis
        assert 'confidence' in hypothesis
        assert 'supporting_evidence' in hypothesis

        # Field types
        assert isinstance(hypothesis['description'], str)
        assert isinstance(hypothesis['confidence'], (int, float))
        assert isinstance(hypothesis['supporting_evidence'], list)

    def test_hypothesis_optional_fields(self, mock_provider):
        """Contract: Hypotheses may have optional fields"""
        result = mock_provider.generate_hypotheses("Test analysis", count=1)

        hypothesis = result[0]

        # Optional fields (should exist but can be empty)
        if 'missing_data' in hypothesis:
            assert isinstance(hypothesis['missing_data'], list)

        if 'assumptions' in hypothesis:
            assert isinstance(hypothesis['assumptions'], list)

        if 'validation_steps' in hypothesis:
            assert isinstance(hypothesis['validation_steps'], list)

    def test_health_check_returns_boolean(self, mock_provider):
        """Contract: health_check must return a boolean"""
        result = mock_provider.health_check()

        assert isinstance(result, bool)

    def test_provider_can_be_reused(self, mock_provider, sample_log_entries):
        """Contract: Provider should be reusable for multiple calls"""
        # First call
        result1 = mock_provider.analyze_logs(sample_log_entries, "First analysis")
        assert isinstance(result1, str)

        # Second call
        result2 = mock_provider.analyze_logs(sample_log_entries, "Second analysis")
        assert isinstance(result2, str)

        # Should work multiple times
        assert True
