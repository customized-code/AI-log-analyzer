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

"""Unit tests for CSV output formatter."""

import pytest
import csv
import io
from datetime import datetime
from src.log_analyzer.output.csv_formatter import CSVFormatter
from src.log_analyzer.output.contracts import OutputFormatter
from src.log_analyzer.core.types import Hypothesis, ConfidenceScore, LogEntry, LogLevel


@pytest.mark.unit
class TestCSVFormatter:
    """Test CSV output formatter"""

    @pytest.fixture
    def formatter(self):
        """Create CSV formatter instance"""
        return CSVFormatter()

    @pytest.fixture
    def sample_analysis(self):
        """Sample analysis text"""
        return "Analysis: Database failures"

    @pytest.fixture
    def sample_hypotheses(self):
        """Sample hypotheses"""
        return [
            Hypothesis(
                description="Network timeout",
                confidence=ConfidenceScore(value=0.85, reasoning="Strong"),
                supporting_evidence=["Timeout errors"],
                missing_data=[],
                assumptions=[],
                validation_steps=[]
            ),
            Hypothesis(
                description="Resource exhaustion",
                confidence=ConfidenceScore(value=0.65, reasoning="Moderate"),
                supporting_evidence=["High CPU"],
                missing_data=[],
                assumptions=[],
                validation_steps=[]
            )
        ]

    @pytest.fixture
    def sample_log_entries(self):
        """Sample log entries"""
        return [
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 30),
                level=LogLevel.ERROR,
                source="app.log",
                message="Connection failed"
            )
        ]

    def test_initialization(self):
        """Test CSV formatter initialization"""
        formatter = CSVFormatter()

        assert formatter is not None
        assert isinstance(formatter, OutputFormatter)

    def test_format_returns_string(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test format returns CSV string"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        assert isinstance(output, str)
        assert len(output) > 0

    def test_csv_has_headers(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test CSV includes header row"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        # Parse CSV
        reader = csv.DictReader(io.StringIO(output))
        headers = reader.fieldnames

        assert headers is not None
        assert "description" in headers
        assert "confidence" in headers

    def test_csv_has_data_rows(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test CSV includes data rows"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        reader = csv.DictReader(io.StringIO(output))
        rows = list(reader)

        assert len(rows) == 2  # Two hypotheses

    def test_csv_confidence_values(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test CSV includes confidence values"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        reader = csv.DictReader(io.StringIO(output))
        rows = list(reader)

        assert rows[0]["confidence"] == "0.85"
        assert rows[1]["confidence"] == "0.65"

    def test_handles_empty_hypotheses(self, formatter, sample_analysis, sample_log_entries):
        """Test handles empty hypotheses"""
        output = formatter.format(sample_analysis, [], sample_log_entries)

        # Should still have headers
        assert "description" in output
        assert "confidence" in output
