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

"""Human-readable text output formatter."""

from typing import List, Dict, Optional
from .contracts import OutputFormatter
from ..core.types import Hypothesis, LogEntry


class TextFormatter(OutputFormatter):
    """
    Format analysis results as human-readable text.

    Produces structured, plain-text output suitable for terminal display
    or text files. Does not use colors to ensure compatibility.

    Example:
        >>> formatter = TextFormatter()
        >>> output = formatter.format(analysis, hypotheses, log_entries, failures)
        >>> print(output)
    """

    def format(
        self,
        analysis: str,
        hypotheses: List[Hypothesis],
        log_entries: List[LogEntry],
        failures: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """
        Format analysis results as human-readable text.

        Args:
            analysis: Textual analysis from LLM
            hypotheses: List of ranked hypotheses
            log_entries: Original log entries analyzed
            failures: Optional list of failures (batch mode)

        Returns:
            Formatted text output

        Example:
            >>> output = formatter.format(
            ...     "Analysis: Database errors detected",
            ...     hypotheses=[...],
            ...     log_entries=[...],
            ...     failures=[...]
            ... )
        """
        sections = []

        # Header
        sections.append(self._format_header())

        # Failures Section (if present - show first for visibility)
        if failures:
            sections.append(self._format_failures(failures))

        # Log Summary
        sections.append(self._format_log_summary(log_entries))

        # Analysis Section
        sections.append(self._format_analysis(analysis))

        # Hypotheses Section
        sections.append(self._format_hypotheses(hypotheses))

        return "\n\n".join(sections)

    def _format_header(self) -> str:
        """Format header section"""
        return (
            "=" * 80 + "\n"
            "AI-Driven Log Analysis Report\n"
            "=" * 80
        )

    def _format_log_summary(self, log_entries: List[LogEntry]) -> str:
        """Format log entry summary"""
        lines = ["LOG SUMMARY", "-" * 80]

        if not log_entries:
            lines.append("No log entries provided")
            return "\n".join(lines)

        # Count by level
        level_counts = {}
        for entry in log_entries:
            level = entry.level.value
            level_counts[level] = level_counts.get(level, 0) + 1

        lines.append(f"Total Entries: {len(log_entries)}")
        lines.append("")
        lines.append("By Level:")
        for level, count in sorted(level_counts.items()):
            lines.append(f"  {level.upper()}: {count}")

        return "\n".join(lines)

    def _format_analysis(self, analysis: str) -> str:
        """Format analysis section"""
        lines = ["ANALYSIS", "-" * 80]

        if not analysis or not analysis.strip():
            lines.append("No analysis provided")
        else:
            lines.append(analysis)

        return "\n".join(lines)

    def _format_hypotheses(self, hypotheses: List[Hypothesis]) -> str:
        """Format hypotheses section"""
        lines = ["ROOT CAUSE HYPOTHESES", "-" * 80]

        if not hypotheses:
            lines.append("No hypotheses generated")
            return "\n".join(lines)

        lines.append(f"Total Hypotheses: {len(hypotheses)}")
        lines.append("")

        for idx, hypothesis in enumerate(hypotheses, 1):
            lines.append(f"Hypothesis #{idx}")
            lines.append("  " + "-" * 76)
            lines.append(f"  Description: {hypothesis.description}")
            lines.append(f"  Confidence: {hypothesis.confidence.value:.2f} ({hypothesis.confidence.value * 100:.0f}%)")

            if hypothesis.supporting_evidence:
                lines.append("")
                lines.append("  Supporting Evidence:")
                for evidence in hypothesis.supporting_evidence:
                    lines.append(f"    - {evidence}")

            if hypothesis.missing_data:
                lines.append("")
                lines.append("  Missing Data:")
                for missing in hypothesis.missing_data:
                    lines.append(f"    - {missing}")

            if hypothesis.assumptions:
                lines.append("")
                lines.append("  Assumptions:")
                for assumption in hypothesis.assumptions:
                    lines.append(f"    - {assumption}")

            if hypothesis.validation_steps:
                lines.append("")
                lines.append("  Validation Steps:")
                for step in hypothesis.validation_steps:
                    lines.append(f"    Command: {step.command}")
                    lines.append(f"    Purpose: {step.purpose}")
                    if step.expected_output:
                        lines.append(f"    Expected: {step.expected_output}")
                    lines.append("")

            lines.append("")

        return "\n".join(lines)

    def _format_failures(self, failures: List[Dict[str, str]]) -> str:
        """Format failures section"""
        lines = ["FAILURES", "-" * 80]

        lines.append(f"Total Failures: {len(failures)}")
        lines.append("")

        for idx, failure in enumerate(failures, 1):
            lines.append(f"Failure #{idx}")
            lines.append("  " + "-" * 76)
            lines.append(f"  Source: {failure['source_name']}")
            lines.append(f"  Step: {failure['step']}")
            lines.append(f"  Error: {failure['error']}")
            lines.append("")

        return "\n".join(lines)
