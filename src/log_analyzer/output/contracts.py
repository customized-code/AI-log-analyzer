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

"""Output formatter contracts."""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from ..core.types import Hypothesis, LogEntry


class OutputFormatter(ABC):
    """
    Abstract base class for output formatters.

    All formatters must implement the format() method to convert
    analysis results into their specific output format (text, JSON, CSV, etc.).

    Example:
        >>> class MyFormatter(OutputFormatter):
        ...     def format(self, analysis, hypotheses, log_entries, failures):
        ...         return f"Analysis: {analysis}"
        >>> formatter = MyFormatter()
        >>> output = formatter.format("Log analysis", hypotheses, entries, [])
    """

    @abstractmethod
    def format(
        self,
        analysis: str,
        hypotheses: List[Hypothesis],
        log_entries: List[LogEntry],
        failures: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """
        Format analysis results for output.

        Args:
            analysis: Textual analysis from LLM
            hypotheses: List of ranked hypotheses
            log_entries: Original log entries analyzed
            failures: Optional list of failures (batch mode only)
                     Each failure: {source_name, step, error}

        Returns:
            Formatted output string

        Example:
            >>> output = formatter.format(
            ...     analysis="Multiple errors detected",
            ...     hypotheses=[...],
            ...     log_entries=[...],
            ...     failures=[{'source_name': 'app-logs', 'step': 'reading_logs', 'error': 'Timeout'}]
            ... )
        """
        pass
