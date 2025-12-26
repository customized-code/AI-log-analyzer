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

"""LLM provider abstract interface and contracts."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any
from ..core.types import LogEntry


class LLMProvider(ABC):
    """
    Abstract base class for all LLM providers.

    All LLM provider implementations must implement this interface to ensure
    consistent behavior across different providers (OpenAI, Author, etc.).

    The interface defines three core operations:
    1. analyze_logs: Analyze log entries and return textual analysis
    2. generate_hypotheses: Generate root cause hypotheses from analysis
    3. health_check: Verify provider connectivity and configuration
    """

    @abstractmethod
    def analyze_logs(self, log_entries: List[LogEntry], prompt: str) -> str:
        """
        Analyze log entries using LLM and return textual analysis.

        Args:
            log_entries: List of log entries to analyze
            prompt: Analysis prompt/instructions for the LLM

        Returns:
            String containing the LLM's analysis of the logs

        Raises:
            LLMProviderError: If API call fails or returns invalid response
        """
        pass

    @abstractmethod
    def generate_hypotheses(self, analysis: str, count: int = 3) -> List[Dict[str, Any]]:
        """
        Generate root cause hypotheses from analysis text.

        Args:
            analysis: Textual analysis from analyze_logs()
            count: Number of hypotheses to generate (default: 3)

        Returns:
            List of hypothesis dictionaries, each containing:
                - description (str): Hypothesis description
                - confidence (float): Confidence score (0.0-1.0)
                - supporting_evidence (List[str]): Supporting facts
                - missing_data (List[str], optional): Unknown information
                - assumptions (List[str], optional): Assumptions made
                - validation_steps (List[dict], optional): Suggested validation

        Raises:
            LLMProviderError: If hypothesis generation fails
        """
        pass

    @abstractmethod
    def health_check(self) -> bool:
        """
        Check provider health and connectivity.

        Returns:
            True if provider is accessible and configured correctly,
            False otherwise

        Note:
            This method should not raise exceptions; return False on error.
        """
        pass
