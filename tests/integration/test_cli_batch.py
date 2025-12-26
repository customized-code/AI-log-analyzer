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

"""Integration tests for CLI batch configuration mode."""

import pytest
import sys
import os
import yaml
from io import StringIO
from unittest.mock import Mock, patch
from pathlib import Path

from src.log_analyzer.cli.main import main


@pytest.mark.integration
class TestCLIBatch:
    """Test CLI batch configuration mode"""

    @pytest.fixture
    def sample_log_file(self, tmp_path):
        """Create a temporary log file"""
        log_file = tmp_path / "test.log"
        log_file.write_text(
            "2025-01-15 10:30:00 ERROR Connection timeout\n"
            "2025-01-15 10:30:05 ERROR Connection timeout\n"
            "2025-01-15 10:30:10 WARNING Retry attempt 1\n"
        )
        return str(log_file)

    @pytest.fixture
    def sample_config_file(self, tmp_path, sample_log_file):
        """Create a sample YAML config file"""
        config = {
            'llm': {
                'provider': 'openai',
                'model': 'gpt-4',
                'api_key': 'test-key'
            },
            'logs': {
                'sources': [
                    {
                        'type': 'local',
                        'path': sample_log_file
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 3,
                'confidence_threshold': 0.5
            },
            'output': {
                'format': 'json',
                'output_file': str(tmp_path / 'output.json')
            }
        }
        config_file = tmp_path / "config.yaml"
        config_file.write_text(yaml.dump(config))
        return str(config_file)

    @pytest.fixture
    def multi_source_config_file(self, tmp_path, sample_log_file):
        """Create config with multiple log sources"""
        log_file2 = tmp_path / "test2.log"
        log_file2.write_text(
            "2025-01-15 11:00:00 ERROR Database error\n"
            "2025-01-15 11:00:05 ERROR Database error\n"
        )

        config = {
            'llm': {
                'provider': 'openai',
                'model': 'gpt-4',
                'api_key': 'test-key'
            },
            'logs': {
                'sources': [
                    {
                        'type': 'local',
                        'path': sample_log_file,
                        'name': 'app-logs'
                    },
                    {
                        'type': 'local',
                        'path': str(log_file2),
                        'name': 'db-logs'
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 5,
                'confidence_threshold': 0.6
            },
            'output': {
                'format': 'text'
            }
        }
        config_file = tmp_path / "multi_config.yaml"
        config_file.write_text(yaml.dump(config))
        return str(config_file)

    @pytest.fixture
    def mock_llm_provider(self):
        """Mock LLM provider for testing"""
        provider = Mock()
        provider.analyze_logs.return_value = "Analysis: Connection issues detected"
        provider.generate_hypotheses.return_value = [
            {
                'description': 'Network connectivity issue',
                'confidence': 0.85,
                'supporting_evidence': ['Multiple timeout errors'],
                'missing_data': [],
                'assumptions': [],
                'validation_steps': []
            }
        ]
        provider.health_check.return_value = True
        return provider

    def test_batch_command_with_config_file(self, sample_config_file, mock_llm_provider, monkeypatch, tmp_path):
        """Test batch command with YAML config file"""
        test_args = ['log-analyzer', 'batch', sample_config_file]
        monkeypatch.setattr(sys, 'argv', test_args)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            exit_code = main()

        assert exit_code == 0
        # Check output file was created
        output_file = tmp_path / 'output.json'
        assert output_file.exists()
        content = output_file.read_text()
        assert len(content) > 0

    def test_batch_command_with_multiple_sources(self, multi_source_config_file, mock_llm_provider, monkeypatch):
        """Test batch processing with multiple log sources"""
        test_args = ['log-analyzer', 'batch', multi_source_config_file]
        monkeypatch.setattr(sys, 'argv', test_args)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        # Should process both sources
        assert 'app-logs' in output or 'db-logs' in output or len(output) > 0

    def test_batch_command_missing_config_file(self, monkeypatch):
        """Test batch command fails with missing config file"""
        test_args = ['log-analyzer', 'batch', '/nonexistent/config.yaml']
        monkeypatch.setattr(sys, 'argv', test_args)

        captured_stderr = StringIO()
        with patch('sys.stderr', captured_stderr):
            exit_code = main()

        assert exit_code != 0
        error_output = captured_stderr.getvalue()
        assert 'config' in error_output.lower() or 'file' in error_output.lower()

    def test_batch_command_invalid_yaml(self, tmp_path, monkeypatch):
        """Test batch command with invalid YAML"""
        invalid_config = tmp_path / "invalid.yaml"
        invalid_config.write_text("invalid: yaml: content: [\n")

        test_args = ['log-analyzer', 'batch', str(invalid_config)]
        monkeypatch.setattr(sys, 'argv', test_args)

        captured_stderr = StringIO()
        with patch('sys.stderr', captured_stderr):
            exit_code = main()

        assert exit_code != 0
        error_output = captured_stderr.getvalue()
        assert 'yaml' in error_output.lower() or 'parse' in error_output.lower() or 'config' in error_output.lower()

    def test_batch_command_missing_required_fields(self, tmp_path, monkeypatch):
        """Test batch command with missing required config fields"""
        incomplete_config = {
            'llm': {
                'provider': 'openai'
                # Missing api_key and model
            }
        }
        config_file = tmp_path / "incomplete.yaml"
        config_file.write_text(yaml.dump(incomplete_config))

        test_args = ['log-analyzer', 'batch', str(config_file)]
        monkeypatch.setattr(sys, 'argv', test_args)

        captured_stderr = StringIO()
        with patch('sys.stderr', captured_stderr):
            exit_code = main()

        assert exit_code != 0

    def test_batch_command_output_to_stdout(self, tmp_path, mock_llm_provider, monkeypatch):
        """Test batch command with output to stdout"""
        log_file = tmp_path / "test.log"
        log_file.write_text("2025-01-15 10:30:00 ERROR Test error\n")

        config = {
            'llm': {
                'provider': 'openai',
                'model': 'gpt-4',
                'api_key': 'test-key'
            },
            'logs': {
                'sources': [
                    {
                        'type': 'local',
                        'path': str(log_file)
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 3
            },
            'output': {
                'format': 'text'
                # No output_file - should go to stdout
            }
        }
        config_file = tmp_path / "stdout_config.yaml"
        config_file.write_text(yaml.dump(config))

        test_args = ['log-analyzer', 'batch', str(config_file)]
        monkeypatch.setattr(sys, 'argv', test_args)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        assert len(output) > 0

    def test_batch_command_with_csv_format(self, tmp_path, mock_llm_provider, monkeypatch):
        """Test batch command with CSV output format"""
        log_file = tmp_path / "test.log"
        log_file.write_text("2025-01-15 10:30:00 ERROR Test error\n")
        output_file = tmp_path / "output.csv"

        config = {
            'llm': {
                'provider': 'openai',
                'model': 'gpt-4',
                'api_key': 'test-key'
            },
            'logs': {
                'sources': [
                    {
                        'type': 'local',
                        'path': str(log_file)
                    }
                ]
            },
            'analysis': {
                'hypothesis_count': 3
            },
            'output': {
                'format': 'csv',
                'output_file': str(output_file)
            }
        }
        config_file = tmp_path / "csv_config.yaml"
        config_file.write_text(yaml.dump(config))

        test_args = ['log-analyzer', 'batch', str(config_file)]
        monkeypatch.setattr(sys, 'argv', test_args)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            exit_code = main()

        assert exit_code == 0
        assert output_file.exists()
        content = output_file.read_text()
        # Should be CSV format
        assert 'rank' in content or 'description' in content or 'confidence' in content

    def test_batch_command_keyboard_interrupt(self, sample_config_file, mock_llm_provider, monkeypatch):
        """Test keyboard interrupt handling in batch mode"""
        test_args = ['log-analyzer', 'batch', sample_config_file]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock LLM to raise KeyboardInterrupt
        mock_llm_provider.analyze_logs.side_effect = KeyboardInterrupt()

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            captured_stderr = StringIO()
            with patch('sys.stderr', captured_stderr):
                exit_code = main()

        assert exit_code == 130
        error_output = captured_stderr.getvalue()
        assert 'interrupt' in error_output.lower() or 'cancelled' in error_output.lower()

    def test_batch_command_aggregates_results(self, multi_source_config_file, mock_llm_provider, monkeypatch):
        """Test that batch mode aggregates results from multiple sources"""
        test_args = ['log-analyzer', 'batch', multi_source_config_file]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Track how many times analyze_logs is called (should be once per source)
        call_count = 0

        def track_calls(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return "Analysis result"

        mock_llm_provider.analyze_logs.side_effect = track_calls

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        assert exit_code == 0
        # Should have processed 2 sources
        assert call_count == 2

    def test_batch_command_unexpected_error(self, tmp_path, monkeypatch):
        """Test batch command handles unexpected errors"""
        config = {
            'llm': {
                'provider': 'openai',
                'model': 'gpt-4',
                'api_key': 'test-key'
            },
            'logs': {
                'sources': [
                    {
                        'type': 'local',
                        'path': str(tmp_path / "test.log")
                    }
                ]
            }
        }
        config_file = tmp_path / "config.yaml"
        config_file.write_text(yaml.dump(config))

        test_args = ['log-analyzer', 'batch', str(config_file)]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock to raise unexpected error
        with patch('src.log_analyzer.cli.batch.BatchProcessor.process_and_output', side_effect=RuntimeError("Unexpected")):
            captured_stderr = StringIO()
            with patch('sys.stderr', captured_stderr):
                exit_code = main()

        assert exit_code == 1
        error_output = captured_stderr.getvalue()
        assert 'unexpected error' in error_output.lower()
