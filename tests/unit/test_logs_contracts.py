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

"""Contract tests for log source interface compliance."""

import pytest
from abc import ABC
from typing import List
from src.log_analyzer.core.types import LogEntry


@pytest.mark.contract
class TestLogSourceContract:
    """
    Contract tests to ensure all log sources implement required interface.

    These tests verify that any class claiming to be a LogSource:
    - Implements all required methods
    - Returns correct types
    - Handles errors appropriately
    """

    def test_log_source_is_abstract(self):
        """Contract: LogSource must be an abstract base class"""
        from src.log_analyzer.logs.contracts import LogSource

        assert issubclass(LogSource, ABC)

        # Should not be instantiable directly
        with pytest.raises(TypeError):
            LogSource()

    def test_log_source_has_required_methods(self):
        """Contract: LogSource must define required abstract methods"""
        from src.log_analyzer.logs.contracts import LogSource

        # Check abstract methods exist
        abstract_methods = LogSource.__abstractmethods__

        assert 'read' in abstract_methods
        assert 'name' in abstract_methods
        assert 'close' in abstract_methods

    def test_read_signature(self):
        """Contract: read must accept max_lines parameter"""
        from src.log_analyzer.logs.contracts import LogSource
        import inspect

        sig = inspect.signature(LogSource.read)
        params = list(sig.parameters.keys())

        assert 'max_lines' in params

    def test_name_signature(self):
        """Contract: name must exist and return string"""
        from src.log_analyzer.logs.contracts import LogSource
        import inspect

        sig = inspect.signature(LogSource.name)
        # Should have minimal parameters (just self)
        params = [p for p in sig.parameters.keys() if p != 'self']
        assert len(params) == 0

    def test_close_signature(self):
        """Contract: close must exist for cleanup"""
        from src.log_analyzer.logs.contracts import LogSource
        import inspect

        sig = inspect.signature(LogSource.close)
        # Should have minimal parameters (just self)
        params = [p for p in sig.parameters.keys() if p != 'self']
        assert len(params) == 0


@pytest.mark.contract
class TestLogSourceImplementation:
    """
    Contract tests for concrete log source implementations.

    These tests use a mock source to verify the contract behavior.
    """

    @pytest.fixture
    def mock_source(self):
        """Create a minimal mock log source for contract testing"""
        from src.log_analyzer.logs.contracts import LogSource
        from src.log_analyzer.core.types import LogEntry, LogLevel
        from datetime import datetime

        class MockLogSource(LogSource):
            def read(self, max_lines: int = 1000) -> List[LogEntry]:
                if max_lines == 0:
                    return []
                return [
                    LogEntry(
                        timestamp=datetime(2025, 1, 15, 10, 30),
                        level=LogLevel.INFO,
                        source="mock",
                        message="Test log message"
                    )
                ]

            def name(self) -> str:
                return "mock-source"

            def close(self):
                pass

        return MockLogSource()

    def test_read_returns_list(self, mock_source):
        """Contract: read must return a list of LogEntry"""
        result = mock_source.read()

        assert isinstance(result, list)

    def test_read_returns_log_entries(self, mock_source):
        """Contract: read must return LogEntry objects"""
        result = mock_source.read()

        if len(result) > 0:
            assert isinstance(result[0], LogEntry)

    def test_read_respects_max_lines(self, mock_source):
        """Contract: read should respect max_lines parameter"""
        result = mock_source.read(max_lines=10)

        assert isinstance(result, list)
        # Should not exceed max_lines (if source has that many)
        assert len(result) <= 10

    def test_read_with_zero_max_lines(self, mock_source):
        """Contract: read with max_lines=0 should return empty list"""
        result = mock_source.read(max_lines=0)

        assert isinstance(result, list)
        assert len(result) == 0

    def test_name_returns_string(self, mock_source):
        """Contract: name must return a string identifier"""
        result = mock_source.name()

        assert isinstance(result, str)
        assert len(result) > 0

    def test_close_does_not_raise(self, mock_source):
        """Contract: close should not raise exceptions"""
        try:
            mock_source.close()
            assert True
        except Exception:
            pytest.fail("close() should not raise exceptions")

    def test_source_can_be_reused(self, mock_source):
        """Contract: Source should be reusable for multiple reads"""
        # First read
        result1 = mock_source.read(max_lines=5)
        assert isinstance(result1, list)

        # Second read
        result2 = mock_source.read(max_lines=5)
        assert isinstance(result2, list)

        # Should work multiple times
        assert True

    def test_source_cleanup_with_context_manager(self):
        """Contract: Source should work with context managers (optional but recommended)"""
        from src.log_analyzer.logs.contracts import LogSource
        from src.log_analyzer.core.types import LogEntry, LogLevel
        from datetime import datetime

        class ContextMockSource(LogSource):
            def __init__(self):
                self.closed = False

            def read(self, max_lines: int = 1000) -> List[LogEntry]:
                return []

            def name(self) -> str:
                return "context-mock"

            def close(self):
                self.closed = True

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_val, exc_tb):
                self.close()
                return False

        with ContextMockSource() as source:
            assert source.closed is False

        # Should be closed after context exit
        assert source.closed is True
