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

"""Regex-based log filter implementation."""

import re
from typing import List, Optional, Pattern

from .contracts import LogFilter


class RegexFilter(LogFilter):
    """
    Filter log lines using regex patterns for inclusion and exclusion.

    Supports:
    - Include patterns: Lines must match at least one pattern (OR logic)
    - Exclude patterns: Lines must not match any pattern (OR logic)
    - Both: Lines must match include AND not match exclude

    Patterns are compiled at initialization for performance.

    Example:
        # Include only ERROR or CRITICAL logs
        filter_obj = RegexFilter(include_patterns=["ERROR", "CRITICAL"])

        # Exclude DEBUG and TRACE logs
        filter_obj = RegexFilter(exclude_patterns=["DEBUG", "TRACE"])

        # Include ERROR logs but exclude timeout-related ones
        filter_obj = RegexFilter(
            include_patterns=["ERROR"],
            exclude_patterns=["timeout"]
        )

    Security:
        Patterns are validated at initialization. Invalid regex raises ValueError.
    """

    def __init__(
        self,
        include_patterns: Optional[List[str]] = None,
        exclude_patterns: Optional[List[str]] = None
    ):
        """
        Initialize RegexFilter with include/exclude patterns.

        Args:
            include_patterns: List of regex patterns. Lines must match at least one.
            exclude_patterns: List of regex patterns. Lines must not match any.

        Raises:
            ValueError: If any pattern is invalid regex.
        """
        self._include_compiled = self._compile_patterns(include_patterns)
        self._exclude_compiled = self._compile_patterns(exclude_patterns)
        self._include_raw = include_patterns or []
        self._exclude_raw = exclude_patterns or []

    def _compile_patterns(self, patterns: Optional[List[str]]) -> List[Pattern]:
        """
        Compile regex patterns, validating each one.

        Args:
            patterns: List of regex pattern strings

        Returns:
            List of compiled regex Pattern objects

        Raises:
            ValueError: If any pattern is invalid regex
        """
        if not patterns:
            return []

        compiled = []
        for pattern in patterns:
            try:
                compiled.append(re.compile(pattern))
            except re.error as e:
                raise ValueError(f"Invalid regex pattern '{pattern}': {e}")
        return compiled

    def apply(self, line: str) -> bool:
        """
        Apply filter to a log line.

        Logic:
        1. If include patterns exist, line must match at least one
        2. If exclude patterns exist, line must not match any
        3. Both conditions must be satisfied

        Args:
            line: Raw log line

        Returns:
            True if line passes filter, False otherwise
        """
        # Check include patterns (OR logic - must match at least one)
        if self._include_compiled:
            include_match = any(pattern.search(line) for pattern in self._include_compiled)
            if not include_match:
                return False

        # Check exclude patterns (OR logic - must not match any)
        if self._exclude_compiled:
            exclude_match = any(pattern.search(line) for pattern in self._exclude_compiled)
            if exclude_match:
                return False

        return True

    def name(self) -> str:
        """
        Return descriptive filter name.

        Returns:
            String like "RegexFilter(include=['ERROR', 'CRITICAL'], exclude=['DEBUG'])"
        """
        parts = []

        if self._include_raw:
            parts.append(f"include={self._include_raw}")

        if self._exclude_raw:
            parts.append(f"exclude={self._exclude_raw}")

        if not parts:
            return "RegexFilter(no patterns)"

        return f"RegexFilter({', '.join(parts)})"
