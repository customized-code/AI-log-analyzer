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

"""Tests for BatchProcessor with filter integration."""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch


class TestBatchProcessorWithFilters:
    """Test suite for BatchProcessor with filter integration."""

    def test_batch_processor_with_regex_filter_config(self, tmp_path):
        """BatchProcessor should support regex filters in YAML config."""
        from src.log_analyzer.cli.batch import BatchProcessor

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text(
            "2025-01-15 10:00:00 ERROR Connection failed\n"
            "2025-01-15 10:01:00 INFO Retrying\n"
            "2025-01-15 10:02:00 ERROR Timeout\n"
        )

        # Create config with regex filter
        config_file = tmp_path / "config.yaml"
        config_file.write_text(f"""
llm:
  provider: openai
  api_key: test-key
  model: gpt-4

logs:
  sources:
    - name: test-logs
      path: {str(log_file)}
      filters:
        - type: regex
          include_patterns:
            - ERROR

analysis:
  hypothesis_count: 3
  max_log_lines: 1000

output:
  format: text
""")

        # Mock LLM provider
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create') as mock_create:
            mock_llm = Mock()
            mock_llm.health_check.return_value = True
            mock_llm.analyze_logs.return_value = "Test analysis"
            mock_llm.generate_hypotheses.return_value = []  # Return empty list for dict parsing
            mock_create.return_value = mock_llm

            # Process batch
            processor = BatchProcessor(str(config_file))
            analysis, hypotheses, log_entries = processor.process()

            # Should only get ERROR lines (2 entries)
            assert len(log_entries) == 2
            from src.log_analyzer.core.types import LogLevel
            assert all(entry.level == LogLevel.ERROR for entry in log_entries)

    def test_batch_processor_with_command_filter_config(self, tmp_path):
        """BatchProcessor should support command filters for SSH sources."""
        from src.log_analyzer.cli.batch import BatchProcessor

        # Create config with command filter
        config_file = tmp_path / "config.yaml"
        config_file.write_text("""
llm:
  provider: openai
  api_key: test-key
  model: gpt-4

logs:
  sources:
    - name: remote-logs
      path: ssh://user@host/var/log/test.log
      filters:
        - type: command
          command: grep ERROR

analysis:
  hypothesis_count: 3

output:
  format: text
""")

        # Create processor (should load config without errors)
        processor = BatchProcessor(str(config_file))

        # Verify config loaded successfully
        sources = processor._get_log_sources()
        assert len(sources) == 1
        assert 'filters' in sources[0]
        assert sources[0]['filters'][0]['type'] == 'command'

    def test_batch_processor_with_timestamp_filter_config(self, tmp_path):
        """BatchProcessor should support timestamp filters."""
        from src.log_analyzer.cli.batch import BatchProcessor

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text(
            "2025-01-15 10:00:00 ERROR Connection failed\n"
            "2025-01-15 10:30:00 INFO Retrying\n"
            "2025-01-15 11:00:00 ERROR Timeout\n"
        )

        # Create config with timestamp filter
        config_file = tmp_path / "config.yaml"
        config_file.write_text(f"""
llm:
  provider: openai
  api_key: test-key

logs:
  sources:
    - name: test-logs
      path: {str(log_file)}
      filters:
        - type: timestamp
          start_time: "2025-01-15 10:15:00"
          end_time: "2025-01-15 11:15:00"
          format: "%Y-%m-%d %H:%M:%S"

analysis:
  max_log_lines: 1000
""")

        # Mock LLM provider
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create') as mock_create:
            mock_llm = Mock()
            mock_llm.health_check.return_value = True
            mock_llm.analyze_logs.return_value = "Test analysis"
            mock_llm.generate_hypotheses.return_value = []
            mock_create.return_value = mock_llm

            # Process batch
            processor = BatchProcessor(str(config_file))
            analysis, hypotheses, log_entries = processor.process()

            # Should only get 2 entries in time range
            assert len(log_entries) == 2

    def test_batch_processor_with_line_range_filter_config(self, tmp_path):
        """BatchProcessor should support line range filters."""
        from src.log_analyzer.cli.batch import BatchProcessor

        # Create test log file with 10 lines
        log_file = tmp_path / "test.log"
        lines = [f"2025-01-15 10:0{i}:00 ERROR Error {i}\n" for i in range(10)]
        log_file.write_text("".join(lines))

        # Create config with line range filter
        config_file = tmp_path / "config.yaml"
        config_file.write_text(f"""
llm:
  provider: openai
  api_key: test-key

logs:
  sources:
    - name: test-logs
      path: {str(log_file)}
      filters:
        - type: line_range
          first_n: 3
""")

        # Mock LLM provider
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create') as mock_create:
            mock_llm = Mock()
            mock_llm.health_check.return_value = True
            mock_llm.analyze_logs.return_value = "Test analysis"
            mock_llm.generate_hypotheses.return_value = []
            mock_create.return_value = mock_llm

            # Process batch
            processor = BatchProcessor(str(config_file))
            analysis, hypotheses, log_entries = processor.process()

            # Should only get first 3 entries
            assert len(log_entries) == 3

    def test_batch_processor_with_multiple_filters(self, tmp_path):
        """BatchProcessor should support multiple filters per source."""
        from src.log_analyzer.cli.batch import BatchProcessor

        # Create test log file
        log_file = tmp_path / "test.log"
        lines = [f"2025-01-15 10:0{i}:00 ERROR Error {i}\n" for i in range(10)]
        log_file.write_text("".join(lines))

        # Create config with multiple filters
        config_file = tmp_path / "config.yaml"
        config_file.write_text(f"""
llm:
  provider: openai
  api_key: test-key

logs:
  sources:
    - name: test-logs
      path: {str(log_file)}
      filters:
        - type: regex
          include_patterns:
            - ERROR
        - type: line_range
          first_n: 5
""")

        # Mock LLM provider
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create') as mock_create:
            mock_llm = Mock()
            mock_llm.health_check.return_value = True
            mock_llm.analyze_logs.return_value = "Test analysis"
            mock_llm.generate_hypotheses.return_value = []
            mock_create.return_value = mock_llm

            # Process batch
            processor = BatchProcessor(str(config_file))
            analysis, hypotheses, log_entries = processor.process()

            # Should get 5 ERROR entries (all match, limited to first 5)
            assert len(log_entries) == 5

    def test_batch_processor_with_no_filters(self, tmp_path):
        """BatchProcessor should work without filters (backward compatibility)."""
        from src.log_analyzer.cli.batch import BatchProcessor

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text(
            "2025-01-15 10:00:00 ERROR Connection failed\n"
            "2025-01-15 10:01:00 INFO Retrying\n"
        )

        # Create config without filters
        config_file = tmp_path / "config.yaml"
        config_file.write_text(f"""
llm:
  provider: openai
  api_key: test-key

logs:
  sources:
    - name: test-logs
      path: {str(log_file)}
""")

        # Mock LLM provider
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create') as mock_create:
            mock_llm = Mock()
            mock_llm.health_check.return_value = True
            mock_llm.analyze_logs.return_value = "Test analysis"
            mock_llm.generate_hypotheses.return_value = []
            mock_create.return_value = mock_llm

            # Process batch
            processor = BatchProcessor(str(config_file))
            analysis, hypotheses, log_entries = processor.process()

            # Should get all 2 entries
            assert len(log_entries) == 2

    def test_batch_processor_filter_validation_error(self, tmp_path):
        """BatchProcessor should raise ConfigurationError for invalid filter config (bad regex pattern)."""
        from src.log_analyzer.cli.batch import BatchProcessor
        from src.log_analyzer.core.exceptions import ConfigurationError

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text("2025-01-15 10:00:00 ERROR Test\n")

        # Create config with invalid regex pattern
        config_file = tmp_path / "config.yaml"
        config_file.write_text(f"""
llm:
  provider: openai
  api_key: test-key

logs:
  sources:
    - name: test-logs
      path: {str(log_file)}
      filters:
        - type: regex
          include_patterns:
            - "["  # Invalid regex pattern
""")

        # Mock LLM provider
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create') as mock_create:
            mock_llm = Mock()
            mock_llm.health_check.return_value = True
            mock_llm.analyze_logs.return_value = "Test analysis"
            mock_llm.generate_hypotheses.return_value = []
            mock_create.return_value = mock_llm

            # Should raise ConfigurationError during processing
            with pytest.raises(ConfigurationError, match="filter config|validation|Invalid"):
                processor = BatchProcessor(str(config_file))
                processor.process()

    def test_batch_processor_unsupported_filter_type(self, tmp_path):
        """BatchProcessor should raise ConfigurationError for unsupported filter type."""
        from src.log_analyzer.cli.batch import BatchProcessor
        from src.log_analyzer.core.exceptions import ConfigurationError

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text("2025-01-15 10:00:00 ERROR Test\n")

        # Create config with unsupported filter type
        config_file = tmp_path / "config.yaml"
        config_file.write_text(f"""
llm:
  provider: openai
  api_key: test-key

logs:
  sources:
    - name: test-logs
      path: {str(log_file)}
      filters:
        - type: unsupported_filter
          some_param: value
""")

        # Mock LLM provider
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create') as mock_create:
            mock_llm = Mock()
            mock_llm.health_check.return_value = True
            mock_llm.analyze_logs.return_value = "Test analysis"
            mock_llm.generate_hypotheses.return_value = []
            mock_create.return_value = mock_llm

            # Should raise ConfigurationError
            with pytest.raises(ConfigurationError, match="Unsupported filter type|unsupported_filter"):
                processor = BatchProcessor(str(config_file))
                processor.process()
