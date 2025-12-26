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

"""Core types and exceptions for the AI Log Analyzer."""

from .types import (
    LogLevel,
    LogEntry,
    ConfidenceScore,
    ValidationStep,
    Hypothesis,
    AnalysisResult,
)

from .exceptions import (
    LogAnalyzerError,
    ConfigurationError,
    LogSourceError,
    LLMProviderError,
    AnalysisError,
)

__all__ = [
    # Types
    "LogLevel",
    "LogEntry",
    "ConfidenceScore",
    "ValidationStep",
    "Hypothesis",
    "AnalysisResult",
    # Exceptions
    "LogAnalyzerError",
    "ConfigurationError",
    "LogSourceError",
    "LLMProviderError",
    "AnalysisError",
]
