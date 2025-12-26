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

"""Tests for TimestampFilter implementation."""

import pytest
from src.log_analyzer.logs.filters.contracts import LogFilter


class TestTimestampFilter:
    """Test suite for TimestampFilter implementation."""

    def test_timestamp_filter_implements_log_filter_interface(self):
        """TimestampFilter must implement LogFilter interface."""
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        # Should be a subclass of LogFilter
        assert issubclass(TimestampFilter, LogFilter)

    def test_timestamp_filter_start_time_only(self):
        """Filter should pass lines after start_time."""
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        filter_obj = TimestampFilter(
            start_time="2025-01-15 10:00:00",
            format="%Y-%m-%d %H:%M:%S"
        )

        # Before start_time - should fail
        assert filter_obj.apply("2025-01-15 09:59:59 INFO Early log") is False

        # At start_time - should pass (inclusive)
        assert filter_obj.apply("2025-01-15 10:00:00 ERROR At start") is True

        # After start_time - should pass
        assert filter_obj.apply("2025-01-15 10:00:01 ERROR After start") is True
        assert filter_obj.apply("2025-01-15 11:00:00 ERROR Much later") is True

    def test_timestamp_filter_end_time_only(self):
        """Filter should pass lines before end_time."""
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        filter_obj = TimestampFilter(
            end_time="2025-01-15 11:00:00",
            format="%Y-%m-%d %H:%M:%S"
        )

        # Before end_time - should pass
        assert filter_obj.apply("2025-01-15 10:00:00 INFO Before end") is True

        # At end_time - should pass (inclusive)
        assert filter_obj.apply("2025-01-15 11:00:00 INFO At end") is True

        # After end_time - should fail
        assert filter_obj.apply("2025-01-15 11:00:01 INFO After end") is False

    def test_timestamp_filter_start_and_end_time(self):
        """Filter should pass lines within time range."""
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        filter_obj = TimestampFilter(
            start_time="2025-01-15 10:00:00",
            end_time="2025-01-15 11:00:00",
            format="%Y-%m-%d %H:%M:%S"
        )

        # Before range - fail
        assert filter_obj.apply("2025-01-15 09:59:59 INFO Too early") is False

        # Start of range - pass
        assert filter_obj.apply("2025-01-15 10:00:00 INFO At start") is True

        # Within range - pass
        assert filter_obj.apply("2025-01-15 10:30:00 INFO Middle") is True

        # End of range - pass
        assert filter_obj.apply("2025-01-15 11:00:00 INFO At end") is True

        # After range - fail
        assert filter_obj.apply("2025-01-15 11:00:01 INFO Too late") is False

    def test_timestamp_filter_custom_format(self):
        """Filter should work with custom datetime formats."""
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        # Format: date only (no time)
        filter_obj = TimestampFilter(
            start_time="2025-01-15",
            end_time="2025-01-16",
            format="%Y-%m-%d"
        )

        assert filter_obj.apply("2025-01-14 Start of log") is False
        assert filter_obj.apply("2025-01-15 Within range") is True
        assert filter_obj.apply("2025-01-16 At end") is True
        assert filter_obj.apply("2025-01-17 After range") is False

    def test_timestamp_filter_no_timestamp_in_line_fails(self):
        """Lines without parseable timestamp should be rejected."""
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        filter_obj = TimestampFilter(
            start_time="2025-01-15 10:00:00",
            format="%Y-%m-%d %H:%M:%S"
        )

        # No timestamp in line
        assert filter_obj.apply("ERROR Connection failed") is False
        assert filter_obj.apply("Just some random text") is False

    def test_timestamp_filter_malformed_timestamp_fails(self):
        """Lines with malformed timestamp should be rejected."""
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        filter_obj = TimestampFilter(
            start_time="2025-01-15 10:00:00",
            format="%Y-%m-%d %H:%M:%S"
        )

        # Invalid date
        assert filter_obj.apply("2025-13-45 25:99:99 ERROR Bad timestamp") is False

        # Wrong format
        assert filter_obj.apply("Jan 15, 2025 ERROR Different format") is False

    def test_timestamp_filter_timestamp_anywhere_in_line(self):
        """Timestamp can appear anywhere in line."""
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        filter_obj = TimestampFilter(
            start_time="2025-01-15 10:00:00",
            format="%Y-%m-%d %H:%M:%S"
        )

        # Timestamp at start (typical)
        assert filter_obj.apply("2025-01-15 10:00:00 ERROR Connection failed") is True

        # Timestamp at end
        assert filter_obj.apply("ERROR Connection failed 2025-01-15 10:00:00") is True

        # Timestamp in middle
        assert filter_obj.apply("ERROR 2025-01-15 10:00:00 Connection failed") is True

    def test_timestamp_filter_name_method(self):
        """name() should describe the timestamp filter."""
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        # With both start and end
        filter_obj = TimestampFilter(
            start_time="2025-01-15 10:00:00",
            end_time="2025-01-15 11:00:00",
            format="%Y-%m-%d %H:%M:%S"
        )
        name = filter_obj.name()
        assert "TimestampFilter" in name
        assert "2025-01-15 10:00:00" in name
        assert "2025-01-15 11:00:00" in name

    def test_timestamp_filter_no_times_invalid(self):
        """Must specify at least one of start_time or end_time."""
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        with pytest.raises(ValueError, match="at least one"):
            TimestampFilter(format="%Y-%m-%d %H:%M:%S")

    def test_timestamp_filter_invalid_start_time_format(self):
        """start_time must match format."""
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        with pytest.raises(ValueError, match="Invalid datetime"):
            TimestampFilter(
                start_time="2025-01-15",  # No time component
                format="%Y-%m-%d %H:%M:%S"  # Expects time
            )

    def test_timestamp_filter_invalid_end_time_format(self):
        """end_time must match format."""
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        with pytest.raises(ValueError, match="Invalid datetime"):
            TimestampFilter(
                end_time="not-a-date",
                format="%Y-%m-%d %H:%M:%S"
            )

    def test_timestamp_filter_default_format(self):
        """Default format should be %Y-%m-%d %H:%M:%S."""
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        # Should work without specifying format
        filter_obj = TimestampFilter(start_time="2025-01-15 10:00:00")
        assert filter_obj.apply("2025-01-15 10:00:00 INFO Log line") is True

    def test_timestamp_filter_first_match_only(self):
        """Should use first timestamp found in line."""
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        filter_obj = TimestampFilter(
            start_time="2025-01-15 10:00:00",
            format="%Y-%m-%d %H:%M:%S"
        )

        # Line with two timestamps - first one is within range, second is not
        # Should pass because first timestamp is used
        assert filter_obj.apply("2025-01-15 10:00:00 ERROR (logged at 2025-01-15 09:00:00)") is True

    def test_timestamp_filter_microseconds_format(self):
        """Should handle format with microseconds."""
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        filter_obj = TimestampFilter(
            start_time="2025-01-15 10:00:00.500",
            format="%Y-%m-%d %H:%M:%S.%f"
        )

        assert filter_obj.apply("2025-01-15 10:00:00.499000 INFO Before") is False
        assert filter_obj.apply("2025-01-15 10:00:00.500000 INFO At start") is True
        assert filter_obj.apply("2025-01-15 10:00:00.501000 INFO After") is True
