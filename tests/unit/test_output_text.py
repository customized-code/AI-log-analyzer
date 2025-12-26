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

"""Unit tests for text output formatter."""

import pytest
from datetime import datetime
from src.log_analyzer.output.text import TextFormatter
from src.log_analyzer.output.contracts import OutputFormatter
from src.log_analyzer.core.types import Hypothesis, ConfidenceScore, LogEntry, LogLevel, ValidationStep


@pytest.mark.unit
class TestTextFormatter:
    """Test human-readable text output formatter"""

    @pytest.fixture
    def formatter(self):
        """Create text formatter instance"""
        return TextFormatter()

    @pytest.fixture
    def sample_analysis(self):
        """Sample analysis text"""
        return "Analysis: Multiple database connection failures detected between 10:30 and 10:32."

    @pytest.fixture
    def sample_hypotheses(self):
        """Sample hypotheses for testing"""
        return [
            Hypothesis(
                description="Database connection timeout due to network issues",
                confidence=ConfidenceScore(value=0.85, reasoning="Strong evidence"),
                supporting_evidence=[
                    "Multiple connection timeout errors",
                    "All errors occurred within 2-minute window"
                ],
                missing_data=["Network topology"],
                assumptions=["Database was operational"],
                validation_steps=[
                    ValidationStep(
                        command="ping db-server.example.com",
                        purpose="Verify network connectivity",
                        expected_output="Response time < 50ms"
                    )
                ]
            ),
            Hypothesis(
                description="Database server resource exhaustion",
                confidence=ConfidenceScore(value=0.65, reasoning="Moderate evidence"),
                supporting_evidence=["Connection timeouts indicate server not responding"],
                missing_data=["Database server CPU/memory metrics"],
                assumptions=["Database server has resource limits"],
                validation_steps=[]
            )
        ]

    @pytest.fixture
    def sample_log_entries(self):
        """Sample log entries for testing"""
        return [
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 30),
                level=LogLevel.ERROR,
                source="/var/log/app.log",
                message="Database connection failed"
            ),
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 31),
                level=LogLevel.ERROR,
                source="/var/log/app.log",
                message="Connection timeout"
            )
        ]

    def test_initialization(self):
        """Test text formatter initialization"""
        formatter = TextFormatter()

        assert formatter is not None
        assert isinstance(formatter, OutputFormatter)

    def test_format_returns_string(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test format returns string output"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        assert isinstance(output, str)
        assert len(output) > 0

    def test_format_includes_analysis_section(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test output includes analysis section"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        assert "Analysis" in output or "ANALYSIS" in output
        assert "database connection failures" in output.lower()

    def test_format_includes_hypotheses_section(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test output includes hypotheses section"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        assert "Hypothesis" in output or "HYPOTHESIS" in output or "Root Cause" in output
        assert "network issues" in output.lower()

    def test_format_shows_confidence_scores(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test output includes confidence scores"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        # Should show confidence values
        assert "0.85" in output or "85%" in output
        assert "0.65" in output or "65%" in output

    def test_format_shows_supporting_evidence(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test output includes supporting evidence"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        assert "evidence" in output.lower() or "supporting" in output.lower()
        assert "timeout errors" in output.lower()

    def test_format_shows_missing_data(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test output includes missing data"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        assert "missing" in output.lower() or "unknown" in output.lower()
        assert "network topology" in output.lower()

    def test_format_shows_validation_steps(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test output includes validation steps"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        assert "validation" in output.lower() or "verify" in output.lower()
        assert "ping db-server" in output.lower()

    def test_format_handles_empty_hypotheses(self, formatter, sample_analysis, sample_log_entries):
        """Test formatting with no hypotheses"""
        output = formatter.format(sample_analysis, [], sample_log_entries)

        assert isinstance(output, str)
        assert "no hypotheses" in output.lower() or "0 hypotheses" in output.lower()

    def test_format_handles_empty_log_entries(self, formatter, sample_analysis, sample_hypotheses):
        """Test formatting with no log entries"""
        output = formatter.format(sample_analysis, sample_hypotheses, [])

        assert isinstance(output, str)
        # Should still show analysis and hypotheses
        assert "database connection" in output.lower()

    def test_format_shows_log_summary(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test output includes log entry summary"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        # Should mention number of log entries
        assert "2" in output or "two" in output.lower()

    def test_format_is_human_readable(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test output is structured and readable"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        # Should have clear sections (headers, line breaks, etc.)
        assert "\n" in output  # Multiple lines
        assert "=" in output or "-" in output or "#" in output  # Section dividers

    def test_format_orders_hypotheses_by_rank(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test hypotheses are shown in order"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        # First hypothesis (0.85 confidence) should appear before second (0.65)
        network_pos = output.lower().find("network issues")
        resource_pos = output.lower().find("resource exhaustion")

        assert network_pos < resource_pos
