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

"""Integration tests for ssh-sudo CLI utility."""

import pytest
import sys
from io import StringIO
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path


@pytest.mark.integration
class TestSSHSudoUtility:
    """Test ssh-sudo CLI utility for executing sudo commands via SSH with stdio output"""

    @pytest.fixture
    def mock_ssh_client(self):
        """Mock SSH client for testing"""
        client = MagicMock()
        client.get_transport.return_value.open_session.return_value = MagicMock()
        return client

    @pytest.fixture
    def mock_interactive_executor(self):
        """Mock interactive executor for testing"""
        executor = Mock()
        executor.execute.return_value = "Log line 1\nLog line 2\nLog line 3"
        return executor

    def test_ssh_sudo_basic_command_execution(self, monkeypatch, mock_ssh_client):
        """Test basic ssh-sudo command execution with stdio output"""
        # Set up CLI arguments
        test_args = [
            'ssh-sudo',
            '--host', 'web01.example.com',
            '--user', 'ansible',
            '--ssh-key', '~/.ssh/id_rsa',
            '--command', 'tail -n 100 /var/log/messages'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock regular exec_command (non-sudo path)
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"Log line 1\nLog line 2\nLog line 3"
        mock_stdout.channel.recv_exit_status.return_value = 0
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_ssh_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            from src.log_analyzer.cli.ssh_sudo import main

            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        # Verify success
        assert exit_code == 0
        output = captured_output.getvalue()
        assert "Log line 1" in output
        assert "Log line 2" in output
        assert "Log line 3" in output

    def test_ssh_sudo_with_sudo_password_from_env(self, monkeypatch, mock_ssh_client):
        """Test ssh-sudo with sudo password loaded from environment variable"""
        # Set up environment variable for sudo password
        monkeypatch.setenv('SSH_SUDO_PASSWORD_WEB01', 'test_password')

        # Set up CLI arguments
        test_args = [
            'ssh-sudo',
            '--host', 'web01.example.com',
            '--user', 'ansible',
            '--ssh-key', '~/.ssh/id_rsa',
            '--sudo',
            '--command', 'tail -n 100 /var/log/messages'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock interactive executor
        mock_executor = Mock()
        mock_executor.execute.return_value = "Sudo output line 1\nSudo output line 2"

        # Mock SSH connection
        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            with patch('src.log_analyzer.cli.ssh_sudo.InteractiveSSHExecutor', return_value=mock_executor):
                from src.log_analyzer.cli.ssh_sudo import main

                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        # Verify executor was called with sudo password
        assert exit_code == 0
        assert mock_executor.execute.called
        call_args = mock_executor.execute.call_args
        assert call_args[1].get('sudo_password') == 'test_password'

    def test_ssh_sudo_with_default_password_fallback(self, monkeypatch, mock_ssh_client):
        """Test ssh-sudo falls back to DEFAULT password when host-specific not found"""
        # Set up only default password
        monkeypatch.setenv('SSH_SUDO_PASSWORD_DEFAULT', 'default_password')

        # Mock interactive executor
        mock_executor = Mock()
        mock_executor.execute.return_value = "Default password output"

        # Set up CLI arguments
        test_args = [
            'ssh-sudo',
            '--host', 'unknown-server.example.com',
            '--user', 'ansible',
            '--ssh-key', '~/.ssh/id_rsa',
            '--sudo',
            '--command', 'cat /var/log/secure'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            with patch('src.log_analyzer.cli.ssh_sudo.InteractiveSSHExecutor', return_value=mock_executor):
                from src.log_analyzer.cli.ssh_sudo import main

                exit_code = main()

        # Verify default password was used
        assert exit_code == 0
        call_args = mock_executor.execute.call_args
        assert call_args[1].get('sudo_password') == 'default_password'

    def test_ssh_sudo_hostname_normalization(self, monkeypatch, mock_ssh_client):
        """Test hostname normalization for environment variable lookup"""
        # Set up environment with normalized hostname
        monkeypatch.setenv('SSH_SUDO_PASSWORD_WEB_SERVER_01', 'normalized_password')

        # Mock interactive executor
        mock_executor = Mock()
        mock_executor.execute.return_value = "Normalized output"

        # Test with FQDN that should normalize to WEB_SERVER_01
        test_args = [
            'ssh-sudo',
            '--host', 'web-server-01.example.com',
            '--user', 'ansible',
            '--ssh-key', '~/.ssh/id_rsa',
            '--sudo',
            '--command', 'journalctl -u nginx -n 50'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            with patch('src.log_analyzer.cli.ssh_sudo.InteractiveSSHExecutor', return_value=mock_executor):
                from src.log_analyzer.cli.ssh_sudo import main

                exit_code = main()

        # Verify normalized hostname was used
        assert exit_code == 0
        call_args = mock_executor.execute.call_args
        assert call_args[1].get('sudo_password') == 'normalized_password'

    def test_ssh_sudo_missing_required_arguments_fails(self, monkeypatch):
        """Test ssh-sudo fails gracefully with missing required arguments"""
        # Missing --command argument
        test_args = [
            'ssh-sudo',
            '--host', 'web01.example.com',
            '--user', 'ansible',
            '--ssh-key', '~/.ssh/id_rsa'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        from src.log_analyzer.cli.ssh_sudo import main

        with pytest.raises(SystemExit) as exc_info:
            main()

        # Should exit with error code
        assert exc_info.value.code != 0

    def test_ssh_sudo_connection_failure_error_handling(self, monkeypatch, mock_ssh_client):
        """Test ssh-sudo handles SSH connection failures gracefully"""
        test_args = [
            'ssh-sudo',
            '--host', 'unreachable-host.example.com',
            '--user', 'ansible',
            '--ssh-key', '~/.ssh/id_rsa',
            '--command', 'tail -n 10 /var/log/messages'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock connection failure
        mock_ssh_client.connect.side_effect = Exception("Connection refused")

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            from src.log_analyzer.cli.ssh_sudo import main

            captured_error = StringIO()
            with patch('sys.stderr', captured_error):
                exit_code = main()

        # Should fail with non-zero exit code
        assert exit_code != 0
        error_output = captured_error.getvalue()
        assert 'connection' in error_output.lower() or 'failed' in error_output.lower()

    def test_ssh_sudo_custom_port(self, monkeypatch, mock_ssh_client):
        """Test ssh-sudo with custom SSH port"""
        # Mock regular exec_command
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"Port test output"
        mock_stdout.channel.recv_exit_status.return_value = 0
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_ssh_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        test_args = [
            'ssh-sudo',
            '--host', 'web01.example.com',
            '--port', '2222',
            '--user', 'ansible',
            '--ssh-key', '~/.ssh/id_rsa',
            '--command', 'tail -n 50 /var/log/messages'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            from src.log_analyzer.cli.ssh_sudo import main

            exit_code = main()

        # Verify port was used in connection
        assert exit_code == 0
        assert mock_ssh_client.connect.called
        call_kwargs = mock_ssh_client.connect.call_args[1]
        assert call_kwargs.get('port') == 2222

    def test_ssh_sudo_timeout_configuration(self, monkeypatch, mock_ssh_client):
        """Test ssh-sudo with custom timeout"""
        # Mock regular exec_command
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"Timeout test output"
        mock_stdout.channel.recv_exit_status.return_value = 0
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_ssh_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        test_args = [
            'ssh-sudo',
            '--host', 'web01.example.com',
            '--user', 'ansible',
            '--ssh-key', '~/.ssh/id_rsa',
            '--timeout', '60',
            '--command', 'tail -n 100 /var/log/messages'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            from src.log_analyzer.cli.ssh_sudo import main

            exit_code = main()

        # Verify timeout was passed to connection
        assert exit_code == 0
        connect_kwargs = mock_ssh_client.connect.call_args[1]
        assert connect_kwargs.get('timeout') == 60

    def test_ssh_sudo_loads_defaults_from_env(self, monkeypatch, mock_ssh_client):
        """Test ssh-sudo loads default values from environment variables"""
        # Set default environment variables
        monkeypatch.setenv('SSH_KEY_PATH', '~/.ssh/custom_key')
        monkeypatch.setenv('SSH_USERNAME', 'deploy')
        monkeypatch.setenv('SSH_TIMEOUT', '45')

        # Mock regular exec_command
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"Env defaults test output"
        mock_stdout.channel.recv_exit_status.return_value = 0
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_ssh_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        # Minimal CLI arguments (should use env defaults)
        test_args = [
            'ssh-sudo',
            '--host', 'web01.example.com',
            '--command', 'tail -n 100 /var/log/messages'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            from src.log_analyzer.cli.ssh_sudo import main

            exit_code = main()

        # Verify defaults were used
        assert exit_code == 0
        connect_kwargs = mock_ssh_client.connect.call_args[1]
        assert connect_kwargs.get('username') == 'deploy'
        assert connect_kwargs.get('timeout') == 45

    def test_ssh_sudo_help_text(self, monkeypatch):
        """Test ssh-sudo displays help text with --help"""
        test_args = ['ssh-sudo', '--help']
        monkeypatch.setattr(sys, 'argv', test_args)

        from src.log_analyzer.cli.ssh_sudo import main

        captured_output = StringIO()
        with patch('sys.stdout', captured_output):
            with pytest.raises(SystemExit) as exc_info:
                main()

        # Help should exit with 0
        assert exc_info.value.code == 0
        help_text = captured_output.getvalue()
        assert 'ssh-sudo' in help_text
        assert '--host' in help_text
        assert '--command' in help_text
        assert '--sudo' in help_text

    def test_ssh_sudo_without_sudo_flag_uses_regular_exec(self, monkeypatch, mock_ssh_client):
        """Test ssh-sudo without --sudo flag uses regular exec_command (no PTY)"""
        test_args = [
            'ssh-sudo',
            '--host', 'web01.example.com',
            '--user', 'ansible',
            '--ssh-key', '~/.ssh/id_rsa',
            '--command', 'tail -n 100 /var/log/messages'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock regular exec_command
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"Regular output\nLine 2\nLine 3"
        mock_stdout.channel.recv_exit_status.return_value = 0
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_ssh_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            from src.log_analyzer.cli.ssh_sudo import main

            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        # Should use regular exec_command, not interactive executor
        assert exit_code == 0
        assert mock_ssh_client.exec_command.called
        output = captured_output.getvalue()
        assert "Regular output" in output

    def test_ssh_sudo_prepends_sudo_to_command_when_flag_set(self, monkeypatch, mock_ssh_client):
        """Test ssh-sudo prepends 'sudo' to command when --sudo flag is set"""
        # Mock interactive executor
        mock_executor = Mock()
        mock_executor.execute.return_value = "Sudo command output"

        test_args = [
            'ssh-sudo',
            '--host', 'web01.example.com',
            '--user', 'ansible',
            '--ssh-key', '~/.ssh/id_rsa',
            '--sudo',
            '--command', 'tail -n 100 /var/log/secure'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            with patch('src.log_analyzer.cli.ssh_sudo.InteractiveSSHExecutor', return_value=mock_executor):
                from src.log_analyzer.cli.ssh_sudo import main

                exit_code = main()

        # Verify 'sudo' was prepended to command
        assert exit_code == 0
        call_args = mock_executor.execute.call_args
        command_executed = call_args[1].get('command')  # Keyword argument
        assert command_executed.startswith('sudo ')
        assert 'tail -n 100 /var/log/secure' in command_executed

    def test_ssh_sudo_loads_dotenv_for_sudo_password(self, monkeypatch, mock_ssh_client):
        """Test ssh-sudo loads .env file to get sudo password (uses project .env)"""
        # This test verifies that load_dotenv() is called by checking that
        # the password from the project's .env file is actually used
        # (In real execution, the .env file would have SSH_SUDO_PASSWORD_DEFAULT set)

        # Set up CLI arguments with sudo
        test_args = [
            'ssh-sudo',
            '--host', 'testhost.example.com',
            '--user', 'ansible',
            '--sudo',
            '--command', 'cat /var/log/secure'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock interactive executor
        mock_executor = Mock()
        mock_executor.execute.return_value = "Secure log content"

        # Track what password was passed to executor
        password_captured = {'value': None}

        def capture_password(*args, **kwargs):
            password_captured['value'] = kwargs.get('sudo_password')
            return "Secure log content"

        mock_executor.execute.side_effect = capture_password

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            with patch('src.log_analyzer.cli.ssh_sudo.InteractiveSSHExecutor', return_value=mock_executor):
                from src.log_analyzer.cli.ssh_sudo import main

                exit_code = main()

        # Verify .env was loaded and password was found
        # The password should come from the project's .env file which has SSH_SUDO_PASSWORD_DEFAULT set
        assert exit_code == 0
        assert password_captured['value'] is not None, \
            "Expected password from .env file to be loaded, but got None (load_dotenv() may not be called)"
        # The actual password value from the project's .env is @n$1B16$
        assert password_captured['value'] == '@n$1B16$', \
            f"Expected password from project .env file, got: {password_captured['value']}"

    def test_ssh_like_format_user_at_host_command(self, monkeypatch, mock_ssh_client):
        """Test SSH-like format: ssh-sudo user@host command"""
        # Set up CLI arguments in SSH-like format
        test_args = [
            'ssh-sudo',
            'ansible@web01.example.com',
            'tail -n 100 /var/log/messages'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock regular exec_command (non-sudo path)
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"Log line 1\nLog line 2\nLog line 3"
        mock_stdout.channel.recv_exit_status.return_value = 0
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_ssh_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            from src.log_analyzer.cli.ssh_sudo import main

            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        # Verify success
        assert exit_code == 0
        output = captured_output.getvalue()
        assert "Log line 1" in output

    def test_ssh_like_format_host_only_with_command(self, monkeypatch, mock_ssh_client):
        """Test SSH-like format: ssh-sudo host command (uses default user)"""
        # Set up CLI arguments with just host and command
        test_args = [
            'ssh-sudo',
            'web01.example.com',
            'tail -n 100 /var/log/messages'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock regular exec_command
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"Log output"
        mock_stdout.channel.recv_exit_status.return_value = 0
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_ssh_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            from src.log_analyzer.cli.ssh_sudo import main

            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        # Verify success
        assert exit_code == 0
        assert "Log output" in captured_output.getvalue()

    def test_ssh_like_format_with_sudo_switch(self, monkeypatch, mock_ssh_client):
        """Test SSH-like format with --sudo switch: ssh-sudo --sudo user@host command"""
        # Set sudo password
        monkeypatch.setenv('SSH_SUDO_PASSWORD_DEFAULT', 'test_password')

        test_args = [
            'ssh-sudo',
            '--sudo',
            'ansible@web01.example.com',
            'cat /var/log/secure'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock interactive executor for sudo
        mock_executor = Mock()
        mock_executor.execute.return_value = "Secure log content"

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            with patch('src.log_analyzer.cli.ssh_sudo.InteractiveSSHExecutor', return_value=mock_executor):
                from src.log_analyzer.cli.ssh_sudo import main

                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        assert exit_code == 0
        assert "Secure log content" in captured_output.getvalue()

    def test_ssh_like_format_with_port_option(self, monkeypatch, mock_ssh_client):
        """Test SSH-like format with --port option: ssh-sudo --port 2222 user@host command"""
        test_args = [
            'ssh-sudo',
            '--port', '2222',
            'ansible@web01.example.com',
            'uptime'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock regular exec_command
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"uptime output"
        mock_stdout.channel.recv_exit_status.return_value = 0
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_ssh_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            from src.log_analyzer.cli.ssh_sudo import main

            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        assert exit_code == 0
        # Verify the connection was made with port 2222
        mock_ssh_client.connect.assert_called_once()
        call_kwargs = mock_ssh_client.connect.call_args.kwargs
        assert call_kwargs['port'] == 2222

    def test_ssh_like_format_multi_word_command(self, monkeypatch, mock_ssh_client):
        """Test SSH-like format with multi-word command: ssh-sudo user@host -- ls -la /var/log"""
        # Use -- to separate options from command with arguments starting with -
        test_args = [
            'ssh-sudo',
            'ansible@web01.example.com',
            '--',
            'ls', '-la', '/var/log'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock regular exec_command
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"file listing"
        mock_stdout.channel.recv_exit_status.return_value = 0
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_ssh_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            from src.log_analyzer.cli.ssh_sudo import main

            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        assert exit_code == 0
        # Verify command was assembled correctly
        mock_ssh_client.exec_command.assert_called_once()
        executed_command = mock_ssh_client.exec_command.call_args[0][0]
        assert executed_command == 'ls -la /var/log'

    def test_short_switch_port(self, monkeypatch, mock_ssh_client):
        """Test short switch -p for port: ssh-sudo -p 2222 user@host command"""
        test_args = [
            'ssh-sudo',
            '-p', '2222',
            'ansible@web01.example.com',
            'uptime'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock regular exec_command
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"uptime output"
        mock_stdout.channel.recv_exit_status.return_value = 0
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_ssh_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            from src.log_analyzer.cli.ssh_sudo import main

            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        assert exit_code == 0
        # Verify the connection was made with port 2222
        mock_ssh_client.connect.assert_called_once()
        call_kwargs = mock_ssh_client.connect.call_args.kwargs
        assert call_kwargs['port'] == 2222

    def test_short_switch_user(self, monkeypatch, mock_ssh_client):
        """Test short switch -u for user: ssh-sudo -u ansible host command"""
        test_args = [
            'ssh-sudo',
            '-u', 'ansible',
            'web01.example.com',
            'whoami'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock regular exec_command
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"ansible"
        mock_stdout.channel.recv_exit_status.return_value = 0
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_ssh_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            from src.log_analyzer.cli.ssh_sudo import main

            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        assert exit_code == 0
        # Verify the connection was made with user ansible
        mock_ssh_client.connect.assert_called_once()
        call_kwargs = mock_ssh_client.connect.call_args.kwargs
        assert call_kwargs['username'] == 'ansible'

    def test_short_switch_timeout(self, monkeypatch, mock_ssh_client):
        """Test short switch -t for timeout: ssh-sudo -t 60 user@host command"""
        test_args = [
            'ssh-sudo',
            '-t', '60',
            'ansible@web01.example.com',
            'uptime'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock regular exec_command
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"uptime output"
        mock_stdout.channel.recv_exit_status.return_value = 0
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_ssh_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            from src.log_analyzer.cli.ssh_sudo import main

            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        assert exit_code == 0
        # Verify the connection was made with timeout 60
        mock_ssh_client.connect.assert_called_once()
        call_kwargs = mock_ssh_client.connect.call_args.kwargs
        assert call_kwargs['timeout'] == 60

    def test_combined_short_switches(self, monkeypatch, mock_ssh_client):
        """Test multiple short switches: ssh-sudo -p 2222 -u ansible -t 60 host command"""
        test_args = [
            'ssh-sudo',
            '-p', '2222',
            '-u', 'ansible',
            '-t', '60',
            'web01.example.com',
            'uptime'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock regular exec_command
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"uptime output"
        mock_stdout.channel.recv_exit_status.return_value = 0
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_ssh_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        with patch('paramiko.SSHClient', return_value=mock_ssh_client):
            from src.log_analyzer.cli.ssh_sudo import main

            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        assert exit_code == 0
        # Verify all parameters were applied
        mock_ssh_client.connect.assert_called_once()
        call_kwargs = mock_ssh_client.connect.call_args.kwargs
        assert call_kwargs['port'] == 2222
        assert call_kwargs['username'] == 'ansible'
        assert call_kwargs['timeout'] == 60
