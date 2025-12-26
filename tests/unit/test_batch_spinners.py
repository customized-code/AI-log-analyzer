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
TDD RED PHASE: Tests for spinner integration in BatchProcessor.

These tests verify that spinners are shown during long-running operations:
1. Loading configuration from YAML
2. Building settings and loading model config
3. LLM provider health check
4. Reading log sources
5. Analyzing logs with LLM
6. Generating hypotheses

Following TDD RED-GREEN-REFACTOR:
- RED: These tests will FAIL initially because spinners are not yet implemented
- GREEN: Implement minimal code to make tests pass
- REFACTOR: Improve code quality while keeping tests green
"""

import pytest
from unittest.mock import patch, MagicMock, Mock
from pathlib import Path


@pytest.mark.unit
class TestBatchProcessorSpinners:
    """
    RED TESTS: Verify spinners are shown during BatchProcessor operations.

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
    def minimal_batch_config(self, tmp_path):
        """Create minimal batch configuration file."""
        config_file = tmp_path / "batch.yaml"
        config_file.write_text("""
llm:
  provider: openai
  api_key: test-key
  model: gpt-4

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")
        return str(config_file)

    def test_spinner_shown_during_load_config(self, minimal_batch_config):
        """
        RED TEST: Should show spinner while loading configuration.

        Expected spinner message: "Loading configuration..."
        """
        from src.log_analyzer.cli.batch import BatchProcessor

        # Mock spinner to verify it's called
        with patch('src.log_analyzer.cli.batch.spinner') as mock_spinner:
            # Configure mock to behave like context manager
            mock_context = MagicMock()
            mock_spinner.return_value = mock_context
            mock_context.__enter__ = MagicMock(return_value=None)
            mock_context.__exit__ = MagicMock(return_value=None)

            processor = BatchProcessor(minimal_batch_config)

            # Verify spinner was called during config loading
            assert mock_spinner.call_count >= 1

            # Check that one call mentions loading configuration
            # Extract the first positional argument from each call
            call_messages = [call_args[0] for call_args, _ in mock_spinner.call_args_list]
            assert any("config" in msg.lower() and "load" in msg.lower()
                      for msg in call_messages)

    def test_spinner_shown_during_build_settings(self, tmp_path):
        """
        RED TEST: Should show spinner while building settings/loading model config.

        Expected spinner message: "Loading model configuration..."
        """
        from src.log_analyzer.cli.batch import BatchProcessor

        # Create config WITHOUT model - this triggers spinner
        config_file = tmp_path / "batch_no_model.yaml"
        config_file.write_text("""
llm:
  provider: openai
  api_key: test-key

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        with patch('src.log_analyzer.cli.batch.spinner') as mock_spinner:
            mock_context = MagicMock()
            mock_spinner.return_value = mock_context
            mock_context.__enter__ = MagicMock(return_value=None)
            mock_context.__exit__ = MagicMock(return_value=None)

            processor = BatchProcessor(str(config_file))

            # Reset mock to count only _build_settings calls
            mock_spinner.reset_mock()

            processor._build_settings()

            # Verify spinner was called for loading model configuration
            call_messages = [call_args[0] for call_args, _ in mock_spinner.call_args_list]
            assert any("model" in msg.lower() and "config" in msg.lower()
                      for msg in call_messages)

    def test_spinner_shown_during_provider_health_check(self, minimal_batch_config, mock_llm_provider):
        """
        RED TEST: Should show spinner during LLM provider health check.

        Expected spinner message: "Connecting to LLM provider..."
        """
        from src.log_analyzer.cli.batch import BatchProcessor

        processor = BatchProcessor(minimal_batch_config)

        # Mock LLMProviderFactory and spinner
        with patch('src.log_analyzer.cli.batch.LLMProviderFactory') as mock_factory, \
             patch('src.log_analyzer.cli.batch.spinner') as mock_spinner, \
             patch('src.log_analyzer.cli.batch.HypothesisEngine'), \
             patch('src.log_analyzer.cli.batch.LogSourceFactory'):

            mock_factory.create.return_value = mock_llm_provider
            mock_spinner.return_value.__enter__ = MagicMock()
            mock_spinner.return_value.__exit__ = MagicMock()

            processor.process()

            # Verify spinner was called for provider health check
            call_messages = [call_args[0] for call_args, _ in mock_spinner.call_args_list]
            assert any("connect" in msg.lower() or "provider" in msg.lower()
                      for msg in call_messages)

    def test_spinner_shown_during_read_log_source(self, minimal_batch_config, mock_llm_provider):
        """
        RED TEST: Should show spinner while reading log sources.

        Expected spinner message: "Reading logs from test-logs..."
        """
        from src.log_analyzer.cli.batch import BatchProcessor
        from src.log_analyzer.core.types import LogEntry, LogLevel
        from datetime import datetime

        processor = BatchProcessor(minimal_batch_config)

        # Mock log source
        mock_log_source = Mock()
        mock_log_source.read.return_value = [
            LogEntry(
                timestamp=datetime.now(),
                level=LogLevel.ERROR,
                source="test",
                message="Test error"
            )
        ]
        mock_log_source.close.return_value = None

        with patch('src.log_analyzer.cli.batch.LLMProviderFactory') as mock_factory, \
             patch('src.log_analyzer.cli.batch.LogSourceFactory') as mock_source_factory, \
             patch('src.log_analyzer.cli.batch.HypothesisEngine') as mock_engine, \
             patch('src.log_analyzer.cli.batch.spinner') as mock_spinner:

            mock_factory.create.return_value = mock_llm_provider
            mock_source_factory.create.return_value = mock_log_source
            mock_engine.return_value.generate.return_value = []

            mock_spinner.return_value.__enter__ = MagicMock()
            mock_spinner.return_value.__exit__ = MagicMock()

            processor.process()

            # Verify spinner was called for reading logs
            call_messages = [call_args[0] for call_args, _ in mock_spinner.call_args_list]
            assert any("read" in msg.lower() and "log" in msg.lower()
                      for msg in call_messages)

    def test_spinner_shown_during_analyze_logs(self, minimal_batch_config, mock_llm_provider):
        """
        RED TEST: Should show spinner during log analysis.

        Expected spinner message: "Analyzing logs..."
        """
        from src.log_analyzer.cli.batch import BatchProcessor
        from src.log_analyzer.core.types import LogEntry, LogLevel
        from datetime import datetime

        processor = BatchProcessor(minimal_batch_config)

        # Mock log source
        mock_log_source = Mock()
        mock_log_source.read.return_value = [
            LogEntry(
                timestamp=datetime.now(),
                level=LogLevel.ERROR,
                source="test",
                message="Test error"
            )
        ]
        mock_log_source.close.return_value = None

        with patch('src.log_analyzer.cli.batch.LLMProviderFactory') as mock_factory, \
             patch('src.log_analyzer.cli.batch.LogSourceFactory') as mock_source_factory, \
             patch('src.log_analyzer.cli.batch.HypothesisEngine') as mock_engine, \
             patch('src.log_analyzer.cli.batch.spinner') as mock_spinner:

            mock_factory.create.return_value = mock_llm_provider
            mock_source_factory.create.return_value = mock_log_source
            mock_engine.return_value.generate.return_value = []

            mock_spinner.return_value.__enter__ = MagicMock()
            mock_spinner.return_value.__exit__ = MagicMock()

            processor.process()

            # Verify spinner was called for analyzing
            call_messages = [call_args[0] for call_args, _ in mock_spinner.call_args_list]
            assert any("analyz" in msg.lower() for msg in call_messages)

    def test_spinner_shown_during_generate_hypotheses(self, minimal_batch_config, mock_llm_provider):
        """
        RED TEST: Should show spinner during hypothesis generation.

        Expected spinner message: "Generating hypotheses..."
        """
        from src.log_analyzer.cli.batch import BatchProcessor
        from src.log_analyzer.core.types import LogEntry, LogLevel
        from datetime import datetime

        processor = BatchProcessor(minimal_batch_config)

        # Mock log source
        mock_log_source = Mock()
        mock_log_source.read.return_value = [
            LogEntry(
                timestamp=datetime.now(),
                level=LogLevel.ERROR,
                source="test",
                message="Test error"
            )
        ]
        mock_log_source.close.return_value = None

        with patch('src.log_analyzer.cli.batch.LLMProviderFactory') as mock_factory, \
             patch('src.log_analyzer.cli.batch.LogSourceFactory') as mock_source_factory, \
             patch('src.log_analyzer.cli.batch.HypothesisEngine') as mock_engine, \
             patch('src.log_analyzer.cli.batch.spinner') as mock_spinner:

            mock_factory.create.return_value = mock_llm_provider
            mock_source_factory.create.return_value = mock_log_source
            mock_engine.return_value.generate.return_value = []

            mock_spinner.return_value.__enter__ = MagicMock()
            mock_spinner.return_value.__exit__ = MagicMock()

            processor.process()

            # Verify spinner was called for hypothesis generation
            call_messages = [call_args[0] for call_args, _ in mock_spinner.call_args_list]
            assert any("hypothes" in msg.lower() or "generat" in msg.lower()
                      for msg in call_messages)

    def test_spinner_shows_source_name_when_reading(self, tmp_path, mock_llm_provider):
        """
        RED TEST: Spinner message should include source name when reading.

        Expected: "Reading logs from app-logs..."
        """
        from src.log_analyzer.cli.batch import BatchProcessor
        from src.log_analyzer.core.types import LogEntry, LogLevel
        from datetime import datetime

        # Create config with named source
        config_file = tmp_path / "batch.yaml"
        config_file.write_text("""
llm:
  provider: openai
  api_key: test-key

logs:
  sources:
    - name: app-logs
      path: /var/log/app.log
""")

        processor = BatchProcessor(str(config_file))

        # Mock log source
        mock_log_source = Mock()
        mock_log_source.read.return_value = [
            LogEntry(
                timestamp=datetime.now(),
                level=LogLevel.ERROR,
                source="test",
                message="Test error"
            )
        ]
        mock_log_source.close.return_value = None

        with patch('src.log_analyzer.cli.batch.LLMProviderFactory') as mock_factory, \
             patch('src.log_analyzer.cli.batch.LogSourceFactory') as mock_source_factory, \
             patch('src.log_analyzer.cli.batch.HypothesisEngine') as mock_engine, \
             patch('src.log_analyzer.cli.batch.spinner') as mock_spinner:

            mock_factory.create.return_value = mock_llm_provider
            mock_source_factory.create.return_value = mock_log_source
            mock_engine.return_value.generate.return_value = []

            mock_spinner.return_value.__enter__ = MagicMock()
            mock_spinner.return_value.__exit__ = MagicMock()

            processor.process()

            # Verify spinner message includes source name
            call_messages = [call_args[0] for call_args, _ in mock_spinner.call_args_list]
            assert any("app-logs" in msg for msg in call_messages)

    def test_spinner_disabled_when_not_tty(self, minimal_batch_config, mock_llm_provider):
        """
        RED TEST: Spinner should be disabled when stdout is not a TTY.

        This ensures spinners don't interfere with redirected output.
        """
        from src.log_analyzer.cli.batch import BatchProcessor
        from src.log_analyzer.core.types import LogEntry, LogLevel
        from datetime import datetime

        processor = BatchProcessor(minimal_batch_config)

        # Mock log source
        mock_log_source = Mock()
        mock_log_source.read.return_value = [
            LogEntry(
                timestamp=datetime.now(),
                level=LogLevel.ERROR,
                source="test",
                message="Test error"
            )
        ]
        mock_log_source.close.return_value = None

        # Mock sys.stderr.isatty() to return False
        with patch('src.log_analyzer.cli.batch.LLMProviderFactory') as mock_factory, \
             patch('src.log_analyzer.cli.batch.LogSourceFactory') as mock_source_factory, \
             patch('src.log_analyzer.cli.batch.HypothesisEngine') as mock_engine, \
             patch('src.log_analyzer.cli.batch.spinner') as mock_spinner, \
             patch('sys.stderr.isatty', return_value=False):

            mock_factory.create.return_value = mock_llm_provider
            mock_source_factory.create.return_value = mock_log_source
            mock_engine.return_value.generate.return_value = []

            mock_spinner.return_value.__enter__ = MagicMock()
            mock_spinner.return_value.__exit__ = MagicMock()

            processor.process()

            # Verify spinners were called with enabled=False
            for call_args, call_kwargs in mock_spinner.call_args_list:
                if 'enabled' in call_kwargs:
                    assert call_kwargs['enabled'] is False
