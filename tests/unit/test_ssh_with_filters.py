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

"""Tests for SSHRemoteSource with filter integration."""

import pytest
from unittest.mock import Mock, patch, MagicMock


class TestSSHRemoteSourceWithFilters:
    """Test suite for SSHRemoteSource with filter integration."""

    @patch('paramiko.SSHClient')
    @patch('pathlib.Path.exists', return_value=True)
    def test_ssh_source_no_filters(self, mock_path_exists, mock_ssh_class):
        """SSHRemoteSource without filters should return all valid log entries."""
        from src.log_analyzer.logs.ssh import SSHRemoteSource

        # Mock SSH client
        mock_client = Mock()
        mock_ssh_class.return_value = mock_client

        # Mock command execution
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"2025-01-15 10:00:00 ERROR Connection failed\n2025-01-15 10:01:00 INFO Retrying\n"
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        # Create source without filters
        source = SSHRemoteSource(
            host="test.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="/fake/key",
            interactive_sudo=False
        )

        entries = source.read()
        source.close()

        assert len(entries) == 2

    @patch('paramiko.SSHClient')
    @patch('pathlib.Path.exists', return_value=True)
    def test_ssh_source_with_regex_filter(self, mock_path_exists, mock_ssh_class):
        """SSHRemoteSource with RegexFilter should filter parsed lines."""
        from src.log_analyzer.logs.ssh import SSHRemoteSource
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        # Mock SSH client
        mock_client = Mock()
        mock_ssh_class.return_value = mock_client

        # Mock command execution
        mock_stdout = Mock()
        mock_stdout.read.return_value = (
            b"2025-01-15 10:00:00 ERROR Connection failed\n"
            b"2025-01-15 10:01:00 INFO Retrying\n"
            b"2025-01-15 10:02:00 ERROR Timeout\n"
        )
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        # Create filter
        filter_obj = RegexFilter(include_patterns=["ERROR"])

        # Create source with filter
        source = SSHRemoteSource(
            host="test.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="/fake/key",
            filters=[filter_obj],
            interactive_sudo=False
        )

        entries = source.read()
        source.close()

        # Should only get ERROR lines
        assert len(entries) == 2
        from src.log_analyzer.core.types import LogLevel
        assert all(entry.level == LogLevel.ERROR for entry in entries)

    @patch('paramiko.SSHClient')
    @patch('pathlib.Path.exists', return_value=True)
    def test_ssh_source_with_command_filter_injected_into_pipeline(self, mock_path_exists, mock_ssh_class):
        """SSHRemoteSource with CommandFilter should inject command into SSH pipeline."""
        from src.log_analyzer.logs.ssh import SSHRemoteSource
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        # Mock SSH client
        mock_client = Mock()
        mock_ssh_class.return_value = mock_client

        # Mock command execution
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"2025-01-15 10:00:00 ERROR Connection failed\n"
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        # Create CommandFilter
        filter_obj = CommandFilter(command="grep ERROR")

        # Create source with CommandFilter
        source = SSHRemoteSource(
            host="test.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="/fake/key",
            filters=[filter_obj],
            interactive_sudo=False
        )

        entries = source.read()
        source.close()

        # Verify command was injected
        executed_command = mock_client.exec_command.call_args[0][0]
        assert "grep ERROR" in executed_command
        assert "tail" in executed_command or "cat" in executed_command

    @patch('paramiko.SSHClient')
    @patch('pathlib.Path.exists', return_value=True)
    def test_ssh_source_with_multiple_filters_mixed(self, mock_path_exists, mock_ssh_class):
        """SSHRemoteSource with CommandFilter + RegexFilter should use both."""
        from src.log_analyzer.logs.ssh import SSHRemoteSource
        from src.log_analyzer.logs.filters.command_filter import CommandFilter
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        # Mock SSH client
        mock_client = Mock()
        mock_ssh_class.return_value = mock_client

        # Mock command execution
        mock_stdout = Mock()
        mock_stdout.read.return_value = (
            b"2025-01-15 10:00:00 ERROR Connection failed\n"
            b"2025-01-15 10:02:00 ERROR Timeout\n"
        )
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        # Create filters
        cmd_filter = CommandFilter(command="grep ERROR")
        regex_filter = RegexFilter(exclude_patterns=["Timeout"])

        # Create source with both filters
        source = SSHRemoteSource(
            host="test.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="/fake/key",
            filters=[cmd_filter, regex_filter],
            interactive_sudo=False
        )

        entries = source.read()
        source.close()

        # CommandFilter injected into command, RegexFilter applied to output
        assert len(entries) == 1
        assert "Connection failed" in entries[0].message

    @patch('paramiko.SSHClient')
    @patch('pathlib.Path.exists', return_value=True)
    def test_ssh_source_with_timestamp_filter(self, mock_path_exists, mock_ssh_class):
        """SSHRemoteSource with TimestampFilter should filter by time range."""
        from src.log_analyzer.logs.ssh import SSHRemoteSource
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        # Mock SSH client
        mock_client = Mock()
        mock_ssh_class.return_value = mock_client

        # Mock command execution
        mock_stdout = Mock()
        mock_stdout.read.return_value = (
            b"2025-01-15 10:00:00 ERROR Connection failed\n"
            b"2025-01-15 10:30:00 INFO Retrying\n"
            b"2025-01-15 11:00:00 ERROR Timeout\n"
        )
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        # Create filter
        filter_obj = TimestampFilter(
            start_time="2025-01-15 10:15:00",
            end_time="2025-01-15 11:15:00",
            format="%Y-%m-%d %H:%M:%S"
        )

        # Create source with filter
        source = SSHRemoteSource(
            host="test.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="/fake/key",
            filters=[filter_obj],
            interactive_sudo=False
        )

        entries = source.read()
        source.close()

        # Should get 2 lines in time range
        assert len(entries) == 2

    @patch('paramiko.SSHClient')
    @patch('pathlib.Path.exists', return_value=True)
    def test_ssh_source_filters_with_sudo(self, mock_path_exists, mock_ssh_class):
        """SSHRemoteSource filters should work with sudo commands."""
        from src.log_analyzer.logs.ssh import SSHRemoteSource
        from src.log_analyzer.logs.filters.command_filter import CommandFilter
        from src.log_analyzer.logs.ssh_interactive import InteractiveSSHExecutor

        # Mock SSH client
        mock_client = Mock()
        mock_ssh_class.return_value = mock_client

        # Mock interactive executor
        with patch.object(InteractiveSSHExecutor, 'execute') as mock_execute:
            mock_execute.return_value = "2025-01-15 10:00:00 ERROR Connection failed\n"

            # Create CommandFilter
            filter_obj = CommandFilter(command="grep ERROR")

            # Create source with sudo and filter
            source = SSHRemoteSource(
                host="test.example.com",
                log_path="/var/log/test.log",
                ssh_key_path="/fake/key",
                use_sudo=True,
                sudo_password="test",
                filters=[filter_obj],
                interactive_sudo=True
            )

            entries = source.read()
            source.close()

            # Verify sudo + filter command
            executed_command = mock_execute.call_args[1]['command']
            assert "sudo" in executed_command
            assert "grep ERROR" in executed_command

    @patch('paramiko.SSHClient')
    @patch('pathlib.Path.exists', return_value=True)
    def test_ssh_source_empty_filters_list(self, mock_path_exists, mock_ssh_class):
        """SSHRemoteSource with empty filters list should behave like no filters."""
        from src.log_analyzer.logs.ssh import SSHRemoteSource

        # Mock SSH client
        mock_client = Mock()
        mock_ssh_class.return_value = mock_client

        # Mock command execution
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"2025-01-15 10:00:00 ERROR Test\n"
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        # Empty filters list
        source = SSHRemoteSource(
            host="test.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="/fake/key",
            filters=[],
            interactive_sudo=False
        )

        entries = source.read()
        source.close()

        assert len(entries) == 1

    @patch('paramiko.SSHClient')
    @patch('pathlib.Path.exists', return_value=True)
    def test_ssh_source_none_filters(self, mock_path_exists, mock_ssh_class):
        """SSHRemoteSource with filters=None should behave like no filters."""
        from src.log_analyzer.logs.ssh import SSHRemoteSource

        # Mock SSH client
        mock_client = Mock()
        mock_ssh_class.return_value = mock_client

        # Mock command execution
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"2025-01-15 10:00:00 ERROR Test\n"
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        # None filters
        source = SSHRemoteSource(
            host="test.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="/fake/key",
            filters=None,
            interactive_sudo=False
        )

        entries = source.read()
        source.close()

        assert len(entries) == 1

    @patch('paramiko.SSHClient')
    @patch('pathlib.Path.exists', return_value=True)
    def test_ssh_source_command_filter_order_matters(self, mock_path_exists, mock_ssh_class):
        """Multiple CommandFilters should be chained in order."""
        from src.log_analyzer.logs.ssh import SSHRemoteSource
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        # Mock SSH client
        mock_client = Mock()
        mock_ssh_class.return_value = mock_client

        # Mock command execution
        mock_stdout = Mock()
        mock_stdout.read.return_value = b"2025-01-15 10:00:00 ERROR Test\n"
        mock_stderr = Mock()
        mock_stderr.read.return_value = b""
        mock_client.exec_command.return_value = (Mock(), mock_stdout, mock_stderr)

        # Create multiple CommandFilters
        filter1 = CommandFilter(command="grep ERROR")
        filter2 = CommandFilter(command="head -n 100")

        # Create source
        source = SSHRemoteSource(
            host="test.example.com",
            log_path="/var/log/test.log",
            ssh_key_path="/fake/key",
            filters=[filter1, filter2],
            interactive_sudo=False
        )

        entries = source.read()
        source.close()

        # Verify commands are chained with pipes
        executed_command = mock_client.exec_command.call_args[0][0]
        assert "grep ERROR" in executed_command
        assert "head -n 100" in executed_command
        # Should be in order: base_cmd | grep ERROR | head -n 100
        grep_pos = executed_command.index("grep ERROR")
        head_pos = executed_command.index("head -n 100")
        assert grep_pos < head_pos
