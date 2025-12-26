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

"""Standard input log source implementation."""

import sys
from typing import List, Optional, IO
from .contracts import LogSource
from .parsers import LogParser
from ..core.types import LogEntry
from ..core.exceptions import LogSourceError


class StdinSource(LogSource):
    """
    Read logs from standard input (stdin).

    Supports piped input from commands like:
    - cat error.log | log-analyzer repl -
    - grep ERROR /var/log/app.log | log-analyzer repl -
    - ssh-sudo --host web01 --command "tail /var/log/syslog" | log-analyzer repl -

    Example:
        >>> source = StdinSource()
        >>> entries = source.read(max_lines=1000)
        >>> source.close()

        Or with context manager:
        >>> with StdinSource() as source:
        ...     entries = source.read(max_lines=1000)
    """

    def __init__(self, stdin_stream: Optional[IO] = None):
        """
        Initialize stdin source.

        Args:
            stdin_stream: Optional stdin stream for testing (default: sys.stdin)
        """
        self.stdin_stream = stdin_stream or sys.stdin
        self.parser = LogParser()

    def read(self, max_lines: int = 1000) -> List[LogEntry]:
        """
        Read and parse log entries from stdin.

        Args:
            max_lines: Maximum number of lines to read (0 = none, -1 = all)

        Returns:
            List of parsed LogEntry objects

        Raises:
            LogSourceError: If reading fails
        """
        if max_lines == 0:
            return []

        try:
            entries = []

            # Read from stdin
            for line_num, line in enumerate(self.stdin_stream, 1):
                # Check max_lines limit
                if max_lines > 0 and len(entries) >= max_lines:
                    break

                # Parse line
                entry = self.parser.parse_line(line.strip(), source="stdin")

                # Skip malformed lines
                if entry is not None:
                    entries.append(entry)

            return entries

        except Exception as e:
            raise LogSourceError(f"Error reading from stdin: {str(e)}")

    def name(self) -> str:
        """
        Return source identifier.

        Returns:
            stdin:// URI for standard input
        """
        return "stdin://"

    def close(self):
        """
        Close stdin handle.

        Note: We don't actually close sys.stdin as it may be used elsewhere.
              This method exists for interface compatibility.
        """
        # Don't close sys.stdin - it should remain open for other uses
        pass
