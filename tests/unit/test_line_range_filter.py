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

"""Tests for LineRangeFilter implementation."""

import pytest
from src.log_analyzer.logs.filters.contracts import LogFilter


class TestLineRangeFilter:
    """Test suite for LineRangeFilter implementation."""

    def test_line_range_filter_implements_log_filter_interface(self):
        """LineRangeFilter must implement LogFilter interface."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        # Should be a subclass of LogFilter
        assert issubclass(LineRangeFilter, LogFilter)

    def test_line_range_filter_first_n_lines(self):
        """Filter should pass first N lines, then reject rest."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        filter_obj = LineRangeFilter(first_n=3)

        # First 3 lines should pass
        assert filter_obj.apply("Line 1") is True
        assert filter_obj.apply("Line 2") is True
        assert filter_obj.apply("Line 3") is True

        # Lines 4+ should be rejected
        assert filter_obj.apply("Line 4") is False
        assert filter_obj.apply("Line 5") is False

    def test_line_range_filter_last_n_lines(self):
        """Filter should buffer and only pass last N lines."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        filter_obj = LineRangeFilter(last_n=2)

        # Collect lines during apply phase
        lines = [
            "Line 1",
            "Line 2",
            "Line 3",
            "Line 4",
            "Line 5"
        ]

        # Apply all lines (buffering)
        for line in lines:
            filter_obj.apply(line)

        # Get filtered lines (last 2)
        result = filter_obj.get_filtered_lines()
        assert len(result) == 2
        assert result[0] == "Line 4"
        assert result[1] == "Line 5"

    def test_line_range_filter_first_n_zero_invalid(self):
        """first_n must be greater than 0."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        with pytest.raises(ValueError, match="greater than 0"):
            LineRangeFilter(first_n=0)

    def test_line_range_filter_last_n_zero_invalid(self):
        """last_n must be greater than 0."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        with pytest.raises(ValueError, match="greater than 0"):
            LineRangeFilter(last_n=0)

    def test_line_range_filter_first_n_negative_invalid(self):
        """first_n cannot be negative."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        with pytest.raises(ValueError, match="greater than 0"):
            LineRangeFilter(first_n=-10)

    def test_line_range_filter_last_n_negative_invalid(self):
        """last_n cannot be negative."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        with pytest.raises(ValueError, match="greater than 0"):
            LineRangeFilter(last_n=-5)

    def test_line_range_filter_both_parameters_invalid(self):
        """Cannot specify both first_n and last_n."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        with pytest.raises(ValueError, match="mutually exclusive"):
            LineRangeFilter(first_n=10, last_n=10)

    def test_line_range_filter_no_parameters_invalid(self):
        """Must specify either first_n or last_n."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        with pytest.raises(ValueError, match="Must specify"):
            LineRangeFilter()

    def test_line_range_filter_name_method_first_n(self):
        """name() should describe first_n filter."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        filter_obj = LineRangeFilter(first_n=100)
        assert "LineRangeFilter" in filter_obj.name()
        assert "first_n=100" in filter_obj.name()

    def test_line_range_filter_name_method_last_n(self):
        """name() should describe last_n filter."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        filter_obj = LineRangeFilter(last_n=500)
        assert "LineRangeFilter" in filter_obj.name()
        assert "last_n=500" in filter_obj.name()

    def test_line_range_filter_first_n_exact_count(self):
        """If exactly N lines, all should pass."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        filter_obj = LineRangeFilter(first_n=3)

        # Exactly 3 lines
        assert filter_obj.apply("Line 1") is True
        assert filter_obj.apply("Line 2") is True
        assert filter_obj.apply("Line 3") is True

    def test_line_range_filter_first_n_fewer_lines(self):
        """If fewer than N lines, all should pass."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        filter_obj = LineRangeFilter(first_n=10)

        # Only 3 lines (fewer than 10)
        assert filter_obj.apply("Line 1") is True
        assert filter_obj.apply("Line 2") is True
        assert filter_obj.apply("Line 3") is True

    def test_line_range_filter_last_n_fewer_lines(self):
        """If fewer than N lines, return all lines."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        filter_obj = LineRangeFilter(last_n=10)

        # Only 3 lines (fewer than 10)
        lines = ["Line 1", "Line 2", "Line 3"]
        for line in lines:
            filter_obj.apply(line)

        result = filter_obj.get_filtered_lines()
        assert len(result) == 3
        assert result == lines

    def test_line_range_filter_last_n_buffer_efficiency(self):
        """last_n should only buffer N lines (not all lines)."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        filter_obj = LineRangeFilter(last_n=3)

        # Process many lines
        for i in range(1000):
            filter_obj.apply(f"Line {i+1}")

        # Should only have last 3 lines buffered
        result = filter_obj.get_filtered_lines()
        assert len(result) == 3
        assert result[0] == "Line 998"
        assert result[1] == "Line 999"
        assert result[2] == "Line 1000"

    def test_line_range_filter_first_n_stateful(self):
        """first_n filter maintains state across apply() calls."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        filter_obj = LineRangeFilter(first_n=2)

        # Create new filter each time (stateless) vs reuse (stateful)
        # Stateful: counter persists
        assert filter_obj.apply("Line 1") is True  # counter = 1
        assert filter_obj.apply("Line 2") is True  # counter = 2
        assert filter_obj.apply("Line 3") is False  # counter = 3 > first_n

    def test_line_range_filter_last_n_requires_finalization(self):
        """last_n filter requires get_filtered_lines() to return results."""
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        filter_obj = LineRangeFilter(last_n=2)

        # apply() always returns True during buffering
        assert filter_obj.apply("Line 1") is True
        assert filter_obj.apply("Line 2") is True
        assert filter_obj.apply("Line 3") is True

        # Must call get_filtered_lines() to get last N
        result = filter_obj.get_filtered_lines()
        assert len(result) == 2
        assert result[0] == "Line 2"
        assert result[1] == "Line 3"
