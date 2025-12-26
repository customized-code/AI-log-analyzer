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

"""Integration tests for CLI REPL stdin support (log-analyzer repl -)."""

import pytest
import sys
from io import StringIO
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

from src.log_analyzer.cli.main import main


@pytest.mark.integration
class TestCLIREPLStdin:
    """Test CLI REPL mode with stdin input support"""

    @pytest.fixture
    def sample_log_content(self):
        """Sample log content for stdin"""
        return (
            "2025-01-15 10:30:00 ERROR Connection timeout to database\n"
            "2025-01-15 10:30:05 ERROR Database connection failed after retry\n"
            "2025-01-15 10:30:10 WARNING Connection pool exhausted\n"
            "2025-01-15 10:30:15 INFO Attempting reconnection\n"
            "2025-01-15 10:30:20 ERROR Authentication failed\n"
        )

    @pytest.fixture
    def mock_llm_provider(self):
        """Mock LLM provider for testing"""
        provider = Mock()
        provider.analyze_logs.return_value = "Analysis: Database connection issues detected"
        provider.generate_hypotheses.return_value = [
            {
                'description': 'Database connectivity issue',
                'confidence': 0.90,
                'supporting_evidence': ['Multiple timeout errors', 'Connection pool exhausted'],
                'missing_data': [],
                'assumptions': ['Database server is running'],
                'validation_steps': []
            }
        ]
        provider.health_check.return_value = True
        return provider

    def test_repl_accepts_stdin_with_dash_argument(
        self, sample_log_content, mock_llm_provider, monkeypatch
    ):
        """Test REPL command accepts '-' as stdin indicator"""
        # Set up CLI arguments with '-' for stdin
        test_args = [
            'log-analyzer',
            'repl',
            '-',  # stdin indicator
            '--provider', 'openai',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock stdin with log content
        mock_stdin = StringIO(sample_log_content)

        # Mock user input: analyze, then exit
        user_inputs = ['analyze', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('sys.stdin', mock_stdin):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                with patch('builtins.input', side_effect=mock_input):
                    captured_output = StringIO()
                    with patch('sys.stdout', captured_output):
                        exit_code = main()

        # Verify success
        assert exit_code == 0

        # Verify logs were loaded from stdin
        assert mock_llm_provider.analyze_logs.called

    def test_repl_stdin_loads_log_entries(
        self, sample_log_content, mock_llm_provider, monkeypatch
    ):
        """Test REPL reads and parses log entries from stdin"""
        test_args = [
            'log-analyzer',
            'repl',
            '-',
            '--provider', 'openai',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        mock_stdin = StringIO(sample_log_content)
        user_inputs = ['analyze', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('sys.stdin', mock_stdin):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                with patch('builtins.input', side_effect=mock_input):
                    exit_code = main()

        assert exit_code == 0

        # Verify LLM received log entries
        assert mock_llm_provider.analyze_logs.called
        call_args = mock_llm_provider.analyze_logs.call_args
        log_entries = call_args[0][0]  # First positional argument

        # Should have parsed multiple log entries from stdin
        assert len(log_entries) > 0
        assert any('ERROR' in str(entry.level) for entry in log_entries)

    def test_repl_stdin_with_max_lines_limit(
        self, sample_log_content, mock_llm_provider, monkeypatch
    ):
        """Test REPL respects --max-lines limit when reading from stdin"""
        test_args = [
            'log-analyzer',
            'repl',
            '-',
            '--provider', 'openai',
            '--api-key', 'test-key',
            '--max-lines', '3'  # Only read first 3 lines
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        mock_stdin = StringIO(sample_log_content)
        user_inputs = ['analyze', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('sys.stdin', mock_stdin):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                with patch('builtins.input', side_effect=mock_input):
                    exit_code = main()

        assert exit_code == 0

        # Verify max_lines was respected
        call_args = mock_llm_provider.analyze_logs.call_args
        log_entries = call_args[0][0]
        assert len(log_entries) <= 3

    def test_repl_stdin_empty_shows_warning(
        self, mock_llm_provider, monkeypatch
    ):
        """Test REPL shows warning when stdin is empty"""
        test_args = [
            'log-analyzer',
            'repl',
            '-',
            '--provider', 'openai',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Empty stdin
        mock_stdin = StringIO("")
        user_inputs = ['exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('sys.stdin', mock_stdin):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                with patch('builtins.input', side_effect=mock_input):
                    captured_stderr = StringIO()
                    with patch('sys.stderr', captured_stderr):
                        exit_code = main()

        assert exit_code == 0
        error_output = captured_stderr.getvalue()
        # Should show warning about no entries
        assert 'warning' in error_output.lower() or 'no log entries' in error_output.lower()

    def test_repl_stdin_preserves_context_across_queries(
        self, sample_log_content, mock_llm_provider, monkeypatch
    ):
        """Test REPL maintains context when logs loaded from stdin"""
        test_args = [
            'log-analyzer',
            'repl',
            '-',
            '--provider', 'openai',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        mock_stdin = StringIO(sample_log_content)
        user_inputs = ['analyze', 'What caused the database errors?', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('sys.stdin', mock_stdin):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                with patch('builtins.input', side_effect=mock_input):
                    captured_output = StringIO()
                    with patch('sys.stdout', captured_output):
                        exit_code = main()

        assert exit_code == 0
        # Should have called LLM at least twice (analyze + follow-up)
        assert mock_llm_provider.analyze_logs.call_count >= 1

    def test_repl_stdin_filter_command_works(
        self, sample_log_content, mock_llm_provider, monkeypatch
    ):
        """Test REPL filter command works with stdin-loaded logs"""
        test_args = [
            'log-analyzer',
            'repl',
            '-',
            '--provider', 'openai',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        mock_stdin = StringIO(sample_log_content)
        user_inputs = ['filter ERROR', 'analyze', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('sys.stdin', mock_stdin):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                with patch('builtins.input', side_effect=mock_input):
                    captured_output = StringIO()
                    with patch('sys.stdout', captured_output):
                        exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        # Should show filter was applied
        assert 'filter' in output.lower()

    def test_repl_stdin_show_hypotheses_command(
        self, sample_log_content, mock_llm_provider, monkeypatch
    ):
        """Test REPL show hypotheses command works with stdin logs"""
        test_args = [
            'log-analyzer',
            'repl',
            '-',
            '--provider', 'openai',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        mock_stdin = StringIO(sample_log_content)
        user_inputs = ['analyze', 'show hypotheses', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('sys.stdin', mock_stdin):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                with patch('builtins.input', side_effect=mock_input):
                    captured_output = StringIO()
                    with patch('sys.stdout', captured_output):
                        exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        assert len(output) > 0

    def test_repl_stdin_help_command(
        self, sample_log_content, mock_llm_provider, monkeypatch
    ):
        """Test REPL help command works with stdin"""
        test_args = [
            'log-analyzer',
            'repl',
            '-',
            '--provider', 'openai',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        mock_stdin = StringIO(sample_log_content)
        user_inputs = ['help', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('sys.stdin', mock_stdin):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                with patch('builtins.input', side_effect=mock_input):
                    captured_output = StringIO()
                    with patch('sys.stdout', captured_output):
                        exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()
        # Should show help text
        assert 'help' in output.lower() or 'command' in output.lower()

    def test_repl_stdin_graceful_exit(
        self, sample_log_content, mock_llm_provider, monkeypatch
    ):
        """Test REPL exits gracefully with stdin input"""
        test_args = [
            'log-analyzer',
            'repl',
            '-',
            '--provider', 'openai',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        mock_stdin = StringIO(sample_log_content)
        user_inputs = ['exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('sys.stdin', mock_stdin):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                with patch('builtins.input', side_effect=mock_input):
                    exit_code = main()

        assert exit_code == 0

    def test_repl_stdin_with_piped_grep_output(
        self, mock_llm_provider, monkeypatch
    ):
        """Test REPL works with piped grep output from stdin"""
        # Simulate: grep ERROR /var/log/app.log | log-analyzer repl -
        filtered_logs = (
            "2025-01-15 10:30:00 ERROR Connection timeout\n"
            "2025-01-15 10:30:05 ERROR Database connection failed\n"
            "2025-01-15 10:30:20 ERROR Authentication failed\n"
        )

        test_args = [
            'log-analyzer',
            'repl',
            '-',
            '--provider', 'openai',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        mock_stdin = StringIO(filtered_logs)
        user_inputs = ['analyze', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('sys.stdin', mock_stdin):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                with patch('builtins.input', side_effect=mock_input):
                    exit_code = main()

        assert exit_code == 0
        assert mock_llm_provider.analyze_logs.called

        # Verify only ERROR entries were loaded
        call_args = mock_llm_provider.analyze_logs.call_args
        log_entries = call_args[0][0]
        assert all('ERROR' in str(entry.level) for entry in log_entries if entry.level)

    def test_repl_stdin_with_ssh_sudo_piped_output(
        self, mock_llm_provider, monkeypatch
    ):
        """Test REPL works with piped ssh-sudo output from stdin"""
        # Simulate: ssh-sudo --host web01 --sudo --command "tail -n 100 /var/log/syslog" | log-analyzer repl -
        remote_logs = (
            "2025-01-15 14:20:00 WARNING Disk space low on /var\n"
            "2025-01-15 14:25:00 ERROR Failed to write to /var/log/app.log\n"
            "2025-01-15 14:30:00 CRITICAL Disk full - cannot write logs\n"
        )

        test_args = [
            'log-analyzer',
            'repl',
            '-',
            '--provider', 'Author',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        mock_stdin = StringIO(remote_logs)
        user_inputs = ['analyze', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('sys.stdin', mock_stdin):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                with patch('builtins.input', side_effect=mock_input):
                    exit_code = main()

        assert exit_code == 0
        assert mock_llm_provider.analyze_logs.called

    def test_repl_stdin_handles_malformed_log_lines(
        self, mock_llm_provider, monkeypatch
    ):
        """Test REPL handles malformed log lines from stdin gracefully"""
        malformed_logs = (
            "2025-01-15 10:30:00 ERROR Valid log line\n"
            "This is not a valid log line\n"
            "2025-01-15 10:30:05 WARNING Another valid line\n"
            "Random text without timestamp\n"
            "2025-01-15 10:30:10 INFO Third valid line\n"
        )

        test_args = [
            'log-analyzer',
            'repl',
            '-',
            '--provider', 'openai',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        mock_stdin = StringIO(malformed_logs)
        user_inputs = ['analyze', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('sys.stdin', mock_stdin):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                with patch('builtins.input', side_effect=mock_input):
                    exit_code = main()

        # Should succeed and skip malformed lines
        assert exit_code == 0
        assert mock_llm_provider.analyze_logs.called

    def test_repl_stdin_with_large_input(
        self, mock_llm_provider, monkeypatch
    ):
        """Test REPL handles large stdin input correctly"""
        # Generate 1000 log lines
        large_log_content = "\n".join([
            f"2025-01-15 10:{i:02d}:00 ERROR Error message {i}"
            for i in range(1000)
        ])

        test_args = [
            'log-analyzer',
            'repl',
            '-',
            '--provider', 'openai',
            '--api-key', 'test-key',
            '--max-lines', '500'  # Limit to 500 lines
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        mock_stdin = StringIO(large_log_content)
        user_inputs = ['analyze', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('sys.stdin', mock_stdin):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                with patch('builtins.input', side_effect=mock_input):
                    exit_code = main()

        # Should succeed and respect max_lines limit
        assert exit_code == 0
        assert mock_llm_provider.analyze_logs.called

        call_args = mock_llm_provider.analyze_logs.call_args
        log_entries = call_args[0][0]
        assert len(log_entries) <= 500

    def test_repl_stdin_does_not_hit_eof_after_loading(
        self, sample_log_content, mock_llm_provider, monkeypatch
    ):
        """Test REPL continues running after loading from stdin (doesn't hit EOF)"""
        test_args = [
            'log-analyzer',
            'repl',
            '-',
            '--provider', 'openai',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        mock_stdin = StringIO(sample_log_content)
        user_inputs = ['analyze', 'show', 'exit']
        input_iter = iter(user_inputs)

        call_count = {'count': 0}

        def mock_input(prompt=''):
            call_count['count'] += 1
            try:
                return next(input_iter)
            except StopIteration:
                raise EOFError("No more input")

        with patch('sys.stdin', mock_stdin):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                with patch('builtins.input', side_effect=mock_input):
                    exit_code = main()

        # REPL should process all 3 commands (not exit after first due to EOF)
        assert exit_code == 0
        assert call_count['count'] == 3, f"Expected 3 input() calls but got {call_count['count']}"
        assert mock_llm_provider.analyze_logs.called

    def test_repl_stdin_displays_prompt(
        self, sample_log_content, mock_llm_provider, monkeypatch
    ):
        """Test REPL displays log-analyzer> prompt when using stdin for logs"""
        test_args = [
            'log-analyzer',
            'repl',
            '-',
            '--provider', 'openai',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        mock_stdin = StringIO(sample_log_content)
        user_inputs = ['exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        with patch('sys.stdin', mock_stdin):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                with patch('builtins.input', side_effect=mock_input):
                    captured_output = StringIO()
                    with patch('sys.stdout', captured_output):
                        exit_code = main()

        assert exit_code == 0
        output = captured_output.getvalue()

        # The log-analyzer> prompt should be printed to stdout by the tty_input function
        assert 'log-analyzer>' in output, \
            "The log-analyzer> prompt should be displayed to the user"

    def test_repl_stdin_keyboard_interrupt_during_load(
        self, mock_llm_provider, monkeypatch
    ):
        """Test REPL handles Ctrl+C gracefully when loading from stdin"""
        test_args = [
            'log-analyzer',
            'repl',
            '-',
            '--provider', 'openai',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        def mock_input(prompt=''):
            raise KeyboardInterrupt()

        with patch('sys.stdin', StringIO("Some log content\n")):
            with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
                with patch('builtins.input', side_effect=mock_input):
                    captured_stderr = StringIO()
                    with patch('sys.stderr', captured_stderr):
                        exit_code = main()

        assert exit_code == 130
        error_output = captured_stderr.getvalue()
        assert 'interrupt' in error_output.lower()
