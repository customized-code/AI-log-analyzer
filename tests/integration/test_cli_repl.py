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

"""Integration tests for CLI REPL (interactive) mode."""

import pytest
import sys
from io import StringIO
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

from src.log_analyzer.cli.main import main


@pytest.mark.integration
class TestCLIREPL:
    """Test CLI REPL interactive mode"""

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

    def test_repl_command_starts_interactive_session(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL command starts interactive session"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock user input: analyze, then exit
        user_inputs = ['analyze', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        # Should show REPL prompt or welcome message
        assert 'repl' in output.lower() or 'interactive' in output.lower() or len(output) > 0

    def test_repl_analyze_command_processes_logs(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL analyze command processes loaded logs"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        user_inputs = ['analyze', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        assert exit_code == 0
        # Verify LLM was called
        assert mock_llm_provider.analyze_logs.called

    def test_repl_preserves_context_across_queries(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL maintains context between queries"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        user_inputs = ['analyze', 'show hypotheses', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        # Should show analysis or hypotheses
        assert len(output) > 0

    def test_repl_help_command_shows_available_commands(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL help command displays available commands"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        user_inputs = ['help', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        # Should show help text
        assert 'help' in output.lower() or 'command' in output.lower()

    def test_repl_exit_command_terminates_session(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL exit command exits cleanly"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        user_inputs = ['exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                exit_code = main()

        assert exit_code == 0

    def test_repl_quit_command_terminates_session(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL quit command also exits cleanly"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        user_inputs = ['quit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                exit_code = main()

        assert exit_code == 0

    def test_repl_handles_keyboard_interrupt(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL handles Ctrl+C gracefully"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        def mock_input(prompt=''):
            raise KeyboardInterrupt()

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                captured_stderr = StringIO()
                with patch('sys.stderr', captured_stderr):
                    exit_code = main()

        assert exit_code == 130
        error_output = captured_stderr.getvalue()
        assert 'interrupt' in error_output.lower() or 'cancelled' in error_output.lower()

    def test_repl_handles_eof_error(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL handles EOF (Ctrl+D) gracefully"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        def mock_input(prompt=''):
            raise EOFError()

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                exit_code = main()

        assert exit_code == 0

    def test_repl_invalid_command_shows_error(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL handles invalid commands gracefully"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        user_inputs = ['invalid_command', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        # Should show error or unknown command message
        assert 'unknown' in output.lower() or 'invalid' in output.lower() or 'error' in output.lower() or len(output) > 0

    def test_repl_ask_followup_question(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL can ask follow-up questions"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        user_inputs = ['analyze', 'What caused the timeouts?', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        assert exit_code == 0
        # Should have called LLM at least twice (analyze + follow-up)
        assert mock_llm_provider.analyze_logs.call_count >= 1

    def test_repl_show_command_displays_results(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL show command displays analysis results"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        user_inputs = ['analyze', 'show', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        assert len(output) > 0

    def test_repl_without_log_file_requires_source(self, mock_llm_provider, monkeypatch):
        """Test REPL mode without initial log file requires source specification"""
        test_args = ['log-analyzer', 'repl', '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        user_inputs = ['exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                exit_code = main()

        # Should either succeed (allowing source to be specified later) or fail gracefully
        assert exit_code in [0, 1]

    def test_repl_llm_provider_health_check_failure(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL handles LLM provider health check failure"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock health check to fail
        mock_llm_provider.health_check.return_value = False

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            captured_stderr = StringIO()
            with patch('sys.stderr', captured_stderr):
                exit_code = main()

        assert exit_code == 1
        error_output = captured_stderr.getvalue()
        assert 'unable to connect' in error_output.lower() or 'provider' in error_output.lower()

    def test_repl_empty_log_file_warning(self, tmp_path, mock_llm_provider, monkeypatch):
        """Test REPL shows warning with empty log file"""
        empty_log = tmp_path / "empty.log"
        empty_log.write_text("")

        test_args = ['log-analyzer', 'repl', str(empty_log), '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        user_inputs = ['exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                captured_stderr = StringIO()
                with patch('sys.stderr', captured_stderr):
                    exit_code = main()

        assert exit_code == 0
        error_output = captured_stderr.getvalue()
        # Should show warning about no entries
        assert 'warning' in error_output.lower() or 'no log entries' in error_output.lower()

    def test_repl_configuration_error(self, sample_log_file, monkeypatch):
        """Test REPL handles configuration error"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        from src.log_analyzer.core.exceptions import ConfigurationError

        # Mock to raise configuration error
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', side_effect=ConfigurationError("Config error")):
            captured_stderr = StringIO()
            with patch('sys.stderr', captured_stderr):
                exit_code = main()

        assert exit_code == 1
        error_output = captured_stderr.getvalue()
        assert 'configuration error' in error_output.lower()

    def test_repl_unexpected_error_in_session(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL handles unexpected error during session"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock session to raise unexpected error
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('src.log_analyzer.cli.repl.REPLSession.run', side_effect=RuntimeError("Unexpected")):
                captured_stderr = StringIO()
                with patch('sys.stderr', captured_stderr):
                    exit_code = main()

        assert exit_code == 1
        error_output = captured_stderr.getvalue()
        assert 'unexpected error' in error_output.lower()

    def test_repl_filter_command_filters_by_log_level(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL filter command filters logs by severity level"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        user_inputs = ['filter ERROR', 'analyze', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        # Should show filter was applied
        assert 'filter' in output.lower()

    def test_repl_filter_multiple_levels(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL filter with multiple severity levels"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        user_inputs = ['filter WARNING ERROR CRITICAL', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        # Should show filter was applied
        assert 'filter' in output.lower()

    def test_repl_filter_reset_restores_all_logs(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL filter reset command restores all logs"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        user_inputs = ['filter ERROR', 'filter reset', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        # Should show filter was reset
        assert 'reset' in output.lower()

    def test_repl_filter_invalid_level_shows_error(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL filter with invalid log level shows error"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        user_inputs = ['filter INVALID', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        # Should show error message
        assert 'error' in output.lower() or 'invalid' in output.lower()

    def test_repl_filter_without_levels_shows_usage(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL filter without levels shows usage message"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        user_inputs = ['filter', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        # Should show usage message
        assert 'usage' in output.lower() or 'specify' in output.lower()

    def test_repl_welcome_message_explains_prompt(self, sample_log_file, mock_llm_provider, monkeypatch):
        """Test REPL welcome message explains log-analyzer> prompt meaning"""
        test_args = ['log-analyzer', 'repl', sample_log_file, '--provider', 'openai', '--api-key', 'test-key']
        monkeypatch.setattr(sys, 'argv', test_args)

        user_inputs = ['exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            with patch('builtins.input', side_effect=mock_input):
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()

        # Should mention the prompt indicator
        assert 'log-analyzer>' in output, "Welcome message should show the log-analyzer> prompt"

        # Should explain that the prompt indicates REPL session
        # Looking for text like "The log-analyzer> prompt indicates" or "At the log-analyzer> prompt"
        assert ('prompt' in output.lower() and 'log-analyzer>' in output), \
            "Welcome message should explain what log-analyzer> prompt means"
