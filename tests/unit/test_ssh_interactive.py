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

"""Unit tests for interactive SSH execution with sudo support."""

import pytest
import os
from unittest.mock import Mock, MagicMock, patch
from src.log_analyzer.logs.ssh_interactive import (
    SudoPromptDetector,
    InteractiveSSHExecutor
)
from src.log_analyzer.config.settings import SSHSudoSettings


class TestSudoPromptDetector:
    """Test suite for sudo password prompt detection."""

    def test_detect_sudo_password_prompt_standard_format(self):
        """Verify detection of standard '[sudo] password for user:' prompt."""
        detector = SudoPromptDetector()

        prompt = "[sudo] password for ansible:"
        assert detector.is_password_prompt(prompt) is True

    def test_detect_sudo_password_prompt_simple_password(self):
        """Verify detection of simple 'Password:' prompt."""
        detector = SudoPromptDetector()

        prompt = "Password:"
        assert detector.is_password_prompt(prompt) is True

    def test_detect_sudo_password_prompt_lowercase(self):
        """Verify detection of lowercase 'password:' prompt."""
        detector = SudoPromptDetector()

        prompt = "password:"
        assert detector.is_password_prompt(prompt) is True

    def test_detect_sudo_password_prompt_with_output(self):
        """Verify detection of prompt mixed with command output."""
        detector = SudoPromptDetector()

        output = "Executing command...\n[sudo] password for user:\n"
        assert detector.is_password_prompt(output) is True

    def test_no_false_positives_on_log_content(self):
        """Verify log content with 'password' word doesn't trigger detection."""
        detector = SudoPromptDetector()

        log_line = "Failed login: incorrect password for user admin"
        assert detector.is_password_prompt(log_line) is False

    def test_detect_incorrect_password_prompt(self):
        """Verify detection of 'Sorry, try again' prompt."""
        detector = SudoPromptDetector()

        prompt = "Sorry, try again.\n[sudo] password for user:"
        assert detector.is_incorrect_password(prompt) is True

    def test_no_incorrect_password_on_success(self):
        """Verify no false positive for incorrect password detection."""
        detector = SudoPromptDetector()

        output = "Command executed successfully"
        assert detector.is_incorrect_password(output) is False


class TestInteractiveSSHExecutor:
    """Test suite for interactive SSH command execution."""

    @pytest.fixture
    def mock_ssh_client(self):
        """Create mock SSH client."""
        client = Mock()
        transport = Mock()
        channel = Mock()

        client.get_transport.return_value = transport
        transport.open_session.return_value = channel

        # Mock channel methods
        channel.get_pty = Mock()
        channel.invoke_shell = Mock()
        channel.send = Mock()
        channel.recv = Mock(return_value=b"$ ")  # Initial shell prompt
        channel.recv_ready = Mock(return_value=False)
        channel.exit_status_ready = Mock(return_value=True)
        channel.close = Mock()

        return client, channel

    def test_execute_command_without_sudo(self, mock_ssh_client):
        """Verify non-sudo commands execute without password prompts."""
        client, channel = mock_ssh_client

        # Mock command output
        channel.recv_ready.side_effect = [True, True, False]
        channel.recv.side_effect = [
            b"$ ",  # Initial prompt
            b"Log line 1\nLog line 2\n",  # Command output
            b""
        ]

        executor = InteractiveSSHExecutor(client)
        output = executor.execute("tail -n 2 /var/log/test.log", sudo_password=None, timeout=5)

        # Verify command was sent
        channel.send.assert_called()
        assert "Log line 1" in output
        assert "Log line 2" in output

    def test_execute_command_with_sudo_password(self, mock_ssh_client):
        """Verify interactive sudo with password prompt handling."""
        client, channel = mock_ssh_client

        # Create a counter for controlling the loop
        recv_ready_count = [0]
        recv_count = [0]
        exit_status_count = [0]

        def recv_ready_side_effect():
            recv_ready_count[0] += 1
            # Return True for first 3 calls, then False
            return recv_ready_count[0] <= 3

        def recv_side_effect(size):
            recv_count[0] += 1
            outputs = [
                b"$ ",  # Initial prompt
                b"[sudo] password for ansible: ",  # Sudo prompt
                b"\nLog line 1\nLog line 2\n"  # Command output after password
            ]
            if recv_count[0] <= len(outputs):
                return outputs[recv_count[0] - 1]
            return b""

        def exit_status_ready_side_effect():
            exit_status_count[0] += 1
            # Return True after third check
            return exit_status_count[0] >= 3

        channel.recv_ready.side_effect = recv_ready_side_effect
        channel.recv.side_effect = recv_side_effect
        channel.exit_status_ready.side_effect = exit_status_ready_side_effect

        executor = InteractiveSSHExecutor(client)
        output = executor.execute(
            "sudo tail -n 2 /var/log/messages",
            sudo_password="secret123",
            timeout=5
        )

        # Verify password was sent
        calls = [str(call) for call in channel.send.call_args_list]
        assert any("secret123" in call for call in calls)
        assert "Log line 1" in output

    def test_execute_command_with_sudo_passwordless(self, mock_ssh_client):
        """Verify sudo without password (sudoers NOPASSWD) works."""
        client, channel = mock_ssh_client

        # Mock output without password prompt
        channel.recv_ready.side_effect = [True, True, False]
        channel.recv.side_effect = [
            b"$ ",  # Initial prompt
            b"Log line 1\nLog line 2\n",  # Command output (no prompt)
            b""
        ]

        executor = InteractiveSSHExecutor(client)
        output = executor.execute(
            "sudo tail -n 2 /var/log/messages",
            sudo_password=None,
            timeout=5
        )

        assert "Log line 1" in output

    def test_timeout_on_unresponsive_command(self, mock_ssh_client):
        """Verify timeout if command doesn't complete."""
        client, channel = mock_ssh_client

        # Mock channel that never completes
        channel.recv_ready.return_value = False
        channel.exit_status_ready.return_value = False

        executor = InteractiveSSHExecutor(client)

        with pytest.raises(TimeoutError, match="timed out after"):
            executor.execute("sleep 1000", timeout=1)

    def test_error_when_sudo_password_required_but_missing(self, mock_ssh_client):
        """Verify error when sudo password needed but not provided."""
        client, channel = mock_ssh_client

        # Mock sudo password prompt
        channel.recv_ready.side_effect = [True, True]
        channel.recv.side_effect = [
            b"$ ",
            b"[sudo] password for ansible: "
        ]
        channel.exit_status_ready.return_value = False

        executor = InteractiveSSHExecutor(client)

        with pytest.raises(ValueError, match="Sudo password required"):
            executor.execute(
                "sudo tail -n 10 /var/log/messages",
                sudo_password=None,
                timeout=2
            )

    def test_error_on_incorrect_sudo_password(self, mock_ssh_client):
        """Verify error when sudo password is incorrect."""
        client, channel = mock_ssh_client

        # Mock incorrect password response
        channel.recv_ready.side_effect = [True, True, True]
        channel.recv.side_effect = [
            b"$ ",
            b"[sudo] password for ansible: ",
            b"Sorry, try again.\n[sudo] password for ansible: "
        ]
        channel.exit_status_ready.return_value = False

        executor = InteractiveSSHExecutor(client)

        with pytest.raises(RuntimeError, match="Sudo password incorrect"):
            executor.execute(
                "sudo tail -n 10 /var/log/messages",
                sudo_password="wrongpassword",
                timeout=2
            )

    def test_clean_output_removes_prompts(self, mock_ssh_client):
        """Verify output cleaning removes prompts and escape codes."""
        client, channel = mock_ssh_client

        executor = InteractiveSSHExecutor(client)

        # Output with prompts and escape codes
        dirty_output = "[sudo] password for user: \nLog line 1\nLog line 2\n"
        clean = executor._clean_output(dirty_output)

        assert "[sudo]" not in clean
        assert "Log line 1" in clean
        assert "Log line 2" in clean

    def test_clean_output_removes_command_echo(self, mock_ssh_client):
        """Verify output cleaning removes command echo."""
        client, channel = mock_ssh_client

        executor = InteractiveSSHExecutor(client)

        # Output with command echo
        output_with_echo = "tail -n 10 /var/log/messages\nLog line 1\nLog line 2\n"
        clean = executor._clean_output(output_with_echo)

        # Command echo should be removed
        assert "tail" not in clean
        assert "Log line 1" in clean

    def test_clean_output_removes_ansi_codes(self, mock_ssh_client):
        """Verify output cleaning removes ANSI escape codes."""
        client, channel = mock_ssh_client

        executor = InteractiveSSHExecutor(client)

        # Output with ANSI codes
        output_with_ansi = "\x1b[32mLog line 1\x1b[0m\nLog line 2\n"
        clean = executor._clean_output(output_with_ansi)

        assert "\x1b" not in clean
        assert "Log line 1" in clean
        assert "Log line 2" in clean


class TestSSHSudoSettings:
    """Test suite for SSH sudo password configuration."""

    def test_load_server_specific_password(self):
        """Verify loading SSH_SUDO_PASSWORD_SERVERNAME from environment."""
        with patch.dict(os.environ, {
            "SSH_SUDO_PASSWORD_WEB_SERVER_01": "password123",
            "SSH_SUDO_PASSWORD_APP_SERVER_01": "password456"
        }, clear=False):
            settings = SSHSudoSettings.from_env()

            # Check passwords are loaded
            assert "web_server_01" in settings.passwords
            assert settings.passwords["web_server_01"] == "password123"
            assert settings.passwords["app_server_01"] == "password456"

    def test_load_default_password(self):
        """Verify loading SSH_SUDO_PASSWORD_DEFAULT from environment."""
        with patch.dict(os.environ, {
            "SSH_SUDO_PASSWORD_DEFAULT": "defaultpass"
        }, clear=False):
            settings = SSHSudoSettings.from_env()

            assert settings.default_password == "defaultpass"

    def test_get_password_exact_match(self):
        """Verify getting password for exact hostname match."""
        settings = SSHSudoSettings(
            passwords={"web_server_01": "password123"},
            default_password=None
        )

        password = settings.get_password("WEB_SERVER_01")
        assert password == "password123"

    def test_get_password_lowercase_match(self):
        """Verify getting password with case-insensitive match."""
        settings = SSHSudoSettings(
            passwords={"web_server_01": "password123"},
            default_password=None
        )

        password = settings.get_password("web_server_01")
        assert password == "password123"

    def test_get_password_fallback_to_default(self):
        """Verify fallback to SSH_SUDO_PASSWORD_DEFAULT when no match."""
        settings = SSHSudoSettings(
            passwords={"web_server_01": "password123"},
            default_password="fallback_password"
        )

        # Request password for non-existent server
        password = settings.get_password("db_server_01")
        assert password == "fallback_password"

    def test_get_password_returns_none_when_not_found(self):
        """Verify None returned when no password and no default."""
        settings = SSHSudoSettings(
            passwords={"web_server_01": "password123"},
            default_password=None
        )

        password = settings.get_password("unknown_server")
        assert password is None

    def test_hostname_normalization(self):
        """Verify hostname normalization removes domain and normalizes format."""
        settings = SSHSudoSettings(
            passwords={"provisioner": "password123"},
            default_password=None
        )

        # Should normalize provisioner.customized.local -> PROVISIONER
        password = settings.get_password("provisioner.customized.local")
        assert password == "password123"

    def test_hostname_with_dashes_to_underscores(self):
        """Verify hostname normalization converts dashes to underscores."""
        settings = SSHSudoSettings(
            passwords={"web_server_01": "password123"},
            default_password=None
        )

        # Should normalize web-server-01 -> WEB_SERVER_01
        password = settings.get_password("web-server-01.example.com")
        assert password == "password123"

    def test_empty_environment_variables(self):
        """Verify graceful handling of empty environment."""
        with patch.dict(os.environ, {}, clear=True):
            settings = SSHSudoSettings.from_env()

            assert settings.passwords == {}
            assert settings.default_password is None

    def test_multiple_password_entries(self):
        """Verify multiple server passwords can be configured."""
        # Clear environment first to avoid picking up real SSH_SUDO_PASSWORD_* vars
        env_vars = {k: v for k, v in os.environ.items() if not k.startswith("SSH_SUDO_PASSWORD_")}
        env_vars.update({
            "SSH_SUDO_PASSWORD_SERVER1": "pass1",
            "SSH_SUDO_PASSWORD_SERVER2": "pass2",
            "SSH_SUDO_PASSWORD_SERVER3": "pass3",
            "SSH_SUDO_PASSWORD_DEFAULT": "default"
        })

        with patch.dict(os.environ, env_vars, clear=True):
            settings = SSHSudoSettings.from_env()

            assert len(settings.passwords) == 3
            assert settings.passwords["server1"] == "pass1"
            assert settings.passwords["server2"] == "pass2"
            assert settings.passwords["server3"] == "pass3"
            assert settings.default_password == "default"
