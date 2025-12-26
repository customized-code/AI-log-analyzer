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

"""Timestamp-based log filtering."""

import re
from datetime import datetime
from typing import Optional

from .contracts import LogFilter


class TimestampFilter(LogFilter):
    """
    Filter log lines by timestamp range (start/end time).

    Searches for timestamp patterns in log lines and filters based on
    parsed datetime values. Timestamps can appear anywhere in the line.

    Supports:
    - start_time: Include lines at or after this time (inclusive)
    - end_time: Include lines at or before this time (inclusive)
    - Custom datetime format strings

    Example:
        # Only logs from 10:00 onwards
        filter_obj = TimestampFilter(
            start_time="2025-01-15 10:00:00",
            format="%Y-%m-%d %H:%M:%S"
        )

        # Logs within specific time window
        filter_obj = TimestampFilter(
            start_time="2025-01-15 10:00:00",
            end_time="2025-01-15 11:00:00"
        )

    Implementation Notes:
        - Uses regex to search for timestamp pattern anywhere in line
        - If line contains no parseable timestamp, line is rejected
        - If line has malformed timestamp, line is rejected
        - Uses first matching timestamp found in line
    """

    def __init__(
        self,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        format: str = "%Y-%m-%d %H:%M:%S"
    ):
        """
        Initialize TimestampFilter with time range.

        Args:
            start_time: Start datetime string (inclusive)
            end_time: End datetime string (inclusive)
            format: Datetime format string (default: "%Y-%m-%d %H:%M:%S")

        Raises:
            ValueError: If neither time specified or if times don't match format
        """
        if start_time is None and end_time is None:
            raise ValueError("Must specify at least one of start_time or end_time")

        self._format = format

        # Parse and store datetime objects
        self._start_dt: Optional[datetime] = None
        self._end_dt: Optional[datetime] = None

        if start_time:
            try:
                self._start_dt = datetime.strptime(start_time, format)
            except ValueError as e:
                raise ValueError(
                    f"Invalid datetime '{start_time}' for format '{format}': {e}"
                )

        if end_time:
            try:
                self._end_dt = datetime.strptime(end_time, format)
            except ValueError as e:
                raise ValueError(
                    f"Invalid datetime '{end_time}' for format '{format}': {e}"
                )

        # Store raw strings for name() method
        self._start_str = start_time
        self._end_str = end_time

        # Build regex pattern to extract timestamp from log line
        # Convert strptime format to regex pattern
        self._timestamp_regex = self._build_timestamp_regex(format)

    def _build_timestamp_regex(self, format_str: str) -> re.Pattern:
        """
        Build regex pattern to extract timestamps from log lines.

        Converts strptime format like "%Y-%m-%d %H:%M:%S" to regex pattern
        that can match timestamps anywhere in a line.

        Args:
            format_str: strptime format string

        Returns:
            Compiled regex pattern
        """
        # Map strptime directives to regex patterns
        # This is a simplified mapping - covers common cases
        pattern_map = {
            '%Y': r'\d{4}',       # 4-digit year
            '%m': r'\d{2}',       # 2-digit month
            '%d': r'\d{2}',       # 2-digit day
            '%H': r'\d{2}',       # 2-digit hour (24-hour)
            '%M': r'\d{2}',       # 2-digit minute
            '%S': r'\d{2}',       # 2-digit second
            '%f': r'\d{6}',       # microseconds
        }

        # Escape special regex characters in format string
        regex_pattern = re.escape(format_str)

        # Replace strptime directives with regex patterns
        for directive, pattern in pattern_map.items():
            regex_pattern = regex_pattern.replace(re.escape(directive), pattern)

        # Compile and return
        return re.compile(regex_pattern)

    def apply(self, line: str) -> bool:
        """
        Apply timestamp filter to a log line.

        Searches for timestamp in line, parses it, and checks if it falls
        within the configured time range.

        Args:
            line: Raw log line

        Returns:
            True if line's timestamp is within range, False otherwise
            False if no parseable timestamp found
        """
        # Search for timestamp pattern in line
        match = self._timestamp_regex.search(line)
        if not match:
            return False  # No timestamp found

        # Extract matched timestamp string
        timestamp_str = match.group()

        # Parse timestamp
        try:
            line_dt = datetime.strptime(timestamp_str, self._format)
        except ValueError:
            return False  # Malformed timestamp

        # Check against time range
        if self._start_dt and line_dt < self._start_dt:
            return False  # Before start time

        if self._end_dt and line_dt > self._end_dt:
            return False  # After end time

        return True  # Within range

    def name(self) -> str:
        """
        Return descriptive filter name.

        Returns:
            String like "TimestampFilter(start=2025-01-15 10:00:00, end=2025-01-15 11:00:00)"
        """
        parts = []

        if self._start_str:
            parts.append(f"start={self._start_str}")

        if self._end_str:
            parts.append(f"end={self._end_str}")

        return f"TimestampFilter({', '.join(parts)})"
