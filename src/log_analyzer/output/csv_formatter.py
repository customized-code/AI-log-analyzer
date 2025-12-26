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

"""CSV output formatter."""

import csv
import io
from typing import List, Dict, Optional
from .contracts import OutputFormatter
from ..core.types import Hypothesis, LogEntry


class CSVFormatter(OutputFormatter):
    """
    Format analysis results as CSV.

    Produces CSV output suitable for spreadsheets, data analysis,
    or import into other tools.

    Example:
        >>> formatter = CSVFormatter()
        >>> csv_output = formatter.format(analysis, hypotheses, log_entries, failures)
    """

    def format(
        self,
        analysis: str,
        hypotheses: List[Hypothesis],
        log_entries: List[LogEntry],
        failures: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """
        Format hypotheses as CSV.

        Args:
            analysis: Textual analysis from LLM (not included in CSV)
            hypotheses: List of ranked hypotheses
            log_entries: Original log entries (not included in CSV)
            failures: Optional list of failures (included as separate table)

        Returns:
            CSV-formatted string
        """
        output = io.StringIO()
        writer = csv.writer(output)

        # Write header
        writer.writerow([
            "rank",
            "description",
            "confidence",
            "evidence_count",
            "missing_data_count",
            "assumptions_count"
        ])

        # Write hypothesis rows
        for idx, hypothesis in enumerate(hypotheses, 1):
            writer.writerow([
                idx,
                hypothesis.description,
                f"{hypothesis.confidence.value:.2f}",
                len(hypothesis.supporting_evidence),
                len(hypothesis.missing_data),
                len(hypothesis.assumptions)
            ])

        # Add failures section if present
        if failures:
            writer.writerow([])  # Empty row separator
            writer.writerow(["FAILURES"])
            writer.writerow(["source_name", "step", "error"])
            for failure in failures:
                writer.writerow([
                    failure['source_name'],
                    failure['step'],
                    failure['error']
                ])

        return output.getvalue()
