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

"""Local file log source implementation."""

import gzip
from pathlib import Path
from typing import List, Optional, IO
from .contracts import LogSource
from .parsers import LogParser
from .filters.contracts import LogFilter
from ..core.types import LogEntry
from ..core.exceptions import LogSourceError


class LocalFileSource(LogSource):
    """
    Read logs from local files (plain text or gzip compressed).

    Supports:
    - Plain text log files
    - Gzip compressed log files (.gz extension)
    - Multiple log formats via LogParser

    Example:
        >>> source = LocalFileSource("/var/log/syslog")
        >>> entries = source.read(max_lines=1000)
        >>> source.close()

        Or with context manager:
        >>> with LocalFileSource("/var/log/syslog") as source:
        ...     entries = source.read(max_lines=1000)
    """

    def __init__(self, file_path: str, filters: Optional[List[LogFilter]] = None):
        """
        Initialize local file source.

        Args:
            file_path: Path to log file (can be plain text or .gz)
            filters: Optional list of LogFilter instances to apply

        Raises:
            LogSourceError: If file path is invalid
        """
        self.file_path = Path(file_path)
        self.parser = LogParser()
        self._file_handle: Optional[IO] = None
        self._filters = filters if filters is not None else []

        # Validate file exists
        if not self.file_path.exists():
            raise LogSourceError(f"Log file not found: {file_path}")

        if not self.file_path.is_file():
            raise LogSourceError(f"Path is not a file: {file_path}")

    def read(self, max_lines: int = 1000) -> List[LogEntry]:
        """
        Read and parse log entries from the file.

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

            # Determine if file is gzipped
            is_gzip = self.file_path.suffix == '.gz'

            # Open file
            if is_gzip:
                file_handle = gzip.open(str(self.file_path), 'rt', encoding='utf-8', errors='ignore')
            else:
                file_handle = open(str(self.file_path), 'r', encoding='utf-8', errors='ignore')

            self._file_handle = file_handle

            try:
                for line_num, line in enumerate(file_handle, 1):
                    # Check max_lines limit
                    if max_lines > 0 and len(entries) >= max_lines:
                        break

                    # Apply filters to raw line
                    line_stripped = line.strip()
                    if self._filters:
                        passes_all = all(f.apply(line_stripped) for f in self._filters)
                        if not passes_all:
                            continue

                    # Parse line
                    entry = self.parser.parse_line(line_stripped, source=str(self.file_path))

                    # Skip malformed lines
                    if entry is not None:
                        entries.append(entry)

                return entries

            finally:
                # Always close the file
                if file_handle:
                    file_handle.close()
                    self._file_handle = None

        except Exception as e:
            raise LogSourceError(f"Error reading log file {self.file_path}: {str(e)}")

    def name(self) -> str:
        """
        Return source identifier.

        Returns:
            file:// URI for the log file
        """
        return f"file://{self.file_path.absolute()}"

    def close(self):
        """
        Close file handle if still open.

        Note: Idempotent - safe to call multiple times.
        """
        if self._file_handle:
            try:
                self._file_handle.close()
            except Exception:
                pass  # Ignore errors during cleanup
            finally:
                self._file_handle = None
