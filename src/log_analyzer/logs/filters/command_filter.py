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

"""Command-based log filter for SSH sources (allowlist-validated)."""

from typing import List

from .contracts import LogFilter


class CommandFilter(LogFilter):
    """
    Filter log lines using shell commands (SSH sources only).

    This filter is designed for use with SSH log sources where filtering
    happens server-side via shell command pipeline before data transmission.

    Security:
    - STRICT ALLOWLIST: Only grep, sed, awk, tail, head are permitted
    - Command validation happens at initialization (fail-fast)
    - First word of command must be in allowlist
    - Additional SSH-layer validation recommended

    Example:
        # Filter for ERROR logs using grep
        filter_obj = CommandFilter(command="grep ERROR")

        # Use sed for text transformation
        filter_obj = CommandFilter(command="sed 's/foo/bar/'")

        # Complex grep with flags
        filter_obj = CommandFilter(command="grep -i -E '(ERROR|CRITICAL)'")

    Usage:
        This filter is SSH-only. The apply() method raises NotImplementedError.
        Use get_command() to retrieve the validated command for SSH pipeline.

    Security Note:
        While the allowlist prevents obvious injection, complex commands with
        quotes, semicolons, or pipes should be carefully reviewed. The SSH
        execution layer provides additional sandboxing.
    """

    ALLOWED_COMMANDS: List[str] = ['grep', 'sed', 'awk', 'tail', 'head']

    def __init__(self, command: str):
        """
        Initialize CommandFilter with validated shell command.

        Args:
            command: Shell command for filtering (must start with allowed command)

        Raises:
            ValueError: If command is empty or first word not in allowlist
        """
        if not command or not command.strip():
            raise ValueError("Command cannot be empty")

        # Extract first word (command name)
        first_word = command.strip().split()[0]

        # Validate against allowlist
        if first_word not in self.ALLOWED_COMMANDS:
            raise ValueError(
                f"Command '{first_word}' not in allowlist: {self.ALLOWED_COMMANDS}"
            )

        self._command = command

    def apply(self, line: str) -> bool:
        """
        NOT IMPLEMENTED - CommandFilter is SSH-only.

        CommandFilter works by injecting validated commands into SSH pipelines,
        not by applying filters line-by-line in Python. This method should
        never be called.

        Raises:
            NotImplementedError: Always (this is an SSH-only filter)
        """
        raise NotImplementedError(
            "CommandFilter.apply() is not implemented. "
            "CommandFilter is SSH-only and works via get_command() in SSH pipelines."
        )

    def name(self) -> str:
        """
        Return descriptive filter name.

        Returns:
            String like "CommandFilter(grep ERROR)"
        """
        return f"CommandFilter({self._command})"

    def get_command(self) -> str:
        """
        Get the validated command for SSH pipeline injection.

        Returns:
            The validated shell command string

        Example:
            filter_obj = CommandFilter(command="grep ERROR")
            cmd = filter_obj.get_command()  # "grep ERROR"
            # Use in SSH: f"cat /var/log/app.log | {cmd}"
        """
        return self._command
