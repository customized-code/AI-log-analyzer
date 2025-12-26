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

"""JSON output formatter."""

import json
from typing import List, Dict, Any, Optional
from .contracts import OutputFormatter
from ..core.types import Hypothesis, LogEntry


class JSONFormatter(OutputFormatter):
    """
    Format analysis results as JSON.

    Produces structured JSON output suitable for programmatic consumption,
    APIs, or storage in document databases.

    Example:
        >>> formatter = JSONFormatter()
        >>> json_output = formatter.format(analysis, hypotheses, log_entries, failures)
        >>> data = json.loads(json_output)
    """

    def format(
        self,
        analysis: str,
        hypotheses: List[Hypothesis],
        log_entries: List[LogEntry],
        failures: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """
        Format analysis results as JSON.

        Args:
            analysis: Textual analysis from LLM
            hypotheses: List of ranked hypotheses
            log_entries: Original log entries analyzed
            failures: Optional list of failures (batch mode)

        Returns:
            JSON-formatted string

        Example:
            >>> output = formatter.format("Analysis text", hypotheses, entries, failures)
            >>> print(output)
        """
        data = {
            "analysis": analysis,
            "hypotheses": [self._hypothesis_to_dict(h) for h in hypotheses],
            "log_entries": [self._log_entry_to_dict(e) for e in log_entries],
            "summary": {
                "total_hypotheses": len(hypotheses),
                "total_log_entries": len(log_entries),
                "top_confidence": hypotheses[0].confidence.value if hypotheses else 0.0
            }
        }

        # Include failures if present (batch mode)
        if failures is not None:
            data["failures"] = failures
            data["summary"]["total_failures"] = len(failures)

        return json.dumps(data, indent=2, default=str)

    def _hypothesis_to_dict(self, hypothesis: Hypothesis) -> Dict[str, Any]:
        """Convert Hypothesis to dictionary"""
        return {
            "description": hypothesis.description,
            "confidence": hypothesis.confidence.value,
            "confidence_reasoning": hypothesis.confidence.reasoning,
            "supporting_evidence": hypothesis.supporting_evidence,
            "missing_data": hypothesis.missing_data,
            "assumptions": hypothesis.assumptions,
            "validation_steps": [
                {
                    "command": step.command,
                    "purpose": step.purpose,
                    "expected_output": step.expected_output
                }
                for step in hypothesis.validation_steps
            ]
        }

    def _log_entry_to_dict(self, log_entry: LogEntry) -> Dict[str, Any]:
        """Convert LogEntry to dictionary"""
        return {
            "timestamp": log_entry.timestamp.isoformat(),
            "level": log_entry.level.value,
            "source": log_entry.source,
            "message": log_entry.message,
            "metadata": log_entry.metadata
        }
