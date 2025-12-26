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

"""Integration tests for CLI one-shot mode."""

import pytest
import sys
import os
from io import StringIO
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from src.log_analyzer.cli.main import main
from src.log_analyzer.core.types import LogEntry, LogLevel, Hypothesis, ConfidenceScore


@pytest.mark.integration
class TestCLIOneShot:
    """Test CLI one-shot execution mode"""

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
    def mock_llm_provider(self):
        """Mock LLM provider for testing"""
        provider = Mock()
        provider.analyze_logs.return_value = "Analysis: Multiple connection timeouts detected"
        provider.generate_hypotheses.return_value = [
            {
                'description': 'Network connectivity issue',
                'confidence': 0.85,
                'supporting_evidence': ['Multiple timeout errors', 'Retry attempts'],
                'missing_data': [],
                'assumptions': ['Network was stable before'],
                'validation_steps': []
            }
        ]
        provider.health_check.return_value = True
        return provider

    def test_analyze_command_with_local_file(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test analyze command with local log file"""
        # Mock sys.argv
        test_args = ['log-analyzer', 'analyze', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock LLM provider factory
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            # Capture output
            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        assert "Analysis" in output or "analysis" in output

    def test_analyze_command_with_json_output(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test analyze command with JSON output format"""
        test_args = [
            'log-analyzer', 'analyze', sample_log_file,
            '--provider', 'openai',
            '--api-key', 'test-key',
            '--format', 'json'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        # Should be JSON format
        assert '{' in output and '}' in output

    def test_analyze_command_with_csv_output(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test analyze command with CSV output format"""
        test_args = [
            'log-analyzer', 'analyze', sample_log_file,
            '--provider', 'openai',
            '--api-key', 'test-key',
            '--format', 'csv'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        # Should be CSV format
        assert 'rank' in output or 'description' in output

    def test_analyze_command_with_output_file(self, sample_log_file, mock_llm_provider, monkeypatch, tmp_path):
        """Test analyze command writing to output file"""
        output_file = tmp_path / "output.txt"
        test_args = [
            'log-analyzer', 'analyze', sample_log_file,
            '--provider', 'openai',
            '--api-key', 'test-key',
            '--output', str(output_file)
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            exit_code = main()

        assert exit_code == 0
        assert output_file.exists()
        content = output_file.read_text()
        assert len(content) > 0

    def test_analyze_command_missing_api_key(self, sample_log_file, monkeypatch):
        """Test analyze command fails without API key"""
        test_args = ['log-analyzer', 'analyze', sample_log_file, '--provider', 'openai']
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock environment to not have API key
        with patch.dict(os.environ, {}, clear=True):
            captured_stderr = StringIO()
            with patch('sys.stderr', captured_stderr):
                exit_code = main()

        assert exit_code != 0
        error_output = captured_stderr.getvalue()
        assert 'api' in error_output.lower() or 'key' in error_output.lower()

    def test_analyze_command_invalid_log_file(self, monkeypatch):
        """Test analyze command with non-existent log file"""
        test_args = [
            'log-analyzer', 'analyze', '/nonexistent/file.log',
            '--provider', 'openai',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        captured_stderr = StringIO()
        with patch('sys.stderr', captured_stderr):
            exit_code = main()

        assert exit_code != 0
        error_output = captured_stderr.getvalue()
        assert 'file' in error_output.lower() or 'not found' in error_output.lower()

    def test_config_command_shows_current_config(self, monkeypatch):
        """Test config command displays current configuration"""
        test_args = ['log-analyzer', 'config']
        monkeypatch.setattr(sys, 'argv', test_args)

        captured_output = StringIO()
        with patch('sys.stdout', captured_output):
            exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        assert 'config' in output.lower() or 'settings' in output.lower()

    def test_version_command_shows_version(self, monkeypatch):
        """Test version command displays version"""
        test_args = ['log-analyzer', 'version']
        monkeypatch.setattr(sys, 'argv', test_args)

        captured_output = StringIO()
        with patch('sys.stdout', captured_output):
            exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        assert 'version' in output.lower() or any(char.isdigit() for char in output)

    def test_help_command(self, monkeypatch):
        """Test help command displays usage information"""
        test_args = ['log-analyzer', '--help']
        monkeypatch.setattr(sys, 'argv', test_args)

        captured_output = StringIO()
        with patch('sys.stdout', captured_output):
            with pytest.raises(SystemExit) as exc_info:
                main()

        # argparse exits with 0 for --help
        assert exc_info.value.code == 0
        output = captured_output.getvalue()
        assert 'usage' in output.lower() or 'help' in output.lower()

    def test_keyboard_interrupt_handling(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test keyboard interrupt (Ctrl+C) is handled gracefully"""
        test_args = ['log-analyzer', 'analyze', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock LLM provider to raise KeyboardInterrupt
        mock_llm_provider.analyze_logs.side_effect = KeyboardInterrupt()

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            captured_stderr = StringIO()
            with patch('sys.stderr', captured_stderr):
                exit_code = main()

        assert exit_code == 130  # Standard exit code for SIGINT
        error_output = captured_stderr.getvalue()
        assert 'interrupt' in error_output.lower() or 'cancelled' in error_output.lower()

    def test_custom_hypothesis_count(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test analyze command with custom hypothesis count"""
        test_args = [
            'log-analyzer', 'analyze', sample_log_file,
            '--provider', 'openai',
            '--api-key', 'test-key',
            '--hypotheses', '5'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        assert exit_code == 0
        # Verify generate_hypotheses was called with count=5
        mock_llm_provider.generate_hypotheses.assert_called()
        call_kwargs = mock_llm_provider.generate_hypotheses.call_args
        assert call_kwargs[1]['count'] == 5 or call_kwargs[0][1] == 5

    def test_analyze_command_llm_provider_error(self, sample_log_file, monkeypatch):
        """Test analyze command handles LLM provider error"""
        test_args = ['log-analyzer', 'analyze', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        from src.log_analyzer.core.exceptions import LLMProviderError

        mock_provider = Mock()
        mock_provider.health_check.return_value = True
        mock_provider.analyze_logs.side_effect = LLMProviderError("API error")

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_provider):
            captured_stderr = StringIO()
            with patch('sys.stderr', captured_stderr):
                exit_code = main()

        assert exit_code == 1
        error_output = captured_stderr.getvalue()
        assert 'error with llm provider' in error_output.lower()

    def test_analyze_command_analysis_error(self, sample_log_file, monkeypatch):
        """Test analyze command handles analysis error"""
        test_args = ['log-analyzer', 'analyze', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        from src.log_analyzer.core.exceptions import AnalysisError

        mock_provider = Mock()
        mock_provider.health_check.return_value = True
        mock_provider.analyze_logs.return_value = "Analysis"

        # Mock hypothesis engine to fail
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_provider):
            with patch('src.log_analyzer.analysis.hypothesis.HypothesisEngine.generate', side_effect=AnalysisError("Analysis failed")):
                captured_stderr = StringIO()
                with patch('sys.stderr', captured_stderr):
                    exit_code = main()

        assert exit_code == 1
        error_output = captured_stderr.getvalue()
        assert 'error during analysis' in error_output.lower()

    def test_analyze_command_unexpected_error(self, sample_log_file, monkeypatch):
        """Test analyze command handles unexpected errors"""
        test_args = ['log-analyzer', 'analyze', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        mock_provider = Mock()
        mock_provider.health_check.return_value = True
        mock_provider.analyze_logs.side_effect = RuntimeError("Unexpected error")

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_provider):
            captured_stderr = StringIO()
            with patch('sys.stderr', captured_stderr):
                exit_code = main()

        assert exit_code == 1
        error_output = captured_stderr.getvalue()
        assert 'unexpected error' in error_output.lower()
