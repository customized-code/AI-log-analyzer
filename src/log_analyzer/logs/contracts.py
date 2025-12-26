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

"""Log source abstract interface and contracts."""

from abc import ABC, abstractmethod
from typing import List
from ..core.types import LogEntry


class LogSource(ABC):
    """
    Abstract base class for all log sources.

    All log source implementations must implement this interface to ensure
    consistent behavior across different sources (local files, journald, SSH, etc.).

    The interface defines three core operations:
    1. read: Read and parse log entries from the source
    2. name: Return a string identifier for the source
    3. close: Clean up resources (file handles, connections, etc.)

    Example:
        class LocalFileSource(LogSource):
            def read(self, max_lines=1000):
                # Read from file
                pass

            def name(self):
                return f"file://{self.file_path}"

            def close(self):
                if self.file_handle:
                    self.file_handle.close()
    """

    @abstractmethod
    def read(self, max_lines: int = 1000) -> List[LogEntry]:
        """
        Read and parse log entries from the source.

        Args:
            max_lines: Maximum number of log lines to read (default: 1000)
                      Use 0 to return empty list
                      Use -1 for unlimited (use with caution)

        Returns:
            List of LogEntry objects parsed from the source

        Raises:
            LogSourceError: If reading fails or source is inaccessible

        Notes:
            - Should handle malformed lines gracefully (log warning, skip line)
            - Should respect max_lines limit
            - Should return empty list if max_lines=0
        """
        pass

    @abstractmethod
    def name(self) -> str:
        """
        Return a string identifier for this log source.

        Returns:
            String identifier (e.g., "file:///var/log/syslog", "journald:system")

        Notes:
            - Should be unique enough to identify the source in logs
            - Should be human-readable
            - Should include source type and location
        """
        pass

    @abstractmethod
    def close(self):
        """
        Clean up resources held by this log source.

        This method should:
        - Close file handles
        - Close network connections
        - Free allocated resources
        - Not raise exceptions (catch and log internally)

        Notes:
            - Should be idempotent (safe to call multiple times)
            - Should not raise exceptions
            - Should be called in finally blocks or via context managers
        """
        pass

    def __enter__(self):
        """Support context manager protocol (optional but recommended)"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Clean up on context exit"""
        self.close()
        return False
