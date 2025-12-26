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

"""
Interactive SSH session utilities for handling sudo prompts.

This module provides PTY-based SSH execution to handle interactive
password prompts (like sudo), similar to how Ansible operates.

Copyright 2025 Roy Kim - Customized Code
Licensed under the Apache License, Version 2.0
"""

import time
import re
from typing import Optional
from paramiko import SSHClient


class SudoPromptDetector:
    """
    Detects sudo password prompts and authentication failures.

    Supports common password prompt formats:
    - [sudo] password for user:
    - Password:
    - password:

    Example:
        >>> detector = SudoPromptDetector()
        >>> detector.is_password_prompt("[sudo] password for ansible:")
        True
        >>> detector.is_password_prompt("some log line")
        False
    """

    # Patterns for sudo password prompt
    SUDO_PROMPT_PATTERNS = [
        r'\[sudo\] password for .*:',
        r'Password:',
        r'password:',
    ]

    # Pattern for incorrect password
    SUDO_INCORRECT_PATTERN = r'Sorry, try again'

    # Pattern for shell prompts (indicates command completed)
    SHELL_PROMPT_PATTERNS = [
        r'\$\s*$',  # Bash prompt ending with $
        r'#\s*$',  # Root prompt ending with #
        r'\]\$\s*$',  # [user@host]$
        r'\]#\s*$',  # [user@host]#
    ]

    @classmethod
    def is_password_prompt(cls, text: str) -> bool:
        """
        Check if text contains sudo password prompt.

        Args:
            text: Text to check for password prompt

        Returns:
            True if password prompt detected, False otherwise

        Example:
            >>> detector = SudoPromptDetector()
            >>> detector.is_password_prompt("[sudo] password for user:")
            True
        """
        for pattern in cls.SUDO_PROMPT_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False

    @classmethod
    def is_incorrect_password(cls, text: str) -> bool:
        """
        Check if text indicates incorrect password.

        Args:
            text: Text to check

        Returns:
            True if incorrect password message detected

        Example:
            >>> detector = SudoPromptDetector()
            >>> detector.is_incorrect_password("Sorry, try again.")
            True
        """
        return bool(re.search(cls.SUDO_INCORRECT_PATTERN, text))

    @classmethod
    def is_shell_prompt(cls, text: str) -> bool:
        """
        Check if text ends with a shell prompt.

        Args:
            text: Text to check

        Returns:
            True if text ends with shell prompt

        Example:
            >>> detector = SudoPromptDetector()
            >>> detector.is_shell_prompt("[ansible@provisioner ~]$ ")
            True
        """
        # Check last line of text
        lines = text.strip().split('\n')
        if not lines:
            return False

        last_line = lines[-1].strip()
        for pattern in cls.SHELL_PROMPT_PATTERNS:
            if re.search(pattern, last_line):
                return True
        return False


class InteractiveSSHExecutor:
    """
    Execute commands over SSH with interactive prompt handling.

    Uses PTY (pseudo-terminal) allocation to handle interactive prompts
    like sudo password requests. This approach is similar to how Ansible
    handles SSH commands with privilege escalation.

    Features:
    - PTY allocation for interactive sessions
    - Sudo password prompt detection and automatic response
    - Timeout handling for unresponsive commands
    - Output cleaning (removes prompts, ANSI codes, command echo)

    Security:
    - Passwords sent via PTY, not in shell command strings
    - No command injection vulnerabilities
    - Passwords not logged or echoed

    Example:
        >>> client = paramiko.SSHClient()
        >>> client.connect("server.example.com", username="ansible")
        >>> executor = InteractiveSSHExecutor(client)
        >>> output = executor.execute(
        ...     command="sudo tail -n 100 /var/log/messages",
        ...     sudo_password="secret123",
        ...     timeout=30
        ... )
        >>> print(output)
        [log entries...]
    """

    def __init__(self, ssh_client: SSHClient):
        """
        Initialize with connected SSH client.

        Args:
            ssh_client: Connected paramiko.SSHClient instance
        """
        self.ssh_client = ssh_client
        self.detector = SudoPromptDetector()

    def execute(
        self,
        command: str,
        sudo_password: Optional[str] = None,
        timeout: int = 30
    ) -> str:
        """
        Execute command interactively with sudo support.

        Opens an interactive shell with PTY, sends the command, detects
        and responds to password prompts, and collects the output.

        Args:
            command: Shell command to execute
            sudo_password: Password for sudo (if needed)
            timeout: Maximum seconds to wait for completion (default: 30)

        Returns:
            Command output as string (cleaned of prompts and escape codes)

        Raises:
            TimeoutError: If command doesn't complete in time
            ValueError: If sudo password required but not provided
            RuntimeError: If sudo password is incorrect

        Example:
            >>> executor = InteractiveSSHExecutor(ssh_client)
            >>> output = executor.execute(
            ...     "sudo cat /var/log/secure",
            ...     sudo_password="mypassword",
            ...     timeout=30
            ... )
        """
        # Get transport and open channel
        transport = self.ssh_client.get_transport()
        channel = transport.open_session()

        try:
            # Allocate PTY for interactive session
            channel.get_pty()

            # Invoke interactive shell
            channel.invoke_shell()

            # Wait for shell prompt and clear initial output
            time.sleep(0.5)
            if channel.recv_ready():
                channel.recv(4096)  # Clear initial prompt

            # Send command
            channel.send(command + '\n')

            # Collect output with prompt handling
            output = self._collect_output_with_prompts(
                channel, sudo_password, timeout
            )

            return output

        finally:
            channel.close()

    def _collect_output_with_prompts(
        self,
        channel,
        sudo_password: Optional[str],
        timeout: int
    ) -> str:
        """
        Collect output while handling interactive prompts.

        Reads output from channel, detects password prompts, sends password
        if provided, and continues reading until command completes.

        Args:
            channel: Paramiko channel
            sudo_password: Password to send if prompted
            timeout: Maximum wait time in seconds

        Returns:
            Combined output as string

        Raises:
            TimeoutError: If timeout exceeded
            ValueError: If password prompt but no password provided
            RuntimeError: If password is incorrect
        """
        output_buffer = []
        start_time = time.time()
        password_sent = False

        while True:
            # Check timeout
            if time.time() - start_time > timeout:
                raise TimeoutError(
                    f"Command execution timed out after {timeout} seconds"
                )

            # Check if channel has data
            if channel.recv_ready():
                chunk = channel.recv(4096).decode('utf-8', errors='replace')
                output_buffer.append(chunk)

                # Check for sudo password prompt
                if not password_sent and self.detector.is_password_prompt(chunk):
                    if not sudo_password:
                        raise ValueError(
                            "Sudo password required but not provided. "
                            "Set SSH_SUDO_PASSWORD_* in .env file."
                        )

                    # Send password
                    channel.send(sudo_password + '\n')
                    password_sent = True
                    continue

                # Check for incorrect password
                if password_sent and self.detector.is_incorrect_password(chunk):
                    raise RuntimeError(
                        "Sudo password incorrect. "
                        "Check SSH_SUDO_PASSWORD_* in .env file."
                    )

                # Check if we've received the shell prompt (command completed)
                full_output = ''.join(output_buffer)
                if password_sent and self.detector.is_shell_prompt(full_output):
                    # Command completed, shell prompt received
                    break

            # Check if command completed (for non-interactive shells)
            if channel.exit_status_ready():
                # Read any remaining output
                while channel.recv_ready():
                    chunk = channel.recv(4096).decode('utf-8', errors='replace')
                    output_buffer.append(chunk)
                break

            # Brief sleep to avoid busy loop
            time.sleep(0.1)

        # Combine output and clean it
        full_output = ''.join(output_buffer)
        return self._clean_output(full_output)

    def _clean_output(self, output: str) -> str:
        """
        Clean interactive session output.

        Removes:
        - Password prompts
        - ANSI escape codes
        - Command echo
        - Shell prompts

        Args:
            output: Raw output from interactive session

        Returns:
            Cleaned output string

        Example:
            >>> executor = InteractiveSSHExecutor(ssh_client)
            >>> dirty = "[sudo] password: \\nLog line 1\\nLog line 2"
            >>> clean = executor._clean_output(dirty)
            >>> print(clean)
            Log line 1
            Log line 2
        """
        # Remove sudo password prompt
        for pattern in self.detector.SUDO_PROMPT_PATTERNS:
            output = re.sub(pattern, '', output, flags=re.IGNORECASE)

        # Remove ANSI escape codes
        ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
        output = ansi_escape.sub('', output)

        # Remove command echo (first line often echoes the command)
        lines = output.splitlines()
        if lines and ('tail' in lines[0] or 'cat' in lines[0] or 'journalctl' in lines[0]):
            lines = lines[1:]

        # Remove "Sorry, try again" messages
        lines = [line for line in lines if not self.detector.is_incorrect_password(line)]

        return '\n'.join(lines).strip()
