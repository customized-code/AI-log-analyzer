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

"""Tests for RegexFilter implementation."""

import pytest
from src.log_analyzer.logs.filters.contracts import LogFilter


class TestRegexFilter:
    """Test suite for RegexFilter implementation."""

    def test_regex_filter_implements_log_filter_interface(self):
        """RegexFilter must implement LogFilter interface."""
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        # Should be a subclass of LogFilter
        assert issubclass(RegexFilter, LogFilter)

    def test_regex_filter_include_matches(self):
        """Lines matching include pattern should pass filter."""
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        filter_obj = RegexFilter(include_patterns=["ERROR", "CRITICAL"])

        # Should match ERROR
        assert filter_obj.apply("2025-01-15 10:00:00 ERROR Database connection failed") is True
        # Should match CRITICAL
        assert filter_obj.apply("2025-01-15 10:01:00 CRITICAL System shutdown") is True

    def test_regex_filter_include_no_match(self):
        """Lines not matching include pattern should be filtered out."""
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        filter_obj = RegexFilter(include_patterns=["ERROR", "CRITICAL"])

        # Should not match INFO
        assert filter_obj.apply("2025-01-15 10:00:00 INFO Application started") is False
        # Should not match DEBUG
        assert filter_obj.apply("2025-01-15 10:01:00 DEBUG Variable x = 5") is False

    def test_regex_filter_exclude_matches(self):
        """Lines matching exclude pattern should be filtered out."""
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        filter_obj = RegexFilter(exclude_patterns=["DEBUG", "TRACE"])

        # Should exclude DEBUG
        assert filter_obj.apply("2025-01-15 10:00:00 DEBUG Variable x = 5") is False
        # Should exclude TRACE
        assert filter_obj.apply("2025-01-15 10:01:00 TRACE Function entry") is False

    def test_regex_filter_exclude_no_match(self):
        """Lines not matching exclude pattern should pass filter."""
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        filter_obj = RegexFilter(exclude_patterns=["DEBUG", "TRACE"])

        # Should pass ERROR
        assert filter_obj.apply("2025-01-15 10:00:00 ERROR Connection timeout") is True
        # Should pass INFO
        assert filter_obj.apply("2025-01-15 10:01:00 INFO Request processed") is True

    def test_regex_filter_include_and_exclude(self):
        """Lines must match include AND not match exclude."""
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        filter_obj = RegexFilter(
            include_patterns=["ERROR"],
            exclude_patterns=["timeout"]
        )

        # Should pass: has ERROR, no timeout
        assert filter_obj.apply("2025-01-15 10:00:00 ERROR Connection failed") is True
        # Should fail: has ERROR but also has timeout
        assert filter_obj.apply("2025-01-15 10:01:00 ERROR Connection timeout") is False
        # Should fail: no ERROR
        assert filter_obj.apply("2025-01-15 10:02:00 INFO Application started") is False

    def test_regex_filter_case_sensitive(self):
        """Regex patterns should be case-sensitive by default."""
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        filter_obj = RegexFilter(include_patterns=["ERROR"])

        # Should match ERROR (uppercase)
        assert filter_obj.apply("2025-01-15 10:00:00 ERROR Connection failed") is True
        # Should not match error (lowercase)
        assert filter_obj.apply("2025-01-15 10:01:00 error connection failed") is False

    def test_regex_filter_case_insensitive_pattern(self):
        """Regex patterns can use (?i) for case-insensitive matching."""
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        filter_obj = RegexFilter(include_patterns=["(?i)error"])

        # Should match ERROR (uppercase)
        assert filter_obj.apply("2025-01-15 10:00:00 ERROR Connection failed") is True
        # Should match error (lowercase)
        assert filter_obj.apply("2025-01-15 10:01:00 error connection failed") is True
        # Should match ErRoR (mixed case)
        assert filter_obj.apply("2025-01-15 10:02:00 ErRoR connection failed") is True

    def test_regex_filter_complex_pattern(self):
        """Regex patterns can use full regex syntax."""
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        # Pattern: lines with "ERROR" followed by digits
        filter_obj = RegexFilter(include_patterns=[r"ERROR.*\d+"])

        # Should match: ERROR with number
        assert filter_obj.apply("2025-01-15 10:00:00 ERROR Code 500") is True
        # Should not match: ERROR without number
        assert filter_obj.apply("2025-01-15 10:01:00 ERROR Connection failed") is False

    def test_regex_filter_no_patterns_passes_all(self):
        """Filter with no patterns should pass all lines."""
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        filter_obj = RegexFilter()

        # Should pass any line
        assert filter_obj.apply("2025-01-15 10:00:00 ERROR Connection failed") is True
        assert filter_obj.apply("2025-01-15 10:01:00 INFO Application started") is True
        assert filter_obj.apply("Completely random text") is True

    def test_regex_filter_empty_pattern_lists(self):
        """Filter with empty pattern lists should pass all lines."""
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        filter_obj = RegexFilter(include_patterns=[], exclude_patterns=[])

        # Should pass any line
        assert filter_obj.apply("2025-01-15 10:00:00 ERROR Connection failed") is True
        assert filter_obj.apply("2025-01-15 10:01:00 INFO Application started") is True

    def test_regex_filter_name_method(self):
        """name() method should return descriptive filter name."""
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        # With include patterns only
        filter_obj = RegexFilter(include_patterns=["ERROR", "CRITICAL"])
        assert "RegexFilter" in filter_obj.name()
        assert "include" in filter_obj.name().lower() or "ERROR" in filter_obj.name()

        # With exclude patterns only
        filter_obj = RegexFilter(exclude_patterns=["DEBUG"])
        assert "RegexFilter" in filter_obj.name()
        assert "exclude" in filter_obj.name().lower() or "DEBUG" in filter_obj.name()

        # With both
        filter_obj = RegexFilter(include_patterns=["ERROR"], exclude_patterns=["DEBUG"])
        name = filter_obj.name()
        assert "RegexFilter" in name

    def test_regex_filter_invalid_pattern_raises_at_init(self):
        """Invalid regex pattern should raise error at initialization."""
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter
        import re

        # Invalid regex: unclosed bracket
        with pytest.raises((ValueError, re.error)):
            RegexFilter(include_patterns=["ERROR["])

        # Invalid regex: unclosed group
        with pytest.raises((ValueError, re.error)):
            RegexFilter(exclude_patterns=["(ERROR"])

    def test_regex_filter_multiple_include_patterns_or_logic(self):
        """Multiple include patterns should use OR logic (match any)."""
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        filter_obj = RegexFilter(include_patterns=["ERROR", "WARNING", "CRITICAL"])

        # Should match first pattern
        assert filter_obj.apply("2025-01-15 10:00:00 ERROR Connection failed") is True
        # Should match second pattern
        assert filter_obj.apply("2025-01-15 10:01:00 WARNING Low memory") is True
        # Should match third pattern
        assert filter_obj.apply("2025-01-15 10:02:00 CRITICAL System failure") is True
        # Should not match any pattern
        assert filter_obj.apply("2025-01-15 10:03:00 INFO Application started") is False

    def test_regex_filter_multiple_exclude_patterns_or_logic(self):
        """Multiple exclude patterns should use OR logic (exclude if any match)."""
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        filter_obj = RegexFilter(exclude_patterns=["DEBUG", "TRACE", "VERBOSE"])

        # Should exclude first pattern
        assert filter_obj.apply("2025-01-15 10:00:00 DEBUG Variable x = 5") is False
        # Should exclude second pattern
        assert filter_obj.apply("2025-01-15 10:01:00 TRACE Function entry") is False
        # Should exclude third pattern
        assert filter_obj.apply("2025-01-15 10:02:00 VERBOSE Detailed info") is False
        # Should not exclude
        assert filter_obj.apply("2025-01-15 10:03:00 ERROR Connection failed") is True

    def test_regex_filter_empty_line(self):
        """Empty lines should be handled gracefully."""
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        # With include pattern - empty line should not match
        filter_obj = RegexFilter(include_patterns=["ERROR"])
        assert filter_obj.apply("") is False

        # With exclude pattern - empty line should pass
        filter_obj = RegexFilter(exclude_patterns=["DEBUG"])
        assert filter_obj.apply("") is True

        # With no patterns - empty line should pass
        filter_obj = RegexFilter()
        assert filter_obj.apply("") is True
