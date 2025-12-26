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

"""Core data types for the AI Log Analyzer."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, field_validator


class LogLevel(str, Enum):
    """Log severity levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


@dataclass
class LogEntry:
    """
    Structured log entry.

    Attributes:
        timestamp: When the log entry occurred
        level: Severity level
        source: Log source identifier (file, service, etc.)
        message: Log message content
        metadata: Additional key-value metadata
    """

    timestamp: datetime
    level: LogLevel
    source: str
    message: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate log entry after initialization."""
        if not self.message:
            raise ValueError("Log message cannot be empty")
        if not self.source:
            raise ValueError("Log source cannot be empty")


class ConfidenceScore(BaseModel):
    """
    Confidence scoring for hypotheses.

    Attributes:
        value: Confidence value (0.0-1.0)
        reasoning: Explanation for this confidence level
    """

    value: float = Field(ge=0.0, le=1.0, description="Confidence value between 0.0 and 1.0")
    reasoning: str = Field(description="Explanation for confidence level")

    def __gt__(self, other: 'ConfidenceScore') -> bool:
        """Compare confidence scores (greater than)."""
        return self.value > other.value

    def __lt__(self, other: 'ConfidenceScore') -> bool:
        """Compare confidence scores (less than)."""
        return self.value < other.value

    def __ge__(self, other: 'ConfidenceScore') -> bool:
        """Compare confidence scores (greater than or equal)."""
        return self.value >= other.value

    def __le__(self, other: 'ConfidenceScore') -> bool:
        """Compare confidence scores (less than or equal)."""
        return self.value <= other.value


class ValidationStep(BaseModel):
    """
    Suggested validation step for a hypothesis.

    Attributes:
        command: Command to run for validation
        purpose: Explanation of what this validates
        expected_output: Optional expected output from the command
    """

    command: str = Field(description="Command to execute")
    purpose: str = Field(description="Purpose of this validation step")
    expected_output: Optional[str] = Field(default=None, description="Expected output")


class Hypothesis(BaseModel):
    """
    Root cause hypothesis with supporting data.

    Attributes:
        description: Brief description of the hypothesis
        confidence: Confidence score with reasoning
        supporting_evidence: List of facts supporting this hypothesis
        missing_data: List of data points that would help confirm/deny
        assumptions: List of assumptions made in this hypothesis
        validation_steps: Suggested steps to validate this hypothesis
    """

    description: str = Field(description="Hypothesis description")
    confidence: ConfidenceScore = Field(description="Confidence score")
    supporting_evidence: List[str] = Field(description="Supporting facts")
    missing_data: List[str] = Field(default_factory=list, description="Missing information")
    assumptions: List[str] = Field(default_factory=list, description="Assumptions made")
    validation_steps: List[ValidationStep] = Field(
        default_factory=list,
        description="Validation steps"
    )

    def __gt__(self, other: 'Hypothesis') -> bool:
        """Compare hypotheses by confidence (greater than)."""
        return self.confidence > other.confidence

    def __lt__(self, other: 'Hypothesis') -> bool:
        """Compare hypotheses by confidence (less than)."""
        return self.confidence < other.confidence

    def __ge__(self, other: 'Hypothesis') -> bool:
        """Compare hypotheses by confidence (greater than or equal)."""
        return self.confidence >= other.confidence

    def __le__(self, other: 'Hypothesis') -> bool:
        """Compare hypotheses by confidence (less than or equal)."""
        return self.confidence <= other.confidence


@dataclass
class AnalysisResult:
    """
    Complete analysis result.

    Attributes:
        summary: Overall analysis summary
        severity: Incident severity (info, warning, critical, etc.)
        hypotheses: List of root cause hypotheses
        log_statistics: Dictionary of log statistics
        timestamp: When this analysis was performed
    """

    summary: str
    severity: str
    hypotheses: List[Hypothesis]
    log_statistics: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)

    def get_top_hypotheses(self, n: int = 3) -> List[Hypothesis]:
        """
        Return top N hypotheses sorted by confidence (descending).

        Args:
            n: Number of top hypotheses to return

        Returns:
            List of up to N hypotheses, sorted by confidence (highest first)
        """
        return sorted(self.hypotheses, reverse=True)[:n]
