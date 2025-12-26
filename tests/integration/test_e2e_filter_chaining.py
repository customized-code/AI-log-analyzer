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

"""E2E integration tests for filter chaining and edge cases."""

import pytest
import yaml
from pathlib import Path
from unittest.mock import Mock, patch


@pytest.mark.integration
class TestE2EFilterChaining:
    """End-to-end tests for filter chaining and edge case scenarios."""

    @pytest.fixture
    def complex_log_file(self, tmp_path):
        """Create complex log file for chaining tests."""
        log_file = tmp_path / "complex.log"
        log_content = """2025-01-15 09:00:00 DEBUG Application initialization started
2025-01-15 09:00:05 DEBUG Loading modules
2025-01-15 09:00:10 INFO Application started
2025-01-15 09:05:00 DEBUG Processing request 1
2025-01-15 09:05:05 ERROR Database connection failed
2025-01-15 09:05:10 ERROR Retry attempt 1 failed
2025-01-15 09:05:15 ERROR Retry attempt 2 failed
2025-01-15 09:05:20 ERROR Retry attempt 3 failed
2025-01-15 09:05:25 CRITICAL Service shutdown initiated
2025-01-15 09:10:00 INFO Service restart
2025-01-15 09:10:05 DEBUG Health check OK
2025-01-15 09:10:10 WARNING Connection pool low
2025-01-15 09:10:15 ERROR Connection timeout
2025-01-15 09:10:20 ERROR Connection refused
2025-01-15 09:10:25 INFO Recovery complete
"""
        log_file.write_text(log_content)
        return log_file

    @pytest.fixture
    def mock_llm_provider(self):
        """Mock LLM provider for E2E tests."""
        provider = Mock()
        provider.analyze_logs.return_value = "Test analysis"
        provider.generate_hypotheses.return_value = [
            {
                'description': 'Test hypothesis',
                'confidence': 0.85,
                'supporting_evidence': ['Test evidence'],
                'missing_data': [],
                'assumptions': [],
                'validation_steps': []
            }
        ]
        provider.health_check.return_value = True
        return provider

    def test_e2e_chain_regex_then_timestamp(self, tmp_path, complex_log_file, mock_llm_provider):
        """
        E2E: Chain regex filter (ERROR only) then timestamp filter.

        Filter order matters: First extract ERROR lines, then filter by time window.
        """
        # Create batch config with chained filters
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'chained-filters',
                        'path': str(complex_log_file),
                        'filters': [
                            {
                                'type': 'regex',
                                'include_patterns': ['ERROR']
                            },
                            {
                                'type': 'timestamp',
                                'start_time': '2025-01-15 09:10:00',
                                'end_time': '2025-01-15 09:11:00',
                                'format': '%Y-%m-%d %H:%M:%S'
                            }
                        ]
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 3
            },
            'output': {
                'format': 'text'
            }
        }
        config_file = tmp_path / 'config.yaml'
        config_file.write_text(yaml.dump(config))

        # Process batch
        from src.log_analyzer.cli.batch import BatchProcessor

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            processor = BatchProcessor(str(config_file))
            analysis, hypotheses, log_entries = processor.process()

        # Should get only ERROR lines in time window (09:10:15, 09:10:20)
        assert len(log_entries) == 2

        from src.log_analyzer.core.types import LogLevel
        assert all(entry.level == LogLevel.ERROR for entry in log_entries)

        # Verify timestamps
        from datetime import datetime
        start = datetime(2025, 1, 15, 9, 10, 0)
        end = datetime(2025, 1, 15, 9, 11, 0)
        for entry in log_entries:
            assert start <= entry.timestamp <= end

    def test_e2e_chain_timestamp_then_regex(self, tmp_path, complex_log_file, mock_llm_provider):
        """
        E2E: Chain timestamp filter then regex filter.

        Different order: First filter by time window, then extract ERROR lines.
        Should produce same result as test_e2e_chain_regex_then_timestamp.
        """
        # Create batch config with reversed filter order
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'reversed-chain',
                        'path': str(complex_log_file),
                        'filters': [
                            {
                                'type': 'timestamp',
                                'start_time': '2025-01-15 09:10:00',
                                'end_time': '2025-01-15 09:11:00',
                                'format': '%Y-%m-%d %H:%M:%S'
                            },
                            {
                                'type': 'regex',
                                'include_patterns': ['ERROR']
                            }
                        ]
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 3
            },
            'output': {
                'format': 'text'
            }
        }
        config_file = tmp_path / 'config.yaml'
        config_file.write_text(yaml.dump(config))

        # Process batch
        from src.log_analyzer.cli.batch import BatchProcessor

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            processor = BatchProcessor(str(config_file))
            analysis, hypotheses, log_entries = processor.process()

        # Should get same result as previous test (2 ERROR lines)
        assert len(log_entries) == 2

        from src.log_analyzer.core.types import LogLevel
        assert all(entry.level == LogLevel.ERROR for entry in log_entries)

    def test_e2e_chain_regex_then_line_range_first_n(self, tmp_path, complex_log_file, mock_llm_provider):
        """
        E2E: Chain regex filter then line range filter (first_n).

        Extract ERROR lines, then take first 2 matching lines.
        """
        # Create batch config with chained filters
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'limited-errors',
                        'path': str(complex_log_file),
                        'filters': [
                            {
                                'type': 'regex',
                                'include_patterns': ['ERROR']
                            },
                            {
                                'type': 'line_range',
                                'first_n': 2
                            }
                        ]
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 3
            },
            'output': {
                'format': 'text'
            }
        }
        config_file = tmp_path / 'config.yaml'
        config_file.write_text(yaml.dump(config))

        # Process batch
        from src.log_analyzer.cli.batch import BatchProcessor

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            processor = BatchProcessor(str(config_file))
            analysis, hypotheses, log_entries = processor.process()

        # Should get first 2 ERROR lines only
        assert len(log_entries) == 2

        # Verify they are the first 2 ERROR lines
        assert 'Database connection failed' in log_entries[0].message
        assert 'Retry attempt 1' in log_entries[1].message

    def test_e2e_chain_line_range_then_regex(self, tmp_path, complex_log_file, mock_llm_provider):
        """
        E2E: Chain line range filter (first_n) then regex filter.

        Different order: Take first 6 lines, then filter for ERROR.
        Shows that order matters - only gets ERRORs within first 6 lines.
        """
        # Create batch config with reversed filter order
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'first-then-filter',
                        'path': str(complex_log_file),
                        'filters': [
                            {
                                'type': 'line_range',
                                'first_n': 6
                            },
                            {
                                'type': 'regex',
                                'include_patterns': ['ERROR']
                            }
                        ]
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 3
            },
            'output': {
                'format': 'text'
            }
        }
        config_file = tmp_path / 'config.yaml'
        config_file.write_text(yaml.dump(config))

        # Process batch
        from src.log_analyzer.cli.batch import BatchProcessor

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            processor = BatchProcessor(str(config_file))
            analysis, hypotheses, log_entries = processor.process()

        # First 6 lines contain 2 ERROR lines (lines 5-6: Database connection + Retry 1)
        assert len(log_entries) == 2
        assert 'Database connection failed' in log_entries[0].message
        assert 'Retry attempt 1' in log_entries[1].message

    def test_e2e_chain_three_filters(self, tmp_path, complex_log_file, mock_llm_provider):
        """
        E2E: Chain three filters (timestamp + regex + line_range).

        Complex chain: time window → ERROR level → limit to first 1
        """
        # Create batch config with 3 chained filters
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'triple-chain',
                        'path': str(complex_log_file),
                        'filters': [
                            {
                                'type': 'timestamp',
                                'start_time': '2025-01-15 09:05:00',
                                'end_time': '2025-01-15 09:06:00',
                                'format': '%Y-%m-%d %H:%M:%S'
                            },
                            {
                                'type': 'regex',
                                'include_patterns': ['ERROR', 'CRITICAL']
                            },
                            {
                                'type': 'line_range',
                                'first_n': 1
                            }
                        ]
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 3
            },
            'output': {
                'format': 'text'
            }
        }
        config_file = tmp_path / 'config.yaml'
        config_file.write_text(yaml.dump(config))

        # Process batch
        from src.log_analyzer.cli.batch import BatchProcessor

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            processor = BatchProcessor(str(config_file))
            analysis, hypotheses, log_entries = processor.process()

        # Should get 1 ERROR/CRITICAL line in time window
        assert len(log_entries) == 1
        assert 'Database connection failed' in log_entries[0].message

    def test_e2e_chain_regex_include_and_exclude(self, tmp_path, complex_log_file, mock_llm_provider):
        """
        E2E: Regex filter with both include and exclude patterns.

        Include ERROR/CRITICAL but exclude lines containing 'Retry'
        """
        # Create batch config with include/exclude patterns
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'filtered-errors',
                        'path': str(complex_log_file),
                        'filters': [
                            {
                                'type': 'regex',
                                'include_patterns': ['ERROR', 'CRITICAL'],
                                'exclude_patterns': ['Retry']
                            }
                        ]
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 3
            },
            'output': {
                'format': 'text'
            }
        }
        config_file = tmp_path / 'config.yaml'
        config_file.write_text(yaml.dump(config))

        # Process batch
        from src.log_analyzer.cli.batch import BatchProcessor

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            processor = BatchProcessor(str(config_file))
            analysis, hypotheses, log_entries = processor.process()

        # Should get ERROR/CRITICAL without 'Retry'
        # Expecting: Database connection failed, Connection timeout, Connection refused
        # Plus CRITICAL line
        assert len(log_entries) == 4

        # Verify no 'Retry' in messages
        for entry in log_entries:
            assert 'Retry' not in entry.message

    def test_e2e_edge_case_all_filters_reject(self, tmp_path, complex_log_file, mock_llm_provider):
        """
        E2E Edge Case: All filters reject all lines.

        Chain filters that result in no matching logs.
        """
        # Create batch config where filters reject all lines
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'no-matches',
                        'path': str(complex_log_file),
                        'filters': [
                            {
                                'type': 'regex',
                                'include_patterns': ['FATAL']  # No FATAL logs exist
                            }
                        ]
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 3
            },
            'output': {
                'format': 'text'
            }
        }
        config_file = tmp_path / 'config.yaml'
        config_file.write_text(yaml.dump(config))

        # Process batch
        from src.log_analyzer.cli.batch import BatchProcessor

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            processor = BatchProcessor(str(config_file))
            analysis, hypotheses, log_entries = processor.process()

        # Should have 0 matching logs
        assert len(log_entries) == 0

        # Should still return valid analysis (empty)
        assert analysis is not None

    def test_e2e_edge_case_timestamp_no_matches(self, tmp_path, complex_log_file, mock_llm_provider):
        """
        E2E Edge Case: Timestamp filter outside all log timestamps.

        Time window doesn't overlap with any logs.
        """
        # Create batch config with non-overlapping timestamp
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'future-window',
                        'path': str(complex_log_file),
                        'filters': [
                            {
                                'type': 'timestamp',
                                'start_time': '2025-01-16 00:00:00',
                                'end_time': '2025-01-16 23:59:59',
                                'format': '%Y-%m-%d %H:%M:%S'
                            }
                        ]
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 3
            },
            'output': {
                'format': 'text'
            }
        }
        config_file = tmp_path / 'config.yaml'
        config_file.write_text(yaml.dump(config))

        # Process batch
        from src.log_analyzer.cli.batch import BatchProcessor

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            processor = BatchProcessor(str(config_file))
            analysis, hypotheses, log_entries = processor.process()

        # Should have 0 matching logs
        assert len(log_entries) == 0

    def test_e2e_edge_case_invalid_regex_pattern(self, tmp_path, complex_log_file, mock_llm_provider):
        """
        E2E Edge Case: Invalid regex pattern in filter config.

        Should raise ConfigurationError during processing.
        """
        # Create batch config with invalid regex
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'bad-regex',
                        'path': str(complex_log_file),
                        'filters': [
                            {
                                'type': 'regex',
                                'include_patterns': ['[']  # Invalid regex
                            }
                        ]
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 3
            },
            'output': {
                'format': 'text'
            }
        }
        config_file = tmp_path / 'config.yaml'
        config_file.write_text(yaml.dump(config))

        # Process batch should raise ConfigurationError
        from src.log_analyzer.cli.batch import BatchProcessor
        from src.log_analyzer.core.exceptions import ConfigurationError

        with pytest.raises(ConfigurationError, match="filter config|validation|Invalid"):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                processor = BatchProcessor(str(config_file))
                processor.process()

    def test_e2e_edge_case_empty_log_file(self, tmp_path, mock_llm_provider):
        """
        E2E Edge Case: Empty log file with filters.

        Filters should handle empty input gracefully.
        """
        # Create empty log file
        empty_log = tmp_path / 'empty.log'
        empty_log.write_text('')

        # Create batch config with filters
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'empty-file',
                        'path': str(empty_log),
                        'filters': [
                            {
                                'type': 'regex',
                                'include_patterns': ['ERROR']
                            }
                        ]
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 3
            },
            'output': {
                'format': 'text'
            }
        }
        config_file = tmp_path / 'config.yaml'
        config_file.write_text(yaml.dump(config))

        # Process batch
        from src.log_analyzer.cli.batch import BatchProcessor

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            processor = BatchProcessor(str(config_file))
            analysis, hypotheses, log_entries = processor.process()

        # Should handle gracefully with 0 entries
        assert len(log_entries) == 0
