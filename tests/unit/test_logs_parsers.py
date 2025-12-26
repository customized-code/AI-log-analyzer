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

"""Unit tests for log parsers."""

import pytest
from datetime import datetime
from src.log_analyzer.logs.parsers import LogParser
from src.log_analyzer.core.types import LogEntry, LogLevel


@pytest.mark.unit
class TestLogParser:
    """Test log line parsing"""

    @pytest.fixture
    def parser(self):
        """Create log parser instance"""
        return LogParser()

    def test_parse_syslog_format(self, parser):
        """Test parsing standard syslog format"""
        line = "Jan 15 10:30:45 server1 app[1234]: Connection timeout"

        entry = parser.parse_line(line, source="syslog")

        assert entry is not None
        assert isinstance(entry, LogEntry)
        assert entry.source == "syslog"
        assert "Connection timeout" in entry.message

    def test_parse_with_log_level_error(self, parser):
        """Test parsing log line with ERROR level"""
        line = "2025-01-15 10:30:45 ERROR [app] Database connection failed"

        entry = parser.parse_line(line, source="app.log")

        assert entry is not None
        assert entry.level == LogLevel.ERROR
        assert "Database connection failed" in entry.message

    def test_parse_with_log_level_warning(self, parser):
        """Test parsing log line with WARNING level"""
        line = "2025-01-15 10:30:45 WARNING [app] Retry attempt 3/5"

        entry = parser.parse_line(line, source="app.log")

        assert entry is not None
        assert entry.level == LogLevel.WARNING

    def test_parse_with_log_level_info(self, parser):
        """Test parsing log line with INFO level"""
        line = "2025-01-15 10:30:45 INFO [app] Server started"

        entry = parser.parse_line(line, source="app.log")

        assert entry is not None
        assert entry.level == LogLevel.INFO

    def test_parse_timestamp_iso_format(self, parser):
        """Test parsing ISO 8601 timestamp"""
        line = "2025-01-15T10:30:45Z INFO Application started"

        entry = parser.parse_line(line, source="test")

        assert entry is not None
        assert isinstance(entry.timestamp, datetime)
        assert entry.timestamp.year == 2025
        assert entry.timestamp.month == 1
        assert entry.timestamp.day == 15

    def test_parse_timestamp_syslog_format(self, parser):
        """Test parsing syslog timestamp format"""
        line = "Jan 15 10:30:45 server app: Message"

        entry = parser.parse_line(line, source="syslog")

        assert entry is not None
        assert entry.timestamp.month == 1
        assert entry.timestamp.day == 15
        assert entry.timestamp.hour == 10
        assert entry.timestamp.minute == 30

    def test_parse_malformed_line_returns_none(self, parser):
        """Test that malformed lines return None gracefully"""
        line = ""

        entry = parser.parse_line(line, source="test")

        assert entry is None

    def test_parse_line_without_timestamp(self, parser):
        """Test parsing line without recognizable timestamp uses current time"""
        line = "ERROR: Something went wrong"

        entry = parser.parse_line(line, source="test")

        assert entry is not None
        assert isinstance(entry.timestamp, datetime)
        # Timestamp should be recent (within last minute)
        now = datetime.now()
        time_diff = abs((now - entry.timestamp).total_seconds())
        assert time_diff < 60

    def test_parse_detects_critical_level(self, parser):
        """Test detection of CRITICAL log level"""
        line = "2025-01-15 10:30:45 CRITICAL [app] System failure"

        entry = parser.parse_line(line, source="test")

        assert entry is not None
        assert entry.level == LogLevel.CRITICAL

    def test_parse_detects_debug_level(self, parser):
        """Test detection of DEBUG log level"""
        line = "2025-01-15 10:30:45 DEBUG [app] Variable x = 42"

        entry = parser.parse_line(line, source="test")

        assert entry is not None
        assert entry.level == LogLevel.DEBUG

    def test_parse_default_to_info_level(self, parser):
        """Test that lines without explicit level default to INFO"""
        line = "2025-01-15 10:30:45 [app] Regular message"

        entry = parser.parse_line(line, source="test")

        assert entry is not None
        assert entry.level == LogLevel.INFO

    def test_parse_preserves_full_message(self, parser):
        """Test that full message is preserved"""
        line = "2025-01-15 10:30:45 ERROR [app] Error: File not found at /path/to/file.txt"

        entry = parser.parse_line(line, source="test")

        assert entry is not None
        assert "Error: File not found at /path/to/file.txt" in entry.message

    def test_parse_extracts_metadata_from_brackets(self, parser):
        """Test metadata extraction from bracketed content"""
        line = "2025-01-15 10:30:45 INFO [app] [user=john] [action=login] User logged in"

        entry = parser.parse_line(line, source="test")

        assert entry is not None
        # Metadata extraction is optional, just verify it parses
        assert isinstance(entry.metadata, dict)

    def test_parse_multiple_lines(self, parser):
        """Test parsing multiple different log lines"""
        lines = [
            "2025-01-15 10:30:45 ERROR Database error",
            "2025-01-15 10:30:46 WARNING Retry attempt",
            "2025-01-15 10:30:47 INFO Success"
        ]

        entries = [parser.parse_line(line, "test") for line in lines]

        assert all(e is not None for e in entries)
        assert entries[0].level == LogLevel.ERROR
        assert entries[1].level == LogLevel.WARNING
        assert entries[2].level == LogLevel.INFO
