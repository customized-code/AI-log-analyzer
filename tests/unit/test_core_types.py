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

import pytest
from datetime import datetime
from src.log_analyzer.core.types import (
    LogEntry,
    LogLevel,
    Hypothesis,
    ConfidenceScore,
    ValidationStep,
    AnalysisResult
)


@pytest.mark.unit
class TestLogLevel:
    """Test LogLevel enum"""

    def test_log_levels_exist(self):
        """Test all standard log levels are defined"""
        assert LogLevel.DEBUG
        assert LogLevel.INFO
        assert LogLevel.WARNING
        assert LogLevel.ERROR
        assert LogLevel.CRITICAL

    def test_log_level_values(self):
        """Test log level string values"""
        assert LogLevel.ERROR.value == "ERROR"
        assert LogLevel.WARNING.value == "WARNING"
        assert LogLevel.INFO.value == "INFO"


@pytest.mark.unit
class TestLogEntry:
    """Test LogEntry dataclass"""

    def test_create_log_entry(self):
        """Test basic LogEntry creation"""
        entry = LogEntry(
            timestamp=datetime(2025, 1, 15, 10, 30, 0),
            level=LogLevel.ERROR,
            source="syslog",
            message="Connection failed",
            metadata={"host": "web01"}
        )

        assert entry.level == LogLevel.ERROR
        assert "Connection failed" in entry.message
        assert entry.source == "syslog"
        assert entry.metadata["host"] == "web01"

    def test_log_entry_validation_empty_message(self):
        """Test that empty message raises ValueError"""
        with pytest.raises(ValueError, match="message cannot be empty"):
            LogEntry(
                timestamp=datetime.now(),
                level=LogLevel.ERROR,
                source="test",
                message=""
            )

    def test_log_entry_validation_empty_source(self):
        """Test that empty source raises ValueError"""
        with pytest.raises(ValueError, match="source cannot be empty"):
            LogEntry(
                timestamp=datetime.now(),
                level=LogLevel.ERROR,
                source="",
                message="Test message"
            )

    def test_log_entry_default_metadata(self):
        """Test that metadata defaults to empty dict"""
        entry = LogEntry(
            timestamp=datetime.now(),
            level=LogLevel.INFO,
            source="test",
            message="Test"
        )
        assert entry.metadata == {}


@pytest.mark.unit
class TestConfidenceScore:
    """Test ConfidenceScore class"""

    def test_create_confidence_score(self):
        """Test basic ConfidenceScore creation"""
        score = ConfidenceScore(value=0.85, reasoning="Strong evidence")
        assert score.value == 0.85
        assert score.reasoning == "Strong evidence"

    def test_confidence_score_validation_range(self):
        """Test that confidence must be between 0.0 and 1.0"""
        with pytest.raises(ValueError):
            ConfidenceScore(value=1.5, reasoning="Invalid")

        with pytest.raises(ValueError):
            ConfidenceScore(value=-0.1, reasoning="Invalid")

    def test_confidence_score_comparison(self):
        """Test comparison operators for confidence scores"""
        high = ConfidenceScore(value=0.9, reasoning="High")
        low = ConfidenceScore(value=0.3, reasoning="Low")

        assert high > low
        assert low < high
        assert high >= low
        assert low <= high

    def test_confidence_score_equality(self):
        """Test equality comparison"""
        score1 = ConfidenceScore(value=0.85, reasoning="Test")
        score2 = ConfidenceScore(value=0.85, reasoning="Test")

        assert score1.value == score2.value


@pytest.mark.unit
class TestValidationStep:
    """Test ValidationStep class"""

    def test_create_validation_step(self):
        """Test basic ValidationStep creation"""
        step = ValidationStep(
            command="ping db-server.example.com",
            purpose="Check network connectivity"
        )
        assert step.command == "ping db-server.example.com"
        assert step.purpose == "Check network connectivity"
        assert step.expected_output is None

    def test_validation_step_with_expected_output(self):
        """Test ValidationStep with expected output"""
        step = ValidationStep(
            command="curl http://api.example.com/health",
            purpose="Check API health",
            expected_output="OK"
        )
        assert step.expected_output == "OK"


@pytest.mark.unit
class TestHypothesis:
    """Test Hypothesis class"""

    def test_create_hypothesis(self):
        """Test basic Hypothesis creation"""
        hyp = Hypothesis(
            description="Network connectivity issue",
            confidence=ConfidenceScore(value=0.85, reasoning="Multiple timeout errors"),
            supporting_evidence=["Connection timeout", "Host unreachable"],
            missing_data=["Network topology"],
            validation_steps=[
                ValidationStep(command="ping target_host", purpose="Check connectivity")
            ]
        )

        assert hyp.description == "Network connectivity issue"
        assert hyp.confidence.value == 0.85
        assert len(hyp.supporting_evidence) == 2
        assert len(hyp.missing_data) == 1
        assert len(hyp.validation_steps) == 1

    def test_hypothesis_default_lists(self):
        """Test that optional lists default to empty"""
        hyp = Hypothesis(
            description="Test hypothesis",
            confidence=ConfidenceScore(value=0.5, reasoning="Test"),
            supporting_evidence=["Some evidence"]
        )

        assert hyp.missing_data == []
        assert hyp.validation_steps == []
        assert hyp.assumptions == []

    def test_hypothesis_ranking(self):
        """Test hypothesis comparison by confidence"""
        h1 = Hypothesis(
            description="Issue A",
            confidence=ConfidenceScore(value=0.9, reasoning="Strong"),
            supporting_evidence=["evidence"]
        )
        h2 = Hypothesis(
            description="Issue B",
            confidence=ConfidenceScore(value=0.6, reasoning="Weak"),
            supporting_evidence=["evidence"]
        )

        assert h1 > h2
        assert h2 < h1

    def test_hypothesis_sorting(self):
        """Test sorting hypotheses by confidence (descending)"""
        hypotheses = [
            Hypothesis(
                description="Low",
                confidence=ConfidenceScore(value=0.3, reasoning="Low"),
                supporting_evidence=[]
            ),
            Hypothesis(
                description="High",
                confidence=ConfidenceScore(value=0.9, reasoning="High"),
                supporting_evidence=[]
            ),
            Hypothesis(
                description="Medium",
                confidence=ConfidenceScore(value=0.6, reasoning="Medium"),
                supporting_evidence=[]
            )
        ]

        sorted_hyps = sorted(hypotheses, reverse=True)

        assert sorted_hyps[0].description == "High"
        assert sorted_hyps[1].description == "Medium"
        assert sorted_hyps[2].description == "Low"


@pytest.mark.unit
class TestAnalysisResult:
    """Test AnalysisResult dataclass"""

    def test_create_analysis_result(self):
        """Test basic AnalysisResult creation"""
        hypotheses = [
            Hypothesis(
                description="Test",
                confidence=ConfidenceScore(value=0.8, reasoning="Test"),
                supporting_evidence=["evidence"]
            )
        ]

        result = AnalysisResult(
            summary="Analysis of 100 log entries",
            severity="critical",
            hypotheses=hypotheses,
            log_statistics={"total_lines": 100, "error_count": 10}
        )

        assert result.summary == "Analysis of 100 log entries"
        assert result.severity == "critical"
        assert len(result.hypotheses) == 1
        assert result.log_statistics["total_lines"] == 100

    def test_analysis_result_timestamp_auto_generated(self):
        """Test that timestamp is auto-generated"""
        result = AnalysisResult(
            summary="Test",
            severity="info",
            hypotheses=[],
            log_statistics={}
        )

        assert result.timestamp is not None
        assert isinstance(result.timestamp, datetime)

    def test_get_top_hypotheses(self):
        """Test getting top N hypotheses sorted by confidence"""
        hypotheses = [
            Hypothesis(
                description=f"Hyp {i}",
                confidence=ConfidenceScore(value=i/10, reasoning="Test"),
                supporting_evidence=[]
            )
            for i in range(1, 6)  # 0.1, 0.2, 0.3, 0.4, 0.5
        ]

        result = AnalysisResult(
            summary="Test",
            severity="info",
            hypotheses=hypotheses,
            log_statistics={}
        )

        top_3 = result.get_top_hypotheses(n=3)

        assert len(top_3) == 3
        # Should be sorted descending by confidence
        assert top_3[0].confidence.value == 0.5
        assert top_3[1].confidence.value == 0.4
        assert top_3[2].confidence.value == 0.3

    def test_get_top_hypotheses_fewer_than_n(self):
        """Test requesting more hypotheses than available"""
        hypotheses = [
            Hypothesis(
                description="Only one",
                confidence=ConfidenceScore(value=0.8, reasoning="Test"),
                supporting_evidence=[]
            )
        ]

        result = AnalysisResult(
            summary="Test",
            severity="info",
            hypotheses=hypotheses,
            log_statistics={}
        )

        top_5 = result.get_top_hypotheses(n=5)
        assert len(top_5) == 1  # Only returns what's available
