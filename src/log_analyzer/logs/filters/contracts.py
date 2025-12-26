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

"""Log filter abstract interface and contracts."""

from abc import ABC, abstractmethod


class LogFilter(ABC):
    """
    Abstract base class for all log filters.

    All log filter implementations must implement this interface to ensure
    consistent behavior across different filter types (regex, command, timestamp, etc.).

    Filters are applied at source-level before log data enters memory, enabling
    efficient processing of large log files.

    The interface defines two core operations:
    1. apply: Filter a log line (return True to keep, False to filter out)
    2. name: Return a string identifier for debugging and logging

    Example:
        class RegexFilter(LogFilter):
            def __init__(self, pattern):
                self.pattern = re.compile(pattern)

            def apply(self, line: str) -> bool:
                return bool(self.pattern.search(line))

            def name(self) -> str:
                return f"RegexFilter({self.pattern.pattern})"

    Security:
        Filters must validate input at initialization to prevent injection attacks.
        Command filters must use strict allowlists for shell commands.
    """

    @abstractmethod
    def apply(self, line: str) -> bool:
        """
        Apply filter to a log line.

        Args:
            line: Raw log line (before parsing into LogEntry)

        Returns:
            True if the line should be kept (passes filter)
            False if the line should be filtered out (does not pass filter)

        Notes:
            - This method should be stateless where possible
            - For stateful filters (e.g., line range), maintain internal counter
            - Should execute quickly as it's called for every log line
            - Must not raise exceptions - return False for invalid input
        """
        pass

    @abstractmethod
    def name(self) -> str:
        """
        Return a string identifier for this filter.

        Returns:
            Human-readable filter name for debugging and logging

        Notes:
            - Should be descriptive enough to identify filter type and config
            - Used in log messages and error reporting
            - Example: "RegexFilter(include=ERROR|CRITICAL)"
        """
        pass

    def __enter__(self):
        """Support context manager protocol (optional but recommended)."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Clean up on context exit (optional)."""
        return False
