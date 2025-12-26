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

"""
TDD RED PHASE: Tests for batch error handling and continue-on-error behavior.

These tests verify that batch processing:
1. Continues processing remaining sources when one fails
2. Collects and reports all failures at the end
3. Returns partial results for successful sources
4. Provides clear error messages with source names

Following TDD RED-GREEN-REFACTOR:
- RED: These tests will FAIL initially because error handling is not yet implemented
- GREEN: Implement minimal code to make tests pass
- REFACTOR: Improve code quality while keeping tests green
"""

import pytest
from unittest.mock import patch, MagicMock, Mock
from pathlib import Path


@pytest.mark.unit
class TestBatchProcessorErrorHandling:
    """
    RED TESTS: Verify batch processor continues on errors and reports failures.

    These tests will FAIL initially. After GREEN phase, all tests should PASS.
    """

    @pytest.fixture
    def mock_llm_provider(self):
        """Mock LLM provider for testing."""
        provider = Mock()
        provider.health_check.return_value = True
        provider.analyze_logs.return_value = "Mock analysis"
        provider.generate_hypotheses.return_value = []
        return provider

    @pytest.fixture
    def multi_source_config(self, tmp_path):
        """Create batch configuration with multiple sources."""
        config_file = tmp_path / "batch.yaml"
        config_file.write_text("""
llm:
  provider: openai
  api_key: test-key
  model: gpt-4

logs:
  sources:
    - name: source-1
      path: /var/log/test1.log
    - name: source-2
      path: /var/log/test2.log
    - name: source-3
      path: /var/log/test3.log
""")
        return str(config_file)

    def test_continues_processing_when_log_source_fails(self, multi_source_config, mock_llm_provider):
        """
        RED TEST: Should continue processing remaining sources when one fails.

        Scenario: source-2 fails, but source-1 and source-3 succeed.
        Expected: Process source-1, skip source-2, process source-3, report failure.
        """
        from src.log_analyzer.cli.batch import BatchProcessor
        from src.log_analyzer.core.types import LogEntry, LogLevel
        from src.log_analyzer.core.exceptions import LogSourceError
        from datetime import datetime

        processor = BatchProcessor(multi_source_config)

        # Mock log sources: source-2 will fail
        def mock_factory_create(path, filters=None):
            mock_source = Mock()
            mock_source.close.return_value = None

            if "test2.log" in path:
                # This source fails
                mock_source.read.side_effect = LogSourceError("File not found: test2.log")
            else:
                # Other sources succeed
                mock_source.read.return_value = [
                    LogEntry(
                        timestamp=datetime.now(),
                        level=LogLevel.ERROR,
                        source="test",
                        message="Test error"
                    )
                ]
            return mock_source

        with patch('src.log_analyzer.cli.batch.LLMProviderFactory') as mock_llm_factory, \
             patch('src.log_analyzer.cli.batch.LogSourceFactory') as mock_source_factory, \
             patch('src.log_analyzer.cli.batch.HypothesisEngine') as mock_engine, \
             patch('src.log_analyzer.cli.batch.spinner'):

            mock_llm_factory.create.return_value = mock_llm_provider
            mock_source_factory.create.side_effect = mock_factory_create
            mock_engine.return_value.generate.return_value = []

            analysis, hypotheses, log_entries, failures = processor.process()

            # Verify processing continued: should have 2 successful analyses (source-1, source-3)
            assert "source-1" in analysis or "source-3" in analysis
            # Verify failure was recorded
            assert len(failures) == 1
            assert failures[0]['source_name'] == 'source-2'
            assert 'test2.log' in failures[0]['error']

    def test_reports_multiple_failures(self, multi_source_config, mock_llm_provider):
        """
        RED TEST: Should collect and report multiple failures.

        Scenario: source-1 and source-3 fail, source-2 succeeds.
        Expected: Process source-2, report 2 failures.
        """
        from src.log_analyzer.cli.batch import BatchProcessor
        from src.log_analyzer.core.types import LogEntry, LogLevel
        from src.log_analyzer.core.exceptions import LogSourceError
        from datetime import datetime

        processor = BatchProcessor(multi_source_config)

        def mock_factory_create(path, filters=None):
            mock_source = Mock()
            mock_source.close.return_value = None

            if "test2.log" in path:
                # Only source-2 succeeds
                mock_source.read.return_value = [
                    LogEntry(
                        timestamp=datetime.now(),
                        level=LogLevel.ERROR,
                        source="test",
                        message="Test error"
                    )
                ]
            else:
                # Other sources fail
                mock_source.read.side_effect = LogSourceError(f"Failed to read {path}")
            return mock_source

        with patch('src.log_analyzer.cli.batch.LLMProviderFactory') as mock_llm_factory, \
             patch('src.log_analyzer.cli.batch.LogSourceFactory') as mock_source_factory, \
             patch('src.log_analyzer.cli.batch.HypothesisEngine') as mock_engine, \
             patch('src.log_analyzer.cli.batch.spinner'):

            mock_llm_factory.create.return_value = mock_llm_provider
            mock_source_factory.create.side_effect = mock_factory_create
            mock_engine.return_value.generate.return_value = []

            analysis, hypotheses, log_entries, failures = processor.process()

            # Verify 2 failures recorded
            assert len(failures) == 2
            assert any(f['source_name'] == 'source-1' for f in failures)
            assert any(f['source_name'] == 'source-3' for f in failures)

    def test_continues_when_llm_analysis_fails(self, multi_source_config, mock_llm_provider):
        """
        RED TEST: Should continue when LLM analysis fails for one source.

        Scenario: LLM analysis fails for source-2, but reading succeeds.
        Expected: Process all sources, report analysis failure for source-2.
        """
        from src.log_analyzer.cli.batch import BatchProcessor
        from src.log_analyzer.core.types import LogEntry, LogLevel
        from src.log_analyzer.core.exceptions import LLMProviderError
        from datetime import datetime

        processor = BatchProcessor(multi_source_config)

        mock_source = Mock()
        mock_source.read.return_value = [
            LogEntry(
                timestamp=datetime.now(),
                level=LogLevel.ERROR,
                source="test",
                message="Test error"
            )
        ]
        mock_source.close.return_value = None

        # LLM provider that fails on source-2
        call_count = 0

        def mock_analyze_logs(entries, prompt):
            nonlocal call_count
            call_count += 1
            if call_count == 2:  # Fail on second call (source-2)
                raise LLMProviderError("API rate limit exceeded")
            return "Mock analysis"

        mock_llm_provider.analyze_logs.side_effect = mock_analyze_logs

        with patch('src.log_analyzer.cli.batch.LLMProviderFactory') as mock_llm_factory, \
             patch('src.log_analyzer.cli.batch.LogSourceFactory') as mock_source_factory, \
             patch('src.log_analyzer.cli.batch.HypothesisEngine') as mock_engine, \
             patch('src.log_analyzer.cli.batch.spinner'):

            mock_llm_factory.create.return_value = mock_llm_provider
            mock_source_factory.create.return_value = mock_source
            mock_engine.return_value.generate.return_value = []

            analysis, hypotheses, log_entries, failures = processor.process()

            # Verify failure recorded for source-2
            assert len(failures) == 1
            assert failures[0]['source_name'] == 'source-2'
            assert 'rate limit' in failures[0]['error'].lower()

    def test_continues_when_hypothesis_generation_fails(self, multi_source_config, mock_llm_provider):
        """
        RED TEST: Should continue when hypothesis generation fails.

        Scenario: Hypothesis generation fails for source-2.
        Expected: Process all sources, report hypothesis failure.
        """
        from src.log_analyzer.cli.batch import BatchProcessor
        from src.log_analyzer.core.types import LogEntry, LogLevel
        from src.log_analyzer.core.exceptions import AnalysisError
        from datetime import datetime

        processor = BatchProcessor(multi_source_config)

        mock_source = Mock()
        mock_source.read.return_value = [
            LogEntry(
                timestamp=datetime.now(),
                level=LogLevel.ERROR,
                source="test",
                message="Test error"
            )
        ]
        mock_source.close.return_value = None

        # Hypothesis engine that fails on second call
        call_count = 0

        def mock_generate(analysis, count, confidence_threshold):
            nonlocal call_count
            call_count += 1
            if call_count == 2:
                raise AnalysisError("Hypothesis generation failed")
            return []

        with patch('src.log_analyzer.cli.batch.LLMProviderFactory') as mock_llm_factory, \
             patch('src.log_analyzer.cli.batch.LogSourceFactory') as mock_source_factory, \
             patch('src.log_analyzer.cli.batch.HypothesisEngine') as mock_engine, \
             patch('src.log_analyzer.cli.batch.spinner'):

            mock_llm_factory.create.return_value = mock_llm_provider
            mock_source_factory.create.return_value = mock_source
            mock_engine.return_value.generate.side_effect = mock_generate

            analysis, hypotheses, log_entries, failures = processor.process()

            # Verify failure recorded
            assert len(failures) == 1
            assert failures[0]['source_name'] == 'source-2'
            assert 'hypothesis' in failures[0]['error'].lower()

    def test_failure_includes_step_information(self, multi_source_config, mock_llm_provider):
        """
        RED TEST: Failure records should include step where failure occurred.

        Expected failure structure:
        {
            'source_name': 'source-2',
            'step': 'reading_logs',  # or 'analyzing_logs', 'generating_hypotheses'
            'error': 'Error message'
        }
        """
        from src.log_analyzer.cli.batch import BatchProcessor
        from src.log_analyzer.core.exceptions import LogSourceError
        from src.log_analyzer.core.types import LogEntry, LogLevel
        from datetime import datetime

        processor = BatchProcessor(multi_source_config)

        def mock_factory_create(path, filters=None):
            mock_source = Mock()
            mock_source.close.return_value = None
            if "test2.log" in path:
                # Only source-2 fails with timeout
                mock_source.read.side_effect = LogSourceError("Connection timeout")
            else:
                # Other sources return empty (not a failure)
                mock_source.read.return_value = []
            return mock_source

        with patch('src.log_analyzer.cli.batch.LLMProviderFactory') as mock_llm_factory, \
             patch('src.log_analyzer.cli.batch.LogSourceFactory') as mock_source_factory, \
             patch('src.log_analyzer.cli.batch.HypothesisEngine'), \
             patch('src.log_analyzer.cli.batch.spinner'):

            mock_llm_factory.create.return_value = mock_llm_provider
            mock_source_factory.create.side_effect = mock_factory_create

            analysis, hypotheses, log_entries, failures = processor.process()

            # Verify failure includes step information
            assert len(failures) == 1
            assert 'step' in failures[0]
            assert failures[0]['step'] == 'reading_logs'
            assert failures[0]['source_name'] == 'source-2'
            assert 'timeout' in failures[0]['error'].lower()

    def test_empty_log_entries_not_treated_as_failure(self, multi_source_config, mock_llm_provider):
        """
        RED TEST: Empty log sources should not be treated as failures.

        Scenario: source-2 returns empty list (no matching logs).
        Expected: No failure recorded, just skip to next source.
        """
        from src.log_analyzer.cli.batch import BatchProcessor
        from src.log_analyzer.core.types import LogEntry, LogLevel
        from datetime import datetime

        processor = BatchProcessor(multi_source_config)

        def mock_factory_create(path, filters=None):
            mock_source = Mock()
            mock_source.close.return_value = None

            if "test2.log" in path:
                # Empty results (no matching logs)
                mock_source.read.return_value = []
            else:
                mock_source.read.return_value = [
                    LogEntry(
                        timestamp=datetime.now(),
                        level=LogLevel.ERROR,
                        source="test",
                        message="Test error"
                    )
                ]
            return mock_source

        with patch('src.log_analyzer.cli.batch.LLMProviderFactory') as mock_llm_factory, \
             patch('src.log_analyzer.cli.batch.LogSourceFactory') as mock_source_factory, \
             patch('src.log_analyzer.cli.batch.HypothesisEngine') as mock_engine, \
             patch('src.log_analyzer.cli.batch.spinner'):

            mock_llm_factory.create.return_value = mock_llm_provider
            mock_source_factory.create.side_effect = mock_factory_create
            mock_engine.return_value.generate.return_value = []

            analysis, hypotheses, log_entries, failures = processor.process()

            # Verify no failure for empty results
            assert len(failures) == 0

    def test_process_returns_failure_list(self, multi_source_config, mock_llm_provider):
        """
        RED TEST: process() method should return 4-tuple with failures.

        Current signature: (analysis, hypotheses, log_entries)
        New signature: (analysis, hypotheses, log_entries, failures)
        """
        from src.log_analyzer.cli.batch import BatchProcessor

        processor = BatchProcessor(multi_source_config)

        mock_source = Mock()
        mock_source.read.return_value = []
        mock_source.close.return_value = None

        with patch('src.log_analyzer.cli.batch.LLMProviderFactory') as mock_llm_factory, \
             patch('src.log_analyzer.cli.batch.LogSourceFactory') as mock_source_factory, \
             patch('src.log_analyzer.cli.batch.HypothesisEngine') as mock_engine, \
             patch('src.log_analyzer.cli.batch.spinner'):

            mock_llm_factory.create.return_value = mock_llm_provider
            mock_source_factory.create.return_value = mock_source
            mock_engine.return_value.generate.return_value = []

            result = processor.process()

            # Verify returns 4-tuple
            assert isinstance(result, tuple)
            assert len(result) == 4
            analysis, hypotheses, log_entries, failures = result
            assert isinstance(failures, list)

    def test_process_and_output_includes_failures_in_output(self, multi_source_config, mock_llm_provider):
        """
        RED TEST: process_and_output() should include failures in formatted output.

        Expected: Output formatters receive failures and include them in output.
        """
        from src.log_analyzer.cli.batch import BatchProcessor
        from src.log_analyzer.core.exceptions import LogSourceError

        processor = BatchProcessor(multi_source_config)

        def mock_factory_create(path, filters=None):
            mock_source = Mock()
            mock_source.close.return_value = None
            if "test2.log" in path:
                mock_source.read.side_effect = LogSourceError("Failed")
            else:
                mock_source.read.return_value = []
            return mock_source

        with patch('src.log_analyzer.cli.batch.LLMProviderFactory') as mock_llm_factory, \
             patch('src.log_analyzer.cli.batch.LogSourceFactory') as mock_source_factory, \
             patch('src.log_analyzer.cli.batch.HypothesisEngine') as mock_engine, \
             patch('src.log_analyzer.cli.batch.FormatterFactory') as mock_formatter_factory, \
             patch('src.log_analyzer.cli.batch.spinner'):

            mock_llm_factory.create.return_value = mock_llm_provider
            mock_source_factory.create.side_effect = mock_factory_create
            mock_engine.return_value.generate.return_value = []

            mock_formatter = Mock()
            mock_formatter.format.return_value = "Formatted output"
            mock_formatter_factory.create.return_value = mock_formatter

            exit_code = processor.process_and_output()

            # Verify formatter.format was called with failures
            assert mock_formatter.format.called
            call_args = mock_formatter.format.call_args
            # Should be called with (analysis, hypotheses, log_entries, failures)
            assert len(call_args[0]) == 4
            failures = call_args[0][3]
            assert isinstance(failures, list)
            assert len(failures) == 1

    def test_all_sources_fail_still_succeeds(self, multi_source_config, mock_llm_provider):
        """
        RED TEST: Should return success even if all sources fail.

        Expected: Exit code 0, failures list populated.
        Rationale: Batch job completed (even if all sources failed).
        """
        from src.log_analyzer.cli.batch import BatchProcessor
        from src.log_analyzer.core.exceptions import LogSourceError

        processor = BatchProcessor(multi_source_config)

        def mock_factory_create(path, filters=None):
            mock_source = Mock()
            mock_source.close.return_value = None
            mock_source.read.side_effect = LogSourceError("All sources fail")
            return mock_source

        with patch('src.log_analyzer.cli.batch.LLMProviderFactory') as mock_llm_factory, \
             patch('src.log_analyzer.cli.batch.LogSourceFactory') as mock_source_factory, \
             patch('src.log_analyzer.cli.batch.HypothesisEngine'), \
             patch('src.log_analyzer.cli.batch.FormatterFactory') as mock_formatter_factory, \
             patch('src.log_analyzer.cli.batch.spinner'):

            mock_llm_factory.create.return_value = mock_llm_provider
            mock_source_factory.create.side_effect = mock_factory_create

            mock_formatter = Mock()
            mock_formatter.format.return_value = "Formatted output"
            mock_formatter_factory.create.return_value = mock_formatter

            exit_code = processor.process_and_output()

            # Verify exit code is 0 (success)
            assert exit_code == 0
            # Verify all 3 failures recorded
            failures = mock_formatter.format.call_args[0][3]
            assert len(failures) == 3
