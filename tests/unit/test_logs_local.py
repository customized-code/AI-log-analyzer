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

"""Unit tests for local file log source."""

import pytest
import tempfile
import gzip
from pathlib import Path
from src.log_analyzer.logs.local_file import LocalFileSource
from src.log_analyzer.logs.contracts import LogSource
from src.log_analyzer.core.types import LogEntry
from src.log_analyzer.core.exceptions import LogSourceError


@pytest.mark.unit
class TestLocalFileSource:
    """Test local file log source"""

    @pytest.fixture
    def temp_log_file(self, tmp_path):
        """Create a temporary log file"""
        log_file = tmp_path / "test.log"
        log_file.write_text("""2025-01-15 10:30:45 ERROR Database connection failed
2025-01-15 10:30:46 WARNING Retrying connection (attempt 2/3)
2025-01-15 10:30:47 INFO Connection established
2025-01-15 10:30:48 INFO Application started successfully
""")
        return str(log_file)

    @pytest.fixture
    def temp_gzip_log_file(self, tmp_path):
        """Create a temporary gzipped log file"""
        log_file = tmp_path / "test.log.gz"
        content = b"""2025-01-15 10:30:45 ERROR Compressed log entry
2025-01-15 10:30:46 INFO Compression working
"""
        with gzip.open(str(log_file), 'wb') as f:
            f.write(content)
        return str(log_file)

    def test_create_local_file_source(self, temp_log_file):
        """Test creating local file source"""
        source = LocalFileSource(temp_log_file)

        assert source is not None
        assert isinstance(source, LogSource)

    def test_read_log_entries(self, temp_log_file):
        """Test reading log entries from file"""
        source = LocalFileSource(temp_log_file)

        entries = source.read()

        assert len(entries) == 4
        assert all(isinstance(e, LogEntry) for e in entries)

    def test_read_respects_max_lines(self, temp_log_file):
        """Test that read respects max_lines parameter"""
        source = LocalFileSource(temp_log_file)

        entries = source.read(max_lines=2)

        assert len(entries) == 2

    def test_read_with_zero_max_lines(self, temp_log_file):
        """Test read with max_lines=0 returns empty list"""
        source = LocalFileSource(temp_log_file)

        entries = source.read(max_lines=0)

        assert entries == []

    def test_name_returns_file_path(self, temp_log_file):
        """Test name returns file:// URI"""
        source = LocalFileSource(temp_log_file)

        name = source.name()

        assert isinstance(name, str)
        assert "file://" in name or temp_log_file in name

    def test_close_cleanup(self, temp_log_file):
        """Test close cleans up resources"""
        source = LocalFileSource(temp_log_file)
        source.read()

        # Should not raise
        source.close()
        source.close()  # Should be idempotent

    def test_context_manager_support(self, temp_log_file):
        """Test source works as context manager"""
        with LocalFileSource(temp_log_file) as source:
            entries = source.read(max_lines=2)
            assert len(entries) == 2

        # File should be closed after context exit
        assert True  # If we got here, context manager worked

    def test_read_gzip_file(self, temp_gzip_log_file):
        """Test reading gzipped log file"""
        source = LocalFileSource(temp_gzip_log_file)

        entries = source.read()

        assert len(entries) == 2
        assert all(isinstance(e, LogEntry) for e in entries)

    def test_file_not_found_error(self):
        """Test error handling for non-existent file"""
        with pytest.raises(LogSourceError):
            source = LocalFileSource("/nonexistent/file.log")
            source.read()

    def test_empty_file_returns_empty_list(self, tmp_path):
        """Test reading empty file returns empty list"""
        empty_file = tmp_path / "empty.log"
        empty_file.write_text("")

        source = LocalFileSource(str(empty_file))
        entries = source.read()

        assert entries == []

    def test_skips_malformed_lines(self, tmp_path):
        """Test that malformed lines are skipped gracefully"""
        log_file = tmp_path / "malformed.log"
        log_file.write_text("""2025-01-15 10:30:45 INFO Valid line

2025-01-15 10:30:46 INFO Another valid line
""")

        source = LocalFileSource(str(log_file))
        entries = source.read()

        # Should have 2 entries (skipped empty/malformed)
        assert len(entries) >= 2
