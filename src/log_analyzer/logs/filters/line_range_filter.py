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

"""Line range filtering (first N or last N lines)."""

from collections import deque
from typing import List, Optional

from .contracts import LogFilter


class LineRangeFilter(LogFilter):
    """
    Filter log lines by line range (first N or last N lines).

    Supports two modes:
    1. first_n: Pass first N lines, reject rest (efficient, O(1) space)
    2. last_n: Buffer and return last N lines (requires finalization, O(N) space)

    The modes are mutually exclusive - you must specify exactly one.

    Example (first N):
        filter_obj = LineRangeFilter(first_n=100)
        for line in log_lines:
            if filter_obj.apply(line):
                process(line)  # Only first 100 lines processed

    Example (last N):
        filter_obj = LineRangeFilter(last_n=100)
        for line in log_lines:
            filter_obj.apply(line)  # Buffers all lines

        # Get last 100 lines
        last_lines = filter_obj.get_filtered_lines()

    Implementation:
        - first_n: Maintains counter, rejects after N lines
        - last_n: Uses collections.deque with maxlen for efficient circular buffer
    """

    def __init__(
        self,
        first_n: Optional[int] = None,
        last_n: Optional[int] = None
    ):
        """
        Initialize LineRangeFilter with first_n or last_n.

        Args:
            first_n: Get first N lines (mutually exclusive with last_n)
            last_n: Get last N lines (mutually exclusive with first_n)

        Raises:
            ValueError: If both or neither parameters specified, or if value <= 0
        """
        # Validate mutually exclusive parameters
        if first_n is not None and last_n is not None:
            raise ValueError("first_n and last_n are mutually exclusive")

        if first_n is None and last_n is None:
            raise ValueError("Must specify either first_n or last_n")

        # Validate positive values
        if first_n is not None and first_n <= 0:
            raise ValueError("first_n must be greater than 0")

        if last_n is not None and last_n <= 0:
            raise ValueError("last_n must be greater than 0")

        self._first_n = first_n
        self._last_n = last_n

        # State for first_n mode
        self._line_count = 0

        # State for last_n mode (efficient circular buffer)
        self._buffer: Optional[deque] = deque(maxlen=last_n) if last_n else None

    def apply(self, line: str) -> bool:
        """
        Apply filter to a log line.

        Behavior depends on mode:
        - first_n: Returns True for first N lines, False after
        - last_n: Always returns True (buffering), use get_filtered_lines() for results

        Args:
            line: Raw log line

        Returns:
            True if line passes filter (first_n) or is buffered (last_n)
            False if line is rejected (first_n mode only)
        """
        if self._first_n is not None:
            # first_n mode: stateful counter
            self._line_count += 1
            return self._line_count <= self._first_n

        else:
            # last_n mode: buffer all lines (deque handles overflow)
            self._buffer.append(line)
            return True  # Always "pass" during buffering

    def name(self) -> str:
        """
        Return descriptive filter name.

        Returns:
            String like "LineRangeFilter(first_n=100)" or "LineRangeFilter(last_n=500)"
        """
        if self._first_n is not None:
            return f"LineRangeFilter(first_n={self._first_n})"
        else:
            return f"LineRangeFilter(last_n={self._last_n})"

    def get_filtered_lines(self) -> List[str]:
        """
        Get buffered lines (last_n mode only).

        For last_n mode, this returns the last N lines that were buffered
        via apply() calls.

        For first_n mode, this is not used - lines are filtered during apply().

        Returns:
            List of last N lines (empty list for first_n mode)

        Example:
            filter_obj = LineRangeFilter(last_n=10)
            for line in all_lines:
                filter_obj.apply(line)

            last_10 = filter_obj.get_filtered_lines()
        """
        if self._buffer is not None:
            return list(self._buffer)
        else:
            return []
