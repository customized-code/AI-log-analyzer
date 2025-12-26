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

"""Exception hierarchy for the AI Log Analyzer."""


class LogAnalyzerError(Exception):
    """
    Base exception for all log analyzer errors.

    All custom exceptions in the application should inherit from this.
    """

    pass


class ConfigurationError(LogAnalyzerError):
    """
    Configuration loading or validation errors.

    Raised when:
    - Configuration file is invalid or missing
    - Required configuration values are missing
    - Configuration values fail validation
    """

    pass


class LogSourceError(LogAnalyzerError):
    """
    Log source access or parsing errors.

    Raised when:
    - Log file cannot be accessed
    - SSH connection fails
    - Log parsing fails
    - Log source is unavailable
    """

    pass


class LLMProviderError(LogAnalyzerError):
    """
    LLM provider API or communication errors.

    Raised when:
    - API key is invalid or missing
    - API request fails
    - API response cannot be parsed
    - Rate limits are exceeded
    - Provider is unavailable
    """

    pass


class AnalysisError(LogAnalyzerError):
    """
    Analysis execution errors.

    Raised when:
    - Hypothesis generation fails
    - Analysis pipeline encounters an error
    - Confidence calculation fails
    """

    pass
