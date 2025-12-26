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

"""Log line parsing utilities."""

import re
from datetime import datetime
from typing import Optional, Dict, Any
from ..core.types import LogEntry, LogLevel


class LogParser:
    """
    Parse log lines into LogEntry objects.

    Supports multiple log formats:
    - Standard syslog format: "Jan 15 10:30:45 server app: Message"
    - ISO 8601 timestamps: "2025-01-15T10:30:45Z INFO Message"
    - Common application formats: "2025-01-15 10:30:45 LEVEL [component] Message"

    Handles gracefully:
    - Malformed lines (returns None)
    - Missing timestamps (uses current time)
    - Missing log levels (defaults to INFO)
    """

    # Regex patterns for log parsing
    ISO_TIMESTAMP_PATTERN = r'(\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2})'
    SYSLOG_TIMESTAMP_PATTERN = r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}'
    LOG_LEVEL_PATTERN = r'\b(DEBUG|INFO|WARNING|ERROR|CRITICAL)\b'

    # Month name to number mapping for syslog
    MONTH_MAP = {
        'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4, 'May': 5, 'Jun': 6,
        'Jul': 7, 'Aug': 8, 'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12
    }

    def parse_line(self, line: str, source: str) -> Optional[LogEntry]:
        """
        Parse a single log line into a LogEntry.

        Args:
            line: Raw log line text
            source: Source identifier (e.g., "syslog", "app.log")

        Returns:
            LogEntry object if parsing succeeds, None if line is malformed

        Example:
            >>> parser = LogParser()
            >>> entry = parser.parse_line("2025-01-15 10:30:45 ERROR Database failed", "app.log")
            >>> entry.level
            <LogLevel.ERROR: 'ERROR'>
        """
        if not line or not line.strip():
            return None

        try:
            # Extract timestamp
            timestamp = self._extract_timestamp(line)

            # Extract log level
            level = self._extract_log_level(line)

            # Extract message (everything after timestamp and level)
            message = self._extract_message(line)

            # Extract metadata (optional)
            metadata = self._extract_metadata(line)

            return LogEntry(
                timestamp=timestamp,
                level=level,
                source=source,
                message=message,
                metadata=metadata
            )

        except Exception:
            # Malformed line, return None
            return None

    def _extract_timestamp(self, line: str) -> datetime:
        """
        Extract timestamp from log line.

        Tries multiple formats:
        1. ISO 8601: "2025-01-15T10:30:45" or "2025-01-15 10:30:45"
        2. Syslog: "Jan 15 10:30:45"
        3. Fallback: Current time
        """
        # Try ISO 8601 format
        iso_match = re.search(self.ISO_TIMESTAMP_PATTERN, line)
        if iso_match:
            timestamp_str = iso_match.group(1)
            try:
                # Try with 'T' separator
                return datetime.fromisoformat(timestamp_str.replace('Z', ''))
            except ValueError:
                # Try with space separator
                try:
                    return datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    pass

        # Try syslog format
        syslog_match = re.search(self.SYSLOG_TIMESTAMP_PATTERN, line)
        if syslog_match:
            timestamp_str = syslog_match.group(0)
            return self._parse_syslog_timestamp(timestamp_str)

        # Fallback: Use current time
        return datetime.now()

    def _parse_syslog_timestamp(self, timestamp_str: str) -> datetime:
        """
        Parse syslog timestamp format: "Jan 15 10:30:45"

        Args:
            timestamp_str: Syslog timestamp string

        Returns:
            datetime object (uses current year)
        """
        parts = timestamp_str.split()
        month_name = parts[0]
        day = int(parts[1])
        time_parts = parts[2].split(':')

        hour = int(time_parts[0])
        minute = int(time_parts[1])
        second = int(time_parts[2])

        # Use current year (syslog doesn't include year)
        current_year = datetime.now().year

        return datetime(
            year=current_year,
            month=self.MONTH_MAP[month_name],
            day=day,
            hour=hour,
            minute=minute,
            second=second
        )

    def _extract_log_level(self, line: str) -> LogLevel:
        """
        Extract log level from line.

        Returns:
            LogLevel enum (defaults to INFO if not found)
        """
        match = re.search(self.LOG_LEVEL_PATTERN, line, re.IGNORECASE)

        if match:
            level_str = match.group(1).upper()
            return LogLevel[level_str]

        # Default to INFO
        return LogLevel.INFO

    def _extract_message(self, line: str) -> str:
        """
        Extract the main message from log line.

        Removes timestamp and log level, keeps the rest.
        """
        # Remove ISO timestamp if present
        message = re.sub(self.ISO_TIMESTAMP_PATTERN, '', line).strip()

        # Remove syslog timestamp if present
        message = re.sub(self.SYSLOG_TIMESTAMP_PATTERN, '', message).strip()

        # Remove log level if present
        message = re.sub(self.LOG_LEVEL_PATTERN, '', message, count=1).strip()

        # Remove server/hostname (for syslog)
        # Pattern: word followed by space and app name
        message = re.sub(r'^\w+\s+\w+(\[\d+\])?:\s*', '', message)

        # Clean up extra whitespace
        message = ' '.join(message.split())

        return message if message else line.strip()

    def _extract_metadata(self, line: str) -> Dict[str, Any]:
        """
        Extract metadata from log line (optional).

        Looks for key=value pairs or [key=value] patterns.

        Returns:
            Dictionary of metadata (empty if none found)
        """
        metadata = {}

        # Look for [key=value] patterns
        bracket_pattern = r'\[(\w+)=([^\]]+)\]'
        for match in re.finditer(bracket_pattern, line):
            key = match.group(1)
            value = match.group(2)
            metadata[key] = value

        return metadata
