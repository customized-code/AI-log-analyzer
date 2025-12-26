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

"""Unit tests for JSON output formatter."""

import pytest
import json
from datetime import datetime
from src.log_analyzer.output.json_formatter import JSONFormatter
from src.log_analyzer.output.contracts import OutputFormatter
from src.log_analyzer.core.types import Hypothesis, ConfidenceScore, LogEntry, LogLevel


@pytest.mark.unit
class TestJSONFormatter:
    """Test JSON output formatter"""

    @pytest.fixture
    def formatter(self):
        """Create JSON formatter instance"""
        return JSONFormatter()

    @pytest.fixture
    def sample_analysis(self):
        """Sample analysis text"""
        return "Analysis: Database connection failures detected."

    @pytest.fixture
    def sample_hypotheses(self):
        """Sample hypotheses for testing"""
        return [
            Hypothesis(
                description="Network timeout",
                confidence=ConfidenceScore(value=0.85, reasoning="Strong"),
                supporting_evidence=["Timeout errors"],
                missing_data=["Network logs"],
                assumptions=["Network issue"],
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
        """Test JSON formatter initialization"""
        formatter = JSONFormatter()

        assert formatter is not None
        assert isinstance(formatter, OutputFormatter)

    def test_format_returns_valid_json(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test format returns valid JSON string"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        assert isinstance(output, str)
        # Should be valid JSON
        data = json.loads(output)
        assert isinstance(data, dict)

    def test_json_includes_analysis_field(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test JSON includes analysis field"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)
        data = json.loads(output)

        assert "analysis" in data
        assert data["analysis"] == sample_analysis

    def test_json_includes_hypotheses_array(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test JSON includes hypotheses array"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)
        data = json.loads(output)

        assert "hypotheses" in data
        assert isinstance(data["hypotheses"], list)
        assert len(data["hypotheses"]) == 1

    def test_json_hypothesis_structure(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test hypothesis JSON structure"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)
        data = json.loads(output)

        hyp = data["hypotheses"][0]
        assert "description" in hyp
        assert "confidence" in hyp
        assert "supporting_evidence" in hyp
        assert "missing_data" in hyp
        assert "assumptions" in hyp

    def test_json_includes_log_entries(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test JSON includes log entries"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)
        data = json.loads(output)

        assert "log_entries" in data
        assert isinstance(data["log_entries"], list)
        assert len(data["log_entries"]) == 1

    def test_json_is_pretty_printed(self, formatter, sample_analysis, sample_hypotheses, sample_log_entries):
        """Test JSON is formatted with indentation"""
        output = formatter.format(sample_analysis, sample_hypotheses, sample_log_entries)

        # Pretty-printed JSON should have newlines and spaces
        assert "\n" in output
        assert "  " in output or "\t" in output

    def test_handles_empty_hypotheses(self, formatter, sample_analysis, sample_log_entries):
        """Test handles empty hypotheses list"""
        output = formatter.format(sample_analysis, [], sample_log_entries)
        data = json.loads(output)

        assert data["hypotheses"] == []

    def test_handles_empty_log_entries(self, formatter, sample_analysis, sample_hypotheses):
        """Test handles empty log entries"""
        output = formatter.format(sample_analysis, sample_hypotheses, [])
        data = json.loads(output)

        assert data["log_entries"] == []
