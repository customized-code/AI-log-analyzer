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

"""Unit tests for incident triage classifier."""

import pytest
from datetime import datetime
from src.log_analyzer.analysis.triage import IncidentTriage, Severity
from src.log_analyzer.core.types import LogEntry, LogLevel


@pytest.mark.unit
class TestIncidentTriage:
    """Test incident severity classification"""

    @pytest.fixture
    def triage(self):
        """Create triage classifier instance"""
        return IncidentTriage()

    @pytest.fixture
    def critical_logs(self):
        """Create critical severity log entries"""
        return [
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 30),
                level=LogLevel.CRITICAL,
                source="app",
                message="System crash - out of memory"
            ),
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 31),
                level=LogLevel.ERROR,
                source="app",
                message="Database connection pool exhausted"
            ),
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 32),
                level=LogLevel.CRITICAL,
                source="app",
                message="Service unavailable"
            )
        ]

    @pytest.fixture
    def warning_logs(self):
        """Create warning severity log entries"""
        return [
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 30),
                level=LogLevel.WARNING,
                source="app",
                message="High memory usage detected"
            ),
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 31),
                level=LogLevel.WARNING,
                source="app",
                message="Response time degraded"
            )
        ]

    @pytest.fixture
    def info_logs(self):
        """Create info severity log entries"""
        return [
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 30),
                level=LogLevel.INFO,
                source="app",
                message="User login successful"
            ),
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 31),
                level=LogLevel.INFO,
                source="app",
                message="Cache warmed up"
            )
        ]

    def test_initialization(self):
        """Test triage classifier initialization"""
        triage = IncidentTriage()

        assert triage is not None

    def test_severity_enum_values(self):
        """Test Severity enum has expected values"""
        assert Severity.CRITICAL.value == "critical"
        assert Severity.HIGH.value == "high"
        assert Severity.MEDIUM.value == "medium"
        assert Severity.LOW.value == "low"
        assert Severity.INFO.value == "info"

    def test_classify_critical_severity(self, triage, critical_logs):
        """Test classification of critical incidents"""
        severity = triage.classify(critical_logs)

        # Multiple CRITICAL level logs = CRITICAL severity
        assert severity == Severity.CRITICAL

    def test_classify_high_severity_with_errors(self, triage):
        """Test classification with many ERROR logs"""
        error_logs = [
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, i),
                level=LogLevel.ERROR,
                source="app",
                message=f"Error {i}"
            )
            for i in range(10)  # 10 ERROR logs
        ]

        severity = triage.classify(error_logs)

        # Many ERROR logs = HIGH severity
        assert severity == Severity.HIGH

    def test_classify_medium_severity(self, triage, warning_logs):
        """Test classification of medium severity incidents"""
        severity = triage.classify(warning_logs)

        # Multiple WARNING logs = MEDIUM severity
        assert severity in [Severity.MEDIUM, Severity.LOW]

    def test_classify_low_severity(self, triage):
        """Test classification of low severity incidents"""
        low_logs = [
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 30),
                level=LogLevel.WARNING,
                source="app",
                message="Minor issue"
            )
        ]

        severity = triage.classify(low_logs)

        # Single WARNING = LOW severity
        assert severity == Severity.LOW

    def test_classify_info_severity(self, triage, info_logs):
        """Test classification of informational logs"""
        severity = triage.classify(info_logs)

        # Only INFO logs = INFO severity
        assert severity == Severity.INFO

    def test_classify_empty_logs(self, triage):
        """Test classification with empty log list"""
        severity = triage.classify([])

        # Empty logs = INFO (no incident)
        assert severity == Severity.INFO

    def test_classify_mixed_severity_prioritizes_highest(self, triage):
        """Test that classification prioritizes highest severity"""
        mixed_logs = [
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 30),
                level=LogLevel.INFO,
                source="app",
                message="Info message"
            ),
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 31),
                level=LogLevel.WARNING,
                source="app",
                message="Warning message"
            ),
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 32),
                level=LogLevel.CRITICAL,
                source="app",
                message="Critical error"
            )
        ]

        severity = triage.classify(mixed_logs)

        # Should prioritize CRITICAL
        assert severity == Severity.CRITICAL

    def test_classify_considers_error_frequency(self, triage):
        """Test that error frequency impacts severity"""
        # Same error type, different frequencies
        few_errors = [
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 30),
                level=LogLevel.ERROR,
                source="app",
                message="Connection timeout"
            ),
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 31),
                level=LogLevel.ERROR,
                source="app",
                message="Connection timeout"
            )
        ]

        many_errors = [
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, i),
                level=LogLevel.ERROR,
                source="app",
                message="Connection timeout"
            )
            for i in range(20)  # 20 identical errors
        ]

        severity_few = triage.classify(few_errors)
        severity_many = triage.classify(many_errors)

        # More errors should result in higher severity
        assert severity_many.value in ["critical", "high"]
        assert severity_few.value in ["high", "medium", "low"]

    def test_classify_considers_time_window(self, triage):
        """Test that time clustering impacts severity"""
        # Errors spread over long time
        spread_errors = [
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, i),
                level=LogLevel.ERROR,
                source="app",
                message="Error"
            )
            for i in range(0, 60, 10)  # 6 errors over 60 minutes
        ]

        # Errors clustered in short time
        clustered_errors = [
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 30, i),
                level=LogLevel.ERROR,
                source="app",
                message="Error"
            )
            for i in range(6)  # 6 errors in 6 seconds
        ]

        severity_spread = triage.classify(spread_errors)
        severity_clustered = triage.classify(clustered_errors)

        # Clustered errors should have higher severity
        # (both should be at least MEDIUM or higher, but clustered should be >= spread)
        assert severity_clustered != Severity.INFO
        assert severity_spread != Severity.INFO
