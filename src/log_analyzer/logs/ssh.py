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

"""SSH remote log source for accessing logs on remote servers via SSH."""

import paramiko
from typing import List, Optional
from pathlib import Path

from .contracts import LogSource
from .parsers import LogParser
from .ssh_interactive import InteractiveSSHExecutor
from .filters.contracts import LogFilter
from .filters.command_filter import CommandFilter
from ..core.types import LogEntry
from ..core.exceptions import LogSourceError, ConfigurationError


class SSHRemoteSource(LogSource):
    """
    Read logs from remote servers via SSH using paramiko.

    Supports multiple logging utilities:
    - cat/tail: For direct file access
    - journalctl: For systemd journal logs
    - Auto-detection based on log_path

    Features:
    - SSH key authentication
    - Configurable sudo access
    - Connection timeout handling
    - Lazy connection establishment
    - Automatic resource cleanup

    Example:
        >>> with SSHRemoteSource(
        ...     host="web01.example.com",
        ...     log_path="/var/log/nginx/access.log",
        ...     username="ubuntu",
        ...     ssh_key_path="~/.ssh/id_rsa"
        ... ) as source:
        ...     entries = source.read(max_lines=1000)

    Args:
        host: Remote server hostname or IP address
        log_path: Path to log file or journald service (e.g., "journald:myapp")
        username: SSH username (default: "ubuntu")
        port: SSH port (default: 22)
        ssh_key_path: Path to SSH private key for authentication
        use_sudo: Whether to use sudo for log access (default: False)
        sudo_password: Sudo password if required (default: None)
        timeout: SSH connection timeout in seconds (default: 30)
        utility: Explicit utility to use (cat, tail, journalctl) or auto-detect
    """

    def __init__(
        self,
        host: str,
        log_path: str,
        username: str = "ubuntu",
        port: int = 22,
        ssh_key_path: Optional[str] = None,
        use_sudo: bool = False,
        sudo_password: Optional[str] = None,
        timeout: int = 30,
        utility: Optional[str] = None,
        interactive_sudo: bool = True,
        filters: Optional[List[LogFilter]] = None
    ):
        """Initialize SSH remote source."""
        if not host:
            raise ConfigurationError("SSH host cannot be empty")
        if not log_path:
            raise ConfigurationError("Log path cannot be empty")

        self.host = host
        self.log_path = log_path
        self.username = username
        self.port = port
        self.ssh_key_path = ssh_key_path
        self.use_sudo = use_sudo
        self.sudo_password = sudo_password
        self.timeout = timeout
        self.utility = utility
        self.interactive_sudo = interactive_sudo
        self._filters = filters if filters is not None else []

        # Lazy initialization
        self._ssh_client: Optional[paramiko.SSHClient] = None
        self._interactive_executor: Optional[InteractiveSSHExecutor] = None
        self._parser = LogParser()

    def read(self, max_lines: int = 1000) -> List[LogEntry]:
        """
        Read and parse log entries from remote server.

        Args:
            max_lines: Maximum number of log lines to read (default: 1000)
                      Use 0 to return empty list
                      Use -1 for unlimited (use with caution)

        Returns:
            List of LogEntry objects parsed from remote logs

        Raises:
            LogSourceError: If SSH connection fails or command execution fails

        Example:
            >>> source = SSHRemoteSource("web01", "/var/log/syslog")
            >>> entries = source.read(max_lines=500)
            >>> len(entries) <= 500
            True
        """
        if max_lines == 0:
            return []

        # Establish connection if not already connected
        self._connect()

        # Build and execute remote command
        command = self._build_command(max_lines)
        output = self._execute_command(command)

        # Parse output into LogEntry objects
        return self._parse_output(output)

    def name(self) -> str:
        """
        Return SSH URI identifier for this source.

        Returns:
            String identifier in format: ssh://user@host:port/path

        Example:
            >>> source = SSHRemoteSource("web01", "/var/log/syslog", username="ubuntu")
            >>> source.name()
            'ssh://ubuntu@web01:22/var/log/syslog'
        """
        return f"ssh://{self.username}@{self.host}:{self.port}/{self.log_path}"

    def close(self):
        """
        Close SSH connection and clean up resources.

        This method is idempotent - safe to call multiple times.
        Does not raise exceptions.

        Example:
            >>> source = SSHRemoteSource("web01", "/var/log/syslog")
            >>> source.close()
            >>> source.close()  # Safe to call again
        """
        if self._ssh_client:
            try:
                self._ssh_client.close()
            except Exception:
                pass  # Ignore errors during cleanup
            finally:
                self._ssh_client = None

    def _connect(self):
        """
        Establish SSH connection to remote server.

        Uses SSH key authentication. Connection is lazy - only established
        when first needed and reused for subsequent operations.

        Raises:
            LogSourceError: If connection or authentication fails
        """
        if self._ssh_client:
            return  # Already connected

        self._ssh_client = paramiko.SSHClient()
        self._ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        try:
            # Validate SSH key exists
            if self.ssh_key_path:
                key_path = Path(self.ssh_key_path).expanduser()
                if not key_path.exists():
                    raise LogSourceError(
                        f"SSH key not found: {self.ssh_key_path}"
                    )

                # Connect with key authentication
                self._ssh_client.connect(
                    hostname=self.host,
                    port=self.port,
                    username=self.username,
                    key_filename=str(key_path),
                    timeout=self.timeout
                )

                # Initialize interactive executor for sudo support
                self._interactive_executor = InteractiveSSHExecutor(self._ssh_client)
            else:
                raise LogSourceError(
                    "SSH key path is required for authentication"
                )

        except paramiko.AuthenticationException as e:
            raise LogSourceError(
                f"SSH authentication failed for {self.username}@{self.host}: {e}"
            )
        except Exception as e:
            raise LogSourceError(
                f"SSH connection failed to {self.host}:{self.port}: {e}"
            )

    def _detect_utility(self) -> str:
        """
        Auto-detect which utility to use based on log_path.

        Returns:
            "journalctl" for journald: prefix
            "tail" for /var/log/ paths
            "cat" for other paths

        Example:
            >>> source = SSHRemoteSource("web01", "journald:nginx")
            >>> source._detect_utility()
            'journalctl'
        """
        if self.utility:
            return self.utility  # Explicit override

        if self.log_path.startswith("journald:"):
            return "journalctl"
        elif self.log_path.startswith("/var/log/"):
            return "tail"
        else:
            return "cat"

    def _build_command(self, max_lines: int) -> str:
        """
        Build remote command to execute based on utility and settings.

        Args:
            max_lines: Maximum number of lines to retrieve

        Returns:
            Shell command string to execute on remote server

        Example:
            >>> source = SSHRemoteSource("web01", "/var/log/syslog")
            >>> cmd = source._build_command(100)
            >>> "tail" in cmd or "cat" in cmd
            True
        """
        utility = self._detect_utility()

        if utility == "journalctl":
            # journalctl -u service -n 1000
            service = self.log_path.split(":")[-1]
            cmd = f"journalctl -u {service}"
            if max_lines > 0:
                cmd += f" -n {max_lines}"
        elif utility == "tail":
            # tail -n 1000 /var/log/file.log
            if max_lines > 0:
                cmd = f"tail -n {max_lines} {self.log_path}"
            else:
                cmd = f"cat {self.log_path}"
        else:  # cat
            cmd = f"cat {self.log_path}"
            if max_lines > 0:
                cmd += f" | head -n {max_lines}"

        # Inject CommandFilters into pipeline
        for filter_obj in self._filters:
            if isinstance(filter_obj, CommandFilter):
                cmd += f" | {filter_obj.get_command()}"

        # Add sudo prefix (password handled by interactive executor)
        if self.use_sudo:
            cmd = f"sudo {cmd}"

        return cmd

    def _execute_command(self, command: str) -> str:
        """
        Execute command on remote server via SSH.

        Uses interactive executor if sudo is enabled (for password prompts),
        otherwise uses standard exec_command for non-sudo operations.

        Args:
            command: Shell command to execute

        Returns:
            Command output as string

        Raises:
            LogSourceError: If command execution fails
        """
        if not self._ssh_client:
            raise LogSourceError("SSH client not connected")

        try:
            # Use interactive executor for sudo commands
            if self.use_sudo and self.interactive_sudo:
                if not self._interactive_executor:
                    raise LogSourceError("Interactive executor not initialized")

                output = self._interactive_executor.execute(
                    command=command,
                    sudo_password=self.sudo_password,
                    timeout=self.timeout
                )
                return output

            # Use standard exec_command for non-sudo
            stdin, stdout, stderr = self._ssh_client.exec_command(command)

            # Read output
            output = stdout.read().decode('utf-8', errors='replace')
            error_output = stderr.read().decode('utf-8', errors='replace')

            # Check for errors
            if error_output and ("No such file" in error_output or
                                "Permission denied" in error_output or
                                "cannot access" in error_output):
                raise LogSourceError(
                    f"Command execution failed: {error_output.strip()}"
                )

            return output

        except TimeoutError as e:
            raise LogSourceError(
                f"SSH command execution timed out: {e}"
            )
        except ValueError as e:
            # Sudo password required but not provided
            raise LogSourceError(str(e))
        except RuntimeError as e:
            # Incorrect sudo password
            raise LogSourceError(str(e))
        except Exception as e:
            if isinstance(e, LogSourceError):
                raise
            raise LogSourceError(
                f"Failed to execute command on {self.host}: {e}"
            )

    def _parse_output(self, output: str) -> List[LogEntry]:
        """
        Parse command output into LogEntry objects.

        Uses LogParser to parse each line. Malformed lines are skipped
        with a warning (not logged to avoid clutter).

        Args:
            output: Raw command output string

        Returns:
            List of parsed LogEntry objects

        Example:
            >>> source = SSHRemoteSource("web01", "/var/log/syslog")
            >>> output = "2025-01-15 10:30:00 ERROR Test error\\n"
            >>> entries = source._parse_output(output)
            >>> len(entries) >= 0
            True
        """
        if not output:
            return []

        # Get non-CommandFilters (Regex, Timestamp, LineRange)
        non_command_filters = [f for f in self._filters if not isinstance(f, CommandFilter)]

        entries = []
        for line in output.splitlines():
            if not line.strip():
                continue

            # Apply non-command filters to raw line
            line_stripped = line.strip()
            if non_command_filters:
                passes_all = all(f.apply(line_stripped) for f in non_command_filters)
                if not passes_all:
                    continue

            # Use LogParser to parse the line
            entry = self._parser.parse_line(line_stripped, source=self.name())
            if entry:
                entries.append(entry)
            # Silently skip malformed lines (as per contract)

        return entries
