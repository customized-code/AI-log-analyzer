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

"""Tests for LocalFileSource with filter integration."""

import pytest
import tempfile
from pathlib import Path


class TestLocalFileSourceWithFilters:
    """Test suite for LocalFileSource with filter integration."""

    def test_local_file_source_no_filters(self, tmp_path):
        """LocalFileSource without filters should return all valid log entries."""
        from src.log_analyzer.logs.local_file import LocalFileSource

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text(
            "2025-01-15 10:00:00 ERROR Connection failed\n"
            "2025-01-15 10:01:00 INFO Retrying\n"
            "2025-01-15 10:02:00 DEBUG Details\n"
        )

        # Read without filters
        source = LocalFileSource(str(log_file))
        entries = source.read()
        source.close()

        assert len(entries) == 3

    def test_local_file_source_with_single_regex_filter(self, tmp_path):
        """LocalFileSource with RegexFilter should filter lines."""
        from src.log_analyzer.logs.local_file import LocalFileSource
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text(
            "2025-01-15 10:00:00 ERROR Connection failed\n"
            "2025-01-15 10:01:00 INFO Retrying\n"
            "2025-01-15 10:02:00 ERROR Timeout\n"
            "2025-01-15 10:03:00 DEBUG Details\n"
        )

        # Create filter: include only ERROR lines
        filter_obj = RegexFilter(include_patterns=["ERROR"])

        # Read with filter
        source = LocalFileSource(str(log_file), filters=[filter_obj])
        entries = source.read()
        source.close()

        # Should only get ERROR lines
        assert len(entries) == 2
        # Note: LogParser strips log level from message, so check level field
        from src.log_analyzer.core.types import LogLevel
        assert all(entry.level == LogLevel.ERROR for entry in entries)

    def test_local_file_source_with_multiple_filters(self, tmp_path):
        """LocalFileSource with multiple filters should apply all filters in sequence."""
        from src.log_analyzer.logs.local_file import LocalFileSource
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        # Create test log file with 10 lines
        log_file = tmp_path / "test.log"
        lines = [f"2025-01-15 10:0{i}:00 ERROR Error {i}\n" for i in range(10)]
        log_file.write_text("".join(lines))

        # Filter 1: Include only ERROR (all lines have ERROR)
        # Filter 2: First 3 lines only
        filter1 = RegexFilter(include_patterns=["ERROR"])
        filter2 = LineRangeFilter(first_n=3)

        # Read with both filters
        source = LocalFileSource(str(log_file), filters=[filter1, filter2])
        entries = source.read()
        source.close()

        # Should get only first 3 ERROR lines
        assert len(entries) == 3

    def test_local_file_source_filters_exclude_lines(self, tmp_path):
        """LocalFileSource filters should exclude lines that don't match."""
        from src.log_analyzer.logs.local_file import LocalFileSource
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text(
            "2025-01-15 10:00:00 ERROR Connection failed\n"
            "2025-01-15 10:01:00 INFO Retrying\n"
            "2025-01-15 10:02:00 ERROR Timeout\n"
            "2025-01-15 10:03:00 DEBUG Details\n"
            "2025-01-15 10:04:00 WARNING High latency\n"
        )

        # Filter: include ERROR, exclude "Timeout"
        filter_obj = RegexFilter(
            include_patterns=["ERROR"],
            exclude_patterns=["Timeout"]
        )

        source = LocalFileSource(str(log_file), filters=[filter_obj])
        entries = source.read()
        source.close()

        # Should only get one ERROR line (not Timeout)
        assert len(entries) == 1
        assert "Connection failed" in entries[0].message

    def test_local_file_source_filters_applied_before_parsing(self, tmp_path):
        """Filters should be applied to raw lines before LogParser."""
        from src.log_analyzer.logs.local_file import LocalFileSource
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        # Create test log file with malformed line
        log_file = tmp_path / "test.log"
        log_file.write_text(
            "2025-01-15 10:00:00 ERROR Connection failed\n"
            "This is a malformed line without timestamp\n"
            "2025-01-15 10:02:00 ERROR Timeout\n"
        )

        # Filter: include only lines with ERROR
        filter_obj = RegexFilter(include_patterns=["ERROR"])

        source = LocalFileSource(str(log_file), filters=[filter_obj])
        entries = source.read()
        source.close()

        # Should get 2 ERROR lines (malformed line excluded by filter)
        assert len(entries) == 2

    def test_local_file_source_timestamp_filter(self, tmp_path):
        """LocalFileSource with TimestampFilter should filter by time range."""
        from src.log_analyzer.logs.local_file import LocalFileSource
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text(
            "2025-01-15 10:00:00 ERROR Connection failed\n"
            "2025-01-15 10:30:00 INFO Retrying\n"
            "2025-01-15 11:00:00 ERROR Timeout\n"
            "2025-01-15 11:30:00 DEBUG Details\n"
        )

        # Filter: Only logs between 10:15 and 11:15
        filter_obj = TimestampFilter(
            start_time="2025-01-15 10:15:00",
            end_time="2025-01-15 11:15:00",
            format="%Y-%m-%d %H:%M:%S"
        )

        source = LocalFileSource(str(log_file), filters=[filter_obj])
        entries = source.read()
        source.close()

        # Should get 2 lines in time range
        assert len(entries) == 2
        assert "10:30:00" in entries[0].message or "Retrying" in entries[0].message
        assert "11:00:00" in entries[1].message or "Timeout" in entries[1].message

    def test_local_file_source_filters_with_max_lines(self, tmp_path):
        """LocalFileSource filters should work with max_lines parameter."""
        from src.log_analyzer.logs.local_file import LocalFileSource
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        # Create test log file with 10 ERROR lines
        log_file = tmp_path / "test.log"
        lines = [f"2025-01-15 10:0{i}:00 ERROR Error {i}\n" for i in range(10)]
        log_file.write_text("".join(lines))

        # Filter: include ERROR
        filter_obj = RegexFilter(include_patterns=["ERROR"])

        # Read with max_lines=5
        source = LocalFileSource(str(log_file), filters=[filter_obj])
        entries = source.read(max_lines=5)
        source.close()

        # Should get only 5 entries (max_lines limit)
        assert len(entries) == 5

    def test_local_file_source_empty_filters_list(self, tmp_path):
        """LocalFileSource with empty filters list should behave like no filters."""
        from src.log_analyzer.logs.local_file import LocalFileSource

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text(
            "2025-01-15 10:00:00 ERROR Connection failed\n"
            "2025-01-15 10:01:00 INFO Retrying\n"
        )

        # Empty filters list
        source = LocalFileSource(str(log_file), filters=[])
        entries = source.read()
        source.close()

        assert len(entries) == 2

    def test_local_file_source_none_filters(self, tmp_path):
        """LocalFileSource with filters=None should behave like no filters."""
        from src.log_analyzer.logs.local_file import LocalFileSource

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text(
            "2025-01-15 10:00:00 ERROR Connection failed\n"
            "2025-01-15 10:01:00 INFO Retrying\n"
        )

        # None filters
        source = LocalFileSource(str(log_file), filters=None)
        entries = source.read()
        source.close()

        assert len(entries) == 2

    def test_local_file_source_filters_all_lines_rejected(self, tmp_path):
        """LocalFileSource with filter that rejects all lines should return empty list."""
        from src.log_analyzer.logs.local_file import LocalFileSource
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text(
            "2025-01-15 10:00:00 ERROR Connection failed\n"
            "2025-01-15 10:01:00 INFO Retrying\n"
        )

        # Filter: include only lines with "CRITICAL" (none exist)
        filter_obj = RegexFilter(include_patterns=["CRITICAL"])

        source = LocalFileSource(str(log_file), filters=[filter_obj])
        entries = source.read()
        source.close()

        assert len(entries) == 0

    def test_local_file_source_filters_order_matters(self, tmp_path):
        """Filter order should affect results (LineRangeFilter first vs last)."""
        from src.log_analyzer.logs.local_file import LocalFileSource
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        # Create test log file with mixed ERROR and INFO
        log_file = tmp_path / "test.log"
        log_file.write_text(
            "2025-01-15 10:00:00 INFO Line 1\n"
            "2025-01-15 10:01:00 ERROR Line 2\n"
            "2025-01-15 10:02:00 INFO Line 3\n"
            "2025-01-15 10:03:00 ERROR Line 4\n"
            "2025-01-15 10:04:00 INFO Line 5\n"
        )

        # Order 1: LineRange first (first 3 lines), then ERROR
        filter1 = LineRangeFilter(first_n=3)
        filter2 = RegexFilter(include_patterns=["ERROR"])

        source1 = LocalFileSource(str(log_file), filters=[filter1, filter2])
        entries1 = source1.read()
        source1.close()

        # Should get 1 ERROR (only line 2 is ERROR in first 3 lines)
        assert len(entries1) == 1

        # Order 2: ERROR first, then LineRange (first 3 ERROR lines)
        filter3 = RegexFilter(include_patterns=["ERROR"])
        filter4 = LineRangeFilter(first_n=3)

        source2 = LocalFileSource(str(log_file), filters=[filter3, filter4])
        entries2 = source2.read()
        source2.close()

        # Should get 2 ERROR lines (all ERROR lines, but limited to first 3 passing lines)
        assert len(entries2) == 2

    def test_local_file_source_gzip_with_filters(self, tmp_path):
        """LocalFileSource should support filters with gzip files."""
        import gzip
        from src.log_analyzer.logs.local_file import LocalFileSource
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        # Create gzip test log file
        log_file = tmp_path / "test.log.gz"
        with gzip.open(str(log_file), 'wt', encoding='utf-8') as f:
            f.write(
                "2025-01-15 10:00:00 ERROR Connection failed\n"
                "2025-01-15 10:01:00 INFO Retrying\n"
                "2025-01-15 10:02:00 ERROR Timeout\n"
            )

        # Filter: include only ERROR
        filter_obj = RegexFilter(include_patterns=["ERROR"])

        source = LocalFileSource(str(log_file), filters=[filter_obj])
        entries = source.read()
        source.close()

        assert len(entries) == 2
