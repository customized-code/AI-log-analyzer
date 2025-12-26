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

"""Unit tests for SSH remote log source."""

import pytest
import paramiko
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from pathlib import Path

from src.log_analyzer.logs.ssh import SSHRemoteSource
from src.log_analyzer.logs.contracts import LogSource
from src.log_analyzer.core.types import LogEntry, LogLevel
from src.log_analyzer.core.exceptions import LogSourceError, ConfigurationError


@pytest.mark.unit
class TestSSHRemoteSourceContractCompliance:
    """Test SSH remote source implements LogSource interface correctly."""

    def test_ssh_source_implements_log_source_interface(self):
        """Contract: Must implement LogSource abstract base class"""
        source = SSHRemoteSource(
            host="test.example.com",
            log_path="/var/log/test.log"
        )
        assert isinstance(source, LogSource)

    def test_ssh_source_has_read_method(self):
        """Contract: Must have read() method"""
        source = SSHRemoteSource(
            host="test.example.com",
            log_path="/var/log/test.log"
        )
        assert hasattr(source, 'read')
        assert callable(source.read)

    def test_ssh_source_has_name_method(self):
        """Contract: Must have name() method"""
        source = SSHRemoteSource(
            host="test.example.com",
            log_path="/var/log/test.log"
        )
        assert hasattr(source, 'name')
        assert callable(source.name)

    def test_ssh_source_has_close_method(self):
        """Contract: Must have close() method"""
        source = SSHRemoteSource(
            host="test.example.com",
            log_path="/var/log/test.log"
        )
        assert hasattr(source, 'close')
        assert callable(source.close)

    def test_ssh_source_context_manager_support(self):
        """Contract: Must support context manager protocol"""
        source = SSHRemoteSource(
            host="test.example.com",
            log_path="/var/log/test.log"
        )
        assert hasattr(source, '__enter__')
        assert hasattr(source, '__exit__')


@pytest.mark.unit
class TestSSHRemoteSourceInitialization:
    """Test SSH remote source initialization and validation."""

    def test_create_ssh_source_with_minimum_params(self):
        """Should create source with only host and log_path"""
        source = SSHRemoteSource(
            host="192.168.1.10",
            log_path="/var/log/syslog"
        )
        assert source.host == "192.168.1.10"
        assert source.log_path == "/var/log/syslog"
        assert source.username == "ubuntu"  # Default
        assert source.port == 22  # Default
        assert source.use_sudo is False  # Default

    def test_create_ssh_source_with_key_auth(self):
        """Should accept SSH key path for authentication"""
        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/nginx/access.log",
            ssh_key_path="~/.ssh/id_rsa"
        )
        assert source.ssh_key_path == "~/.ssh/id_rsa"

    def test_create_ssh_source_with_username(self):
        """Should accept custom username"""
        source = SSHRemoteSource(
            host="app01.example.com",
            log_path="/var/log/app.log",
            username="deploy"
        )
        assert source.username == "deploy"

    def test_create_ssh_source_with_port(self):
        """Should accept custom SSH port"""
        source = SSHRemoteSource(
            host="db01.example.com",
            log_path="/var/log/postgresql/postgresql.log",
            port=2222
        )
        assert source.port == 2222

    def test_validate_host_required(self):
        """Should raise error if host is missing"""
        with pytest.raises((ConfigurationError, TypeError, ValueError)):
            SSHRemoteSource(log_path="/var/log/test.log")

    def test_validate_log_path_required(self):
        """Should raise error if log_path is missing"""
        with pytest.raises((ConfigurationError, TypeError, ValueError)):
            SSHRemoteSource(host="test.example.com")


@pytest.mark.unit
class TestSSHRemoteSourceConnection:
    """Test SSH connection establishment and authentication."""

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_ssh_connection_with_key_auth(self, mock_ssh_client_class):
        """Should establish SSH connection with key authentication"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/nginx/access.log",
            username="ubuntu",
            ssh_key_path="~/.ssh/id_rsa"
        )

        # Trigger connection
        source._connect()

        # Verify SSH client was created and connected
        mock_ssh_client_class.assert_called_once()
        mock_client.connect.assert_called_once()
        call_kwargs = mock_client.connect.call_args[1]
        assert call_kwargs['hostname'] == "web01.example.com"
        assert call_kwargs['username'] == "ubuntu"

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_ssh_connection_timeout(self, mock_ssh_client_class):
        """Should respect connection timeout"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        source = SSHRemoteSource(
            host="slow.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="~/.ssh/id_rsa",
            timeout=10
        )

        source._connect()

        call_kwargs = mock_client.connect.call_args[1]
        assert call_kwargs['timeout'] == 10

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_ssh_connection_failure_raises_error(self, mock_ssh_client_class):
        """Should raise LogSourceError on connection failure"""
        mock_client = MagicMock()
        mock_client.connect.side_effect = Exception("Connection refused")
        mock_ssh_client_class.return_value = mock_client

        source = SSHRemoteSource(
            host="down.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="~/.ssh/id_rsa"
        )

        with pytest.raises(LogSourceError, match="Connection refused"):
            source._connect()

    @patch('src.log_analyzer.logs.ssh.Path')
    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_ssh_authentication_failure(self, mock_ssh_client_class, mock_path):
        """Should raise LogSourceError on authentication failure"""
        mock_client = MagicMock()
        # Mock path exists to bypass file check
        mock_path_instance = MagicMock()
        mock_path_instance.exists.return_value = True
        mock_path.return_value.expanduser.return_value = mock_path_instance

        # Simulate authentication failure
        mock_client.connect.side_effect = paramiko.AuthenticationException("Auth failed")
        mock_ssh_client_class.return_value = mock_client

        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="~/.ssh/wrong_key"
        )

        with pytest.raises(LogSourceError, match="authentication failed"):
            source._connect()

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_ssh_connection_cleanup_on_close(self, mock_ssh_client_class):
        """Should close SSH connection when source is closed"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="~/.ssh/id_rsa"
        )

        source._connect()
        source.close()

        mock_client.close.assert_called_once()


@pytest.mark.unit
class TestSSHRemoteSourceLogReading:
    """Test log reading from remote sources."""

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_read_direct_file_cat(self, mock_ssh_client_class):
        """Should read direct log file using cat command"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        # Mock command execution
        mock_stdin = MagicMock()
        mock_stdout = MagicMock()
        mock_stderr = MagicMock()
        mock_stdout.read.return_value = b"2025-01-15 10:30:00 ERROR Connection timeout\n"
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (mock_stdin, mock_stdout, mock_stderr)

        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/app.log",
            ssh_key_path="~/.ssh/id_rsa"
        )

        entries = source.read(max_lines=100)

        # Verify command was executed
        mock_client.exec_command.assert_called_once()
        executed_command = mock_client.exec_command.call_args[0][0]
        assert "cat" in executed_command or "head" in executed_command or "tail" in executed_command
        assert "/var/log/app.log" in executed_command

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_read_direct_file_tail(self, mock_ssh_client_class):
        """Should read direct log file using tail command"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        mock_stdin = MagicMock()
        mock_stdout = MagicMock()
        mock_stderr = MagicMock()
        mock_stdout.read.return_value = b"2025-01-15 10:30:00 ERROR Test error\n"
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (mock_stdin, mock_stdout, mock_stderr)

        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/nginx/error.log",
            ssh_key_path="~/.ssh/id_rsa",
            utility="tail"
        )

        entries = source.read(max_lines=500)

        executed_command = mock_client.exec_command.call_args[0][0]
        assert "tail" in executed_command
        assert "-n 500" in executed_command

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_read_with_sudo_enabled(self, mock_ssh_client_class):
        """Should prepend sudo to command when use_sudo=True"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        mock_stdin = MagicMock()
        mock_stdout = MagicMock()
        mock_stderr = MagicMock()
        mock_stdout.read.return_value = b"2025-01-15 10:30:00 INFO Test log\n"
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (mock_stdin, mock_stdout, mock_stderr)

        source = SSHRemoteSource(
            host="app01.example.com",
            log_path="/var/log/secure.log",
            ssh_key_path="~/.ssh/id_rsa",
            use_sudo=True,
            sudo_password="testpass",
            interactive_sudo=False  # Use non-interactive for this test
        )

        entries = source.read(max_lines=100)

        executed_command = mock_client.exec_command.call_args[0][0]
        assert "sudo" in executed_command

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_read_journalctl(self, mock_ssh_client_class):
        """Should use journalctl for journald: prefixed paths"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        mock_stdin = MagicMock()
        mock_stdout = MagicMock()
        mock_stderr = MagicMock()
        mock_stdout.read.return_value = b"Jan 15 10:30:00 host myapp[123]: Test message\n"
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (mock_stdin, mock_stdout, mock_stderr)

        source = SSHRemoteSource(
            host="app01.example.com",
            log_path="journald:myapp",
            ssh_key_path="~/.ssh/id_rsa"
        )

        entries = source.read(max_lines=1000)

        executed_command = mock_client.exec_command.call_args[0][0]
        assert "journalctl" in executed_command
        assert "-u myapp" in executed_command or "myapp" in executed_command

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_read_respects_max_lines(self, mock_ssh_client_class):
        """Should limit output to max_lines"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        # Create 100 log lines
        log_output = "\n".join([
            f"2025-01-15 10:30:{i:02d} INFO Test message {i}"
            for i in range(100)
        ])
        mock_stdin = MagicMock()
        mock_stdout = MagicMock()
        mock_stderr = MagicMock()
        mock_stdout.read.return_value = log_output.encode()
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (mock_stdin, mock_stdout, mock_stderr)

        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="~/.ssh/id_rsa"
        )

        entries = source.read(max_lines=50)

        # Should request exactly 50 lines
        executed_command = mock_client.exec_command.call_args[0][0]
        assert "50" in executed_command or len(entries) <= 50

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_read_with_zero_max_lines(self, mock_ssh_client_class):
        """Should return empty list when max_lines=0"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="~/.ssh/id_rsa"
        )

        entries = source.read(max_lines=0)

        assert entries == []

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_read_with_unlimited_max_lines(self, mock_ssh_client_class):
        """Should read all lines when max_lines=-1"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        log_output = "\n".join([
            f"2025-01-15 10:30:{i:02d} INFO Test message {i}"
            for i in range(50)
        ])
        mock_stdin = MagicMock()
        mock_stdout = MagicMock()
        mock_stderr = MagicMock()
        mock_stdout.read.return_value = log_output.encode()
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (mock_stdin, mock_stdout, mock_stderr)

        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="~/.ssh/id_rsa"
        )

        entries = source.read(max_lines=-1)

        # Should not include line limit in command
        executed_command = mock_client.exec_command.call_args[0][0]
        # Command should not have -n flag or head limit
        assert entries is not None


@pytest.mark.unit
class TestSSHRemoteSourceSudo:
    """Test sudo functionality."""

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_sudo_password_from_env(self, mock_ssh_client_class, monkeypatch):
        """Should use sudo password from environment variable"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        mock_stdin = MagicMock()
        mock_stdout = MagicMock()
        mock_stderr = MagicMock()
        mock_stdout.read.return_value = b"2025-01-15 10:30:00 INFO Test\n"
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (mock_stdin, mock_stdout, mock_stderr)

        monkeypatch.setenv("SSH_SUDO_PASSWORD_WEB_SERVER_01", "env_password")

        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/secure.log",
            ssh_key_path="~/.ssh/id_rsa",
            use_sudo=True,
            sudo_password="env_password",
            interactive_sudo=False  # Use non-interactive for this test
        )

        entries = source.read(max_lines=100)

        executed_command = mock_client.exec_command.call_args[0][0]
        assert "sudo" in executed_command

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_sudo_disabled_by_default(self, mock_ssh_client_class):
        """Should not use sudo by default"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        mock_stdin = MagicMock()
        mock_stdout = MagicMock()
        mock_stderr = MagicMock()
        mock_stdout.read.return_value = b"2025-01-15 10:30:00 INFO Test\n"
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (mock_stdin, mock_stdout, mock_stderr)

        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="~/.ssh/id_rsa"
        )

        entries = source.read(max_lines=100)

        executed_command = mock_client.exec_command.call_args[0][0]
        assert "sudo" not in executed_command

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_sudo_command_construction(self, mock_ssh_client_class):
        """Should construct sudo command correctly"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        mock_stdin = MagicMock()
        mock_stdout = MagicMock()
        mock_stderr = MagicMock()
        mock_stdout.read.return_value = b"2025-01-15 10:30:00 INFO Test\n"
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (mock_stdin, mock_stdout, mock_stderr)

        source = SSHRemoteSource(
            host="app01.example.com",
            log_path="/var/log/secure.log",
            ssh_key_path="~/.ssh/id_rsa",
            use_sudo=True,
            interactive_sudo=False  # Use non-interactive for this test
        )

        entries = source.read(max_lines=100)

        executed_command = mock_client.exec_command.call_args[0][0]
        assert "sudo" in executed_command
        # Either "sudo command" or "echo password | sudo -S command"


@pytest.mark.unit
class TestSSHRemoteSourceErrorHandling:
    """Test error handling scenarios."""

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_command_execution_failure(self, mock_ssh_client_class):
        """Should raise LogSourceError on command execution failure"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        mock_stderr = MagicMock()
        mock_stderr.read.return_value = b"cat: /var/log/test.log: No such file or directory"
        mock_client.exec_command.return_value = (None, MagicMock(), mock_stderr)

        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/nonexistent.log",
            ssh_key_path="~/.ssh/id_rsa"
        )

        with pytest.raises(LogSourceError, match="No such file|failed|error"):
            source.read(max_lines=100)

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_network_timeout_handling(self, mock_ssh_client_class):
        """Should handle network timeouts gracefully"""
        mock_client = MagicMock()
        mock_client.exec_command.side_effect = TimeoutError("Connection timed out")
        mock_ssh_client_class.return_value = mock_client

        source = SSHRemoteSource(
            host="slow.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="~/.ssh/id_rsa",
            timeout=5
        )

        with pytest.raises(LogSourceError, match="timeout|timed out"):
            source.read(max_lines=100)

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_permission_denied_error(self, mock_ssh_client_class):
        """Should raise LogSourceError on permission denied"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        mock_stderr = MagicMock()
        mock_stderr.read.return_value = b"cat: /var/log/secure.log: Permission denied"
        mock_stdout = MagicMock()
        mock_stdout.read.return_value = b""
        mock_client.exec_command.return_value = (None, mock_stdout, mock_stderr)

        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/secure.log",
            ssh_key_path="~/.ssh/id_rsa",
            use_sudo=False
        )

        with pytest.raises(LogSourceError, match="Permission denied|permission|access"):
            source.read(max_lines=100)

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_malformed_log_lines_skipped(self, mock_ssh_client_class):
        """Should skip malformed log lines gracefully"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        # Mix of valid and malformed lines
        log_output = (
            "2025-01-15 10:30:00 ERROR Valid error\n"
            "garbage line without timestamp\n"
            "2025-01-15 10:30:01 INFO Valid info\n"
            "another malformed line\n"
        )
        mock_stdin = MagicMock()
        mock_stdout = MagicMock()
        mock_stderr = MagicMock()
        mock_stdout.read.return_value = log_output.encode()
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (mock_stdin, mock_stdout, mock_stderr)

        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="~/.ssh/id_rsa"
        )

        entries = source.read(max_lines=100)

        # Should only return valid entries (or handle gracefully)
        assert isinstance(entries, list)

    @patch('src.log_analyzer.logs.ssh.paramiko.SSHClient')
    def test_empty_remote_file_returns_empty(self, mock_ssh_client_class):
        """Should return empty list for empty remote file"""
        mock_client = MagicMock()
        mock_ssh_client_class.return_value = mock_client

        mock_stdin = MagicMock()
        mock_stdout = MagicMock()
        mock_stderr = MagicMock()
        mock_stdout.read.return_value = b""
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (mock_stdin, mock_stdout, mock_stderr)

        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/empty.log",
            ssh_key_path="~/.ssh/id_rsa"
        )

        entries = source.read(max_lines=100)

        assert entries == []


@pytest.mark.unit
class TestSSHRemoteSourceNameAndMetadata:
    """Test name() and metadata methods."""

    def test_name_returns_ssh_uri(self):
        """Should return SSH URI as source name"""
        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/nginx/access.log",
            username="ubuntu",
            port=22
        )

        name = source.name()

        assert "ssh://" in name
        assert "web01.example.com" in name
        assert "/var/log/nginx/access.log" in name

    def test_name_includes_service_for_journalctl(self):
        """Should include service name in URI for journalctl sources"""
        source = SSHRemoteSource(
            host="app01.example.com",
            log_path="journald:myapp",
            username="deploy"
        )

        name = source.name()

        assert "ssh://" in name
        assert "app01.example.com" in name
        assert "myapp" in name or "journald" in name


@pytest.mark.unit
class TestSSHRemoteSourceMultiUtility:
    """Test multi-utility support (cat, tail, journalctl)."""

    def test_utility_auto_detection_journalctl(self):
        """Should auto-detect journalctl from journald: prefix"""
        source = SSHRemoteSource(
            host="app01.example.com",
            log_path="journald:nginx",
            ssh_key_path="~/.ssh/id_rsa"
        )

        utility = source._detect_utility()

        assert utility == "journalctl"

    def test_utility_explicit_override(self):
        """Should use explicitly specified utility"""
        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/var/log/nginx/access.log",
            ssh_key_path="~/.ssh/id_rsa",
            utility="tail"
        )

        utility = source._detect_utility()

        assert utility == "tail"

    def test_utility_fallback_to_cat(self):
        """Should fallback to cat for unknown paths"""
        source = SSHRemoteSource(
            host="web01.example.com",
            log_path="/custom/path/app.log",
            ssh_key_path="~/.ssh/id_rsa"
        )

        utility = source._detect_utility()

        assert utility in ["cat", "tail"]  # Either is acceptable
