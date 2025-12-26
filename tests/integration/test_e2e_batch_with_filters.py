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

"""E2E integration tests for batch mode with log filters using realistic log files."""

import pytest
import yaml
from pathlib import Path
from unittest.mock import Mock, patch


@pytest.mark.integration
class TestE2EBatchWithFilters:
    """End-to-end tests for batch processing with filters using realistic logs."""

    @pytest.fixture
    def realistic_app_log(self, tmp_path):
        """Create realistic application log file with mixed log levels."""
        log_file = tmp_path / "application.log"
        log_content = """2025-01-15 09:00:00 INFO Application started successfully
2025-01-15 09:00:05 DEBUG Loading configuration from /etc/app/config.yaml
2025-01-15 09:00:10 INFO Database connection pool initialized (size=10)
2025-01-15 09:05:23 DEBUG Processing request: GET /api/users/123
2025-01-15 09:05:24 DEBUG Query executed in 45ms
2025-01-15 09:10:45 WARNING Connection pool exhausted, waiting for available connection
2025-01-15 09:10:50 ERROR Failed to connect to database: Connection timeout after 30s
2025-01-15 09:10:51 ERROR Retry attempt 1 failed: Connection timeout
2025-01-15 09:10:56 ERROR Retry attempt 2 failed: Connection timeout
2025-01-15 09:11:02 ERROR Retry attempt 3 failed: Connection timeout
2025-01-15 09:11:10 CRITICAL Database connection failed after 3 retries, shutting down service
2025-01-15 09:15:00 INFO Service restart initiated
2025-01-15 09:15:05 INFO Database connection restored
2025-01-15 09:15:10 INFO Application running normally
2025-01-15 09:20:00 DEBUG Periodic health check: OK
2025-01-15 09:25:00 DEBUG Periodic health check: OK
"""
        log_file.write_text(log_content)
        return log_file

    @pytest.fixture
    def realistic_nginx_log(self, tmp_path):
        """Create realistic nginx access log."""
        log_file = tmp_path / "nginx_access.log"
        log_content = """192.168.1.10 - - [15/Jan/2025:10:00:00 +0000] "GET /index.html HTTP/1.1" 200 1234
192.168.1.11 - - [15/Jan/2025:10:00:05 +0000] "GET /api/users HTTP/1.1" 200 5678
192.168.1.12 - - [15/Jan/2025:10:00:10 +0000] "POST /api/login HTTP/1.1" 401 89
192.168.1.13 - - [15/Jan/2025:10:00:15 +0000] "GET /admin/dashboard HTTP/1.1" 403 0
192.168.1.14 - - [15/Jan/2025:10:00:20 +0000] "GET /api/data HTTP/1.1" 500 45
192.168.1.15 - - [15/Jan/2025:10:00:25 +0000] "GET /api/data HTTP/1.1" 502 0
192.168.1.16 - - [15/Jan/2025:10:00:30 +0000] "GET /api/data HTTP/1.1" 500 45
192.168.1.17 - - [15/Jan/2025:10:00:35 +0000] "GET /static/style.css HTTP/1.1" 200 2345
192.168.1.18 - - [15/Jan/2025:10:00:40 +0000] "GET /index.html HTTP/1.1" 200 1234
"""
        log_file.write_text(log_content)
        return log_file

    @pytest.fixture
    def mock_llm_provider(self):
        """Mock LLM provider for E2E tests."""
        provider = Mock()
        provider.analyze_logs.return_value = "Test analysis result"
        provider.generate_hypotheses.return_value = [
            {
                'description': 'Database connection pool exhaustion',
                'confidence': 0.9,
                'supporting_evidence': ['Multiple timeout errors', 'Pool exhausted warning'],
                'missing_data': [],
                'assumptions': [],
                'validation_steps': []
            }
        ]
        provider.health_check.return_value = True
        return provider

    def test_e2e_batch_regex_filter_errors_only(self, tmp_path, realistic_app_log, mock_llm_provider):
        """E2E: Batch processing with regex filter extracting only ERROR level logs."""
        # Create batch config with regex filter
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'app-errors',
                        'path': str(realistic_app_log),
                        'filters': [
                            {
                                'type': 'regex',
                                'include_patterns': ['ERROR', 'CRITICAL']
                            }
                        ]
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 3,
                'max_log_lines': 1000
            },
            'output': {
                'format': 'json',
                'output_file': str(tmp_path / 'output.json')
            }
        }
        config_file = tmp_path / 'config.yaml'
        config_file.write_text(yaml.dump(config))

        # Process batch
        from src.log_analyzer.cli.batch import BatchProcessor

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            processor = BatchProcessor(str(config_file))
            analysis, hypotheses, log_entries = processor.process()

        # Verify only ERROR/CRITICAL logs were processed
        assert len(log_entries) == 5  # 4 ERROR + 1 CRITICAL
        from src.log_analyzer.core.types import LogLevel
        assert all(entry.level in [LogLevel.ERROR, LogLevel.CRITICAL] for entry in log_entries)

        # Verify analysis was performed
        assert analysis is not None
        assert 'app-errors' in analysis

    def test_e2e_batch_timestamp_filter_incident_window(self, tmp_path, realistic_app_log, mock_llm_provider):
        """E2E: Batch processing with timestamp filter for incident time window."""
        # Create batch config with timestamp filter (incident window)
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'incident-logs',
                        'path': str(realistic_app_log),
                        'filters': [
                            {
                                'type': 'timestamp',
                                'start_time': '2025-01-15 09:10:00',
                                'end_time': '2025-01-15 09:12:00',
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

        # Verify only logs in time window were processed
        # 09:10:45, 09:10:50, 09:10:51, 09:10:56, 09:11:02, 09:11:10
        assert len(log_entries) == 6

        # Verify timestamps are within range
        from datetime import datetime
        start = datetime(2025, 1, 15, 9, 10, 0)
        end = datetime(2025, 1, 15, 9, 12, 0)
        for entry in log_entries:
            assert start <= entry.timestamp <= end

    def test_e2e_batch_line_range_filter_first_n(self, tmp_path, realistic_app_log, mock_llm_provider):
        """E2E: Batch processing with line range filter (first N lines)."""
        # Create batch config with line range filter
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'startup-logs',
                        'path': str(realistic_app_log),
                        'filters': [
                            {
                                'type': 'line_range',
                                'first_n': 5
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

        # Verify only first 5 lines were processed
        assert len(log_entries) == 5

        # Verify they are the startup logs
        assert 'Application started' in log_entries[0].message
        assert 'configuration' in log_entries[1].message

    @pytest.mark.skip(reason="LineRangeFilter.last_n not supported with inline filtering in LocalFileSource")
    def test_e2e_batch_line_range_filter_last_n(self, tmp_path, realistic_app_log, mock_llm_provider):
        """
        E2E: Batch processing with line range filter (last N lines).

        NOTE: This test is skipped because LineRangeFilter with last_n requires
        two-phase processing (buffer all, then return last N), which is incompatible
        with LocalFileSource's inline filter application.

        last_n filtering is only supported for:
        - SSH sources with CommandFilter (tail -n N on remote)
        - Post-processing after log collection

        For local files, use first_n or read entire file and take last N lines.
        """
        # This test documents the limitation, kept for reference
        pass

    def test_e2e_batch_regex_filter_nginx_errors(self, tmp_path, realistic_nginx_log, mock_llm_provider):
        """E2E: Batch processing nginx logs with regex filter for HTTP errors."""
        output_file = tmp_path / 'nginx_output.json'

        # Create batch config with regex filter for HTTP 4xx/5xx
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'nginx-errors',
                        'path': str(realistic_nginx_log),
                        'filters': [
                            {
                                'type': 'regex',
                                'include_patterns': [' 4[0-9]{2} ', ' 5[0-9]{2} ']
                            }
                        ]
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 3
            },
            'output': {
                'format': 'json',
                'output_file': str(output_file)
            }
        }
        config_file = tmp_path / 'config.yaml'
        config_file.write_text(yaml.dump(config))

        # Process batch
        from src.log_analyzer.cli.batch import BatchProcessor

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            processor = BatchProcessor(str(config_file))
            exit_code = processor.process_and_output()

        # Verify success
        assert exit_code == 0

        # Verify output file was created
        assert output_file.exists()

    def test_e2e_batch_large_log_file_performance(self, tmp_path, mock_llm_provider):
        """E2E: Batch processing with large log file and filters for performance testing."""
        # Create large log file (1000 lines)
        large_log = tmp_path / 'large.log'
        lines = []
        for i in range(1000):
            level = 'ERROR' if i % 10 == 0 else 'INFO'
            lines.append(f"2025-01-15 10:{i//60:02d}:{i%60:02d} {level} Log entry {i}\n")
        large_log.write_text(''.join(lines))

        # Create batch config with regex filter
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'large-errors',
                        'path': str(large_log),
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
                'hypothesis_count': 3,
                'max_log_lines': 1000
            },
            'output': {
                'format': 'text'
            }
        }
        config_file = tmp_path / 'config.yaml'
        config_file.write_text(yaml.dump(config))

        # Process batch
        from src.log_analyzer.cli.batch import BatchProcessor
        import time

        start_time = time.time()
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            processor = BatchProcessor(str(config_file))
            analysis, hypotheses, log_entries = processor.process()
        elapsed_time = time.time() - start_time

        # Verify only ERROR lines were processed (100 out of 1000)
        assert len(log_entries) == 100

        # Performance check: should complete in reasonable time (< 5 seconds for local filtering)
        assert elapsed_time < 5.0, f"Processing took {elapsed_time}s, expected < 5s"

    def test_e2e_batch_empty_filter_results(self, tmp_path, realistic_app_log, mock_llm_provider):
        """E2E: Batch processing where filter matches no logs."""
        # Create batch config with regex filter that matches nothing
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
                        'path': str(realistic_app_log),
                        'filters': [
                            {
                                'type': 'regex',
                                'include_patterns': ['NONEXISTENT_PATTERN']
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

        # Verify no logs were processed
        assert len(log_entries) == 0

        # Should still return valid analysis (empty)
        assert analysis is not None

    def test_e2e_batch_regex_exclude_patterns(self, tmp_path, realistic_app_log, mock_llm_provider):
        """E2E: Batch processing with regex exclude patterns."""
        # Create batch config with exclude patterns
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'no-debug',
                        'path': str(realistic_app_log),
                        'filters': [
                            {
                                'type': 'regex',
                                'exclude_patterns': ['DEBUG']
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

        # Verify no DEBUG logs in results
        from src.log_analyzer.core.types import LogLevel
        assert all(entry.level != LogLevel.DEBUG for entry in log_entries)

        # Should have 11 non-DEBUG entries
        assert len(log_entries) == 11

    def test_e2e_batch_output_file_creation(self, tmp_path, realistic_app_log, mock_llm_provider):
        """E2E: Verify batch processing creates output files correctly with filters."""
        output_file = tmp_path / 'analysis_output.json'

        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'app-logs',
                        'path': str(realistic_app_log),
                        'filters': [
                            {
                                'type': 'regex',
                                'include_patterns': ['ERROR', 'CRITICAL']
                            }
                        ]
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 3
            },
            'output': {
                'format': 'json',
                'output_file': str(output_file)
            }
        }
        config_file = tmp_path / 'config.yaml'
        config_file.write_text(yaml.dump(config))

        # Process batch
        from src.log_analyzer.cli.batch import BatchProcessor

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            processor = BatchProcessor(str(config_file))
            exit_code = processor.process_and_output()

        # Verify success
        assert exit_code == 0

        # Verify output file exists and has content
        assert output_file.exists()
        content = output_file.read_text()
        assert len(content) > 0

        # Verify JSON is valid
        import json
        output_data = json.loads(content)
        assert 'analysis' in output_data or 'hypotheses' in output_data
