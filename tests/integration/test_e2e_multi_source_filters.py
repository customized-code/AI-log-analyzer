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

"""E2E integration tests for multi-source batch processing with filters."""

import pytest
import yaml
from pathlib import Path
from unittest.mock import Mock, patch


@pytest.mark.integration
class TestE2EMultiSourceFilters:
    """End-to-end tests for batch processing with multiple log sources and filters."""

    @pytest.fixture
    def app_log(self, tmp_path):
        """Create application log file."""
        log_file = tmp_path / "app.log"
        log_content = """2025-01-15 10:00:00 INFO Application started
2025-01-15 10:05:00 ERROR Database connection failed
2025-01-15 10:05:05 ERROR Retry failed
2025-01-15 10:10:00 WARNING Low memory
2025-01-15 10:15:00 INFO Recovery complete
"""
        log_file.write_text(log_content)
        return log_file

    @pytest.fixture
    def web_log(self, tmp_path):
        """Create web server log file."""
        log_file = tmp_path / "web.log"
        log_content = """2025-01-15 10:00:00 INFO Server started on port 8080
2025-01-15 10:01:00 DEBUG Request: GET /api/users
2025-01-15 10:02:00 ERROR HTTP 500 Internal Server Error
2025-01-15 10:03:00 ERROR HTTP 502 Bad Gateway
2025-01-15 10:04:00 INFO Request completed
"""
        log_file.write_text(log_content)
        return log_file

    @pytest.fixture
    def db_log(self, tmp_path):
        """Create database log file."""
        log_file = tmp_path / "db.log"
        log_content = """2025-01-15 10:00:00 INFO Database initialized
2025-01-15 10:05:00 CRITICAL Connection pool exhausted
2025-01-15 10:06:00 ERROR Query timeout after 30s
2025-01-15 10:07:00 ERROR Deadlock detected
2025-01-15 10:08:00 INFO Connection restored
"""
        log_file.write_text(log_content)
        return log_file

    @pytest.fixture
    def mock_llm_provider(self):
        """Mock LLM provider for multi-source tests."""
        provider = Mock()
        provider.analyze_logs.return_value = "Multi-source analysis"
        provider.generate_hypotheses.return_value = [
            {
                'description': 'Cross-service cascading failure',
                'confidence': 0.92,
                'supporting_evidence': ['Database pool exhaustion', 'Application errors', 'Web server errors'],
                'missing_data': [],
                'assumptions': [],
                'validation_steps': []
            }
        ]
        provider.health_check.return_value = True
        return provider

    def test_e2e_multi_source_all_errors(self, tmp_path, app_log, web_log, db_log, mock_llm_provider):
        """
        E2E: Process multiple log sources with same filter (ERROR level).

        All sources filtered for ERROR level, should aggregate across sources.
        """
        # Create batch config with 3 sources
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
                        'path': str(app_log),
                        'filters': [
                            {
                                'type': 'regex',
                                'include_patterns': ['ERROR']
                            }
                        ]
                    },
                    {
                        'name': 'web-errors',
                        'path': str(web_log),
                        'filters': [
                            {
                                'type': 'regex',
                                'include_patterns': ['ERROR']
                            }
                        ]
                    },
                    {
                        'name': 'db-errors',
                        'path': str(db_log),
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

        # Should get all ERROR/CRITICAL entries from all 3 sources
        # app: 2 ERROR, web: 2 ERROR, db: 1 CRITICAL + 2 ERROR = 7 total
        assert len(log_entries) == 7

        # Verify LLM was called 3 times (once per source)
        assert mock_llm_provider.analyze_logs.call_count == 3

        # Verify combined analysis includes all source names
        assert 'app-errors' in analysis
        assert 'web-errors' in analysis
        assert 'db-errors' in analysis

    def test_e2e_multi_source_different_filters(self, tmp_path, app_log, web_log, db_log, mock_llm_provider):
        """
        E2E: Process multiple sources with different filters per source.

        Each source gets its own filter configuration.
        """
        # Create batch config with different filters per source
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'app-critical',
                        'path': str(app_log),
                        'filters': [
                            {
                                'type': 'regex',
                                'include_patterns': ['ERROR']
                            },
                            {
                                'type': 'line_range',
                                'first_n': 1
                            }
                        ]
                    },
                    {
                        'name': 'web-time-window',
                        'path': str(web_log),
                        'filters': [
                            {
                                'type': 'timestamp',
                                'start_time': '2025-01-15 10:02:00',
                                'end_time': '2025-01-15 10:04:00',
                                'format': '%Y-%m-%d %H:%M:%S'
                            }
                        ]
                    },
                    {
                        'name': 'db-no-filter',
                        'path': str(db_log)
                        # No filters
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

        # app: 1 ERROR (first_n=1)
        # web: 3 entries in time window (HTTP 500, HTTP 502, Request completed)
        # db: all 5 entries (no filter)
        # Total: 1 + 3 + 5 = 9
        assert len(log_entries) == 9

    def test_e2e_multi_source_aggregated_hypotheses(self, tmp_path, app_log, web_log, db_log, mock_llm_provider):
        """
        E2E: Multi-source batch should aggregate and rank hypotheses.

        Hypotheses from all sources should be combined and sorted by confidence.
        """
        # Configure mock to return different hypotheses per source
        call_count = 0

        def mock_generate_hypotheses(analysis, count=3, confidence_threshold=0.0):
            nonlocal call_count
            call_count += 1
            if call_count == 1:  # app
                return [{'description': 'App hypothesis', 'confidence': 0.7, 'supporting_evidence': [],
                         'missing_data': [], 'assumptions': [], 'validation_steps': []}]
            elif call_count == 2:  # web
                return [{'description': 'Web hypothesis', 'confidence': 0.9, 'supporting_evidence': [],
                         'missing_data': [], 'assumptions': [], 'validation_steps': []}]
            else:  # db
                return [{'description': 'DB hypothesis', 'confidence': 0.5, 'supporting_evidence': [],
                         'missing_data': [], 'assumptions': [], 'validation_steps': []}]

        mock_llm_provider.generate_hypotheses.side_effect = mock_generate_hypotheses

        # Create batch config
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'app',
                        'path': str(app_log),
                        'filters': [{'type': 'regex', 'include_patterns': ['ERROR']}]
                    },
                    {
                        'name': 'web',
                        'path': str(web_log),
                        'filters': [{'type': 'regex', 'include_patterns': ['ERROR']}]
                    },
                    {
                        'name': 'db',
                        'path': str(db_log),
                        'filters': [{'type': 'regex', 'include_patterns': ['ERROR', 'CRITICAL']}]
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 2  # Limit to top 2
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

        # Should have top 2 hypotheses (sorted by confidence)
        assert len(hypotheses) == 2

        # Verify sorted by confidence (Web:0.9, App:0.7)
        assert hypotheses[0].description == 'Web hypothesis'
        assert hypotheses[0].confidence.value == 0.9

        assert hypotheses[1].description == 'App hypothesis'
        assert hypotheses[1].confidence.value == 0.7

    def test_e2e_multi_source_json_output(self, tmp_path, app_log, web_log, mock_llm_provider):
        """
        E2E: Multi-source batch with JSON output.

        Verify JSON output format with multiple sources.
        """
        output_file = tmp_path / 'multi_source_output.json'

        # Create batch config
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'app',
                        'path': str(app_log),
                        'filters': [{'type': 'regex', 'include_patterns': ['ERROR']}]
                    },
                    {
                        'name': 'web',
                        'path': str(web_log),
                        'filters': [{'type': 'regex', 'include_patterns': ['ERROR']}]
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

        # Verify JSON output
        assert output_file.exists()
        import json
        output_data = json.loads(output_file.read_text())
        assert 'analysis' in output_data
        assert 'hypotheses' in output_data

        # Verify multi-source analysis is present
        assert 'app' in output_data['analysis']
        assert 'web' in output_data['analysis']

    def test_e2e_multi_source_one_empty(self, tmp_path, app_log, web_log, mock_llm_provider):
        """
        E2E: Multi-source batch where one source has no matching logs.

        Should continue processing other sources gracefully.
        """
        # Create empty log file
        empty_log = tmp_path / 'empty.log'
        empty_log.write_text('')

        # Create batch config with empty source
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'app',
                        'path': str(app_log),
                        'filters': [{'type': 'regex', 'include_patterns': ['ERROR']}]
                    },
                    {
                        'name': 'empty',
                        'path': str(empty_log),
                        'filters': [{'type': 'regex', 'include_patterns': ['ERROR']}]
                    },
                    {
                        'name': 'web',
                        'path': str(web_log),
                        'filters': [{'type': 'regex', 'include_patterns': ['ERROR']}]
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

        # Should get ERROR entries from app and web only (4 total)
        assert len(log_entries) == 4

        # Should have analysis for app and web (empty source skipped)
        assert 'app' in analysis
        assert 'web' in analysis

    def test_e2e_multi_source_all_filtered_out(self, tmp_path, app_log, web_log, db_log, mock_llm_provider):
        """
        E2E: Multi-source batch where all sources have no matching logs.

        All sources filtered out, should return empty results gracefully.
        """
        # Create batch config where all filters match nothing
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key',
                'model': 'gpt-4'
            },
            'logs': {
                'sources': [
                    {
                        'name': 'app',
                        'path': str(app_log),
                        'filters': [{'type': 'regex', 'include_patterns': ['NONEXISTENT']}]
                    },
                    {
                        'name': 'web',
                        'path': str(web_log),
                        'filters': [{'type': 'regex', 'include_patterns': ['NONEXISTENT']}]
                    },
                    {
                        'name': 'db',
                        'path': str(db_log),
                        'filters': [{'type': 'regex', 'include_patterns': ['NONEXISTENT']}]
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

        # Should have 0 log entries
        assert len(log_entries) == 0

        # Should still return valid (empty) analysis
        assert analysis is not None
