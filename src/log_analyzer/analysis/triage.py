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

"""Incident triage and severity classification."""

from enum import Enum
from typing import List
from datetime import timedelta
from ..core.types import LogEntry, LogLevel


class Severity(Enum):
    """
    Incident severity levels.

    Levels (highest to lowest):
    - CRITICAL: System down, data loss, security breach
    - HIGH: Major functionality impaired, significant performance degradation
    - MEDIUM: Minor functionality issues, warnings that require attention
    - LOW: Minor issues, isolated incidents
    - INFO: Informational, no action required
    """
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class IncidentTriage:
    """
    Classify incident severity based on log analysis.

    Considers:
    - Log levels (CRITICAL, ERROR, WARNING, INFO, DEBUG)
    - Error frequency and clustering
    - Time window concentration
    - Error patterns and repetition

    Example:
        >>> triage = IncidentTriage()
        >>> severity = triage.classify(log_entries)
        >>> print(f"Incident severity: {severity.value}")
    """

    # Thresholds for severity classification
    CRITICAL_ERROR_THRESHOLD = 5  # CRITICAL logs for CRITICAL severity
    HIGH_ERROR_THRESHOLD = 10  # ERROR logs for HIGH severity
    MEDIUM_ERROR_THRESHOLD = 3  # ERROR logs for MEDIUM severity

    # Time window for clustering analysis (in seconds)
    CLUSTERING_WINDOW_SECONDS = 60  # 1 minute window

    def classify(self, log_entries: List[LogEntry]) -> Severity:
        """
        Classify incident severity based on log entries.

        Args:
            log_entries: List of log entries to analyze

        Returns:
            Severity level (CRITICAL, HIGH, MEDIUM, LOW, INFO)

        Example:
            >>> logs = [
            ...     LogEntry(level=LogLevel.CRITICAL, message="System crash"),
            ...     LogEntry(level=LogLevel.ERROR, message="Database down")
            ... ]
            >>> severity = triage.classify(logs)
            >>> severity == Severity.CRITICAL
            True
        """
        if not log_entries:
            return Severity.INFO

        # Count log levels
        critical_count = sum(1 for log in log_entries if log.level == LogLevel.CRITICAL)
        error_count = sum(1 for log in log_entries if log.level == LogLevel.ERROR)
        warning_count = sum(1 for log in log_entries if log.level == LogLevel.WARNING)

        # Analyze clustering (errors in short time window)
        is_clustered = self._is_clustered(log_entries)

        # 1. CRITICAL: Any CRITICAL log OR many ERRORs
        if critical_count >= self.CRITICAL_ERROR_THRESHOLD:
            return Severity.CRITICAL

        if critical_count > 0:
            return Severity.CRITICAL

        # 2. HIGH: Many ERROR logs OR clustered errors
        if error_count >= self.HIGH_ERROR_THRESHOLD:
            return Severity.HIGH

        if is_clustered and error_count >= self.MEDIUM_ERROR_THRESHOLD:
            return Severity.HIGH

        # 3. MEDIUM: Multiple ERRORs
        if error_count >= self.MEDIUM_ERROR_THRESHOLD:
            return Severity.MEDIUM

        # 4. LOW: Few ERRORs or any WARNINGs
        if error_count > 0:
            return Severity.LOW

        if warning_count > 0:
            return Severity.LOW

        # 5. INFO: Only INFO/DEBUG logs
        return Severity.INFO

    def _is_clustered(self, log_entries: List[LogEntry]) -> bool:
        """
        Determine if errors are clustered in time.

        Clustering indicates rapid failure cascade which increases severity.

        Args:
            log_entries: List of log entries

        Returns:
            True if errors are clustered within time window
        """
        if len(log_entries) < 3:
            return False

        # Get error/critical logs only
        error_logs = [
            log for log in log_entries
            if log.level in [LogLevel.CRITICAL, LogLevel.ERROR]
        ]

        if len(error_logs) < 3:
            return False

        # Sort by timestamp
        sorted_logs = sorted(error_logs, key=lambda log: log.timestamp)

        # Check if multiple errors occur within clustering window
        window = timedelta(seconds=self.CLUSTERING_WINDOW_SECONDS)

        for i in range(len(sorted_logs) - 2):
            first = sorted_logs[i].timestamp
            third = sorted_logs[i + 2].timestamp  # At least 3 errors

            if third - first <= window:
                return True

        return False
