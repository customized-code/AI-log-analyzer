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

"""Author Author LLM provider implementation using LangChain."""

import json
import ast
import logging
from typing import List, Dict, Any, Optional, Tuple
from langchain_Author import ChatAuthor
from langchain_core.messages import HumanMessage, SystemMessage

from .contracts import LLMProvider
from .chunking import LogChunker, ChunkConfig
from ..core.types import LogEntry
from ..core.exceptions import LLMProviderError, ConfigurationError
from ..config.prompts import PromptConfig, YAMLPromptLoader
from ..config.llm_models import LLMModelConfig, YAMLModelLoader
from ..config.settings import RetrySettings

logger = logging.getLogger(__name__)


# Author-specific token estimator (character-based)
class AuthorTokenEstimator:
    """
    Conservative token estimation for Author models.

    Uses character-based estimation since Author's tokenizer
    isn't publicly available via tiktoken.
    """

    def __init__(self, model: str = "Author-3-5-sonnet-20241022") -> None:
        """Initialize estimator for Author model."""
        self.model = model
        logger.debug(f"Initialized character-based token estimator for model: {model}")

    def estimate_tokens(
        self, log_entries: List[LogEntry], system_prompt: str = "", user_prompt: str = ""
    ) -> int:
        """
        Estimate tokens using character count.

        Author models: approximately 1 token per 4 characters (conservative: 1 token per 3 chars).

        Args:
            log_entries: List of log entries
            system_prompt: System prompt text
            user_prompt: User prompt text

        Returns:
            Estimated token count
        """
        # Format logs the same way as the provider
        formatted_logs = self._format_logs(log_entries)

        # Combine all text
        total_text = f"{system_prompt}\n{user_prompt}\n{formatted_logs}"

        # Conservative estimate: 1 token per 3 characters + overhead
        return len(total_text) // 3 + 50

    def _format_logs(self, entries: List[LogEntry]) -> str:
        """Format logs identically to Author provider's _format_logs_for_llm."""
        if not entries:
            return "No logs provided"

        lines = []
        for entry in entries:
            timestamp_str = entry.timestamp.strftime("%Y-%m-%d %H:%M:%S")
            line = f"[{timestamp_str}] {entry.level.value} [{entry.source}] {entry.message}"

            # Add metadata if present
            if entry.metadata:
                metadata_str = ", ".join(f"{k}={v}" for k, v in entry.metadata.items())
                line += f" | {metadata_str}"

            lines.append(line)

        return "\n".join(lines)


class AuthorProvider(LLMProvider):
    """
    Author Author provider implementation.

    Uses LangChain's ChatAuthor wrapper for API interaction.
    Supports deterministic mode (temperature=0.0) for consistent results.

    Attributes:
        api_key: Author API key
        model: Model identifier (e.g., 'Author-3-5-sonnet-20241022')
        temperature: Sampling temperature (0.0 = deterministic)
        max_tokens: Maximum tokens in response
        timeout: API request timeout in seconds
    """

    def __init__(
        self,
        api_key: str,
        model: str = "Author-3-5-sonnet-20241022",
        temperature: float = 0.0,
        max_tokens: int = 4000,
        timeout: int = 60,
        prompt_config: Optional[PromptConfig] = None,
        model_config: Optional[LLMModelConfig] = None,
        chunk_config: Optional[ChunkConfig] = None,
        retry_config: Optional[RetrySettings] = None
    ):
        """
        Initialize Author provider.

        Args:
            api_key: Author API key
            model: Model to use (default: Author-3-5-sonnet-20241022)
            temperature: Sampling temperature (default: 0.0 for deterministic)
            max_tokens: Maximum response tokens (default: 4000)
            timeout: Request timeout in seconds (default: 60)
            prompt_config: Optional prompt configuration (default: load from YAML)
            model_config: Optional model configuration for validation (default: None for backward compatibility)
            chunk_config: Optional chunking configuration (default: use defaults)
            retry_config: Optional retry configuration for rate limit handling (default: use defaults)
        """
        self.api_key = api_key
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout

        # Store model config (None for backward compatibility)
        self.model_config = model_config

        # Validate model if config provided
        if model_config is not None:
            validated_model = self._validate_model(model, model_config)
            self.model = validated_model
        else:
            # Backward compatibility: no validation
            self.model = model

        # Load prompts
        if prompt_config is None:
            loader = YAMLPromptLoader()
            self.prompts = loader.load()
        else:
            self.prompts = prompt_config

        # Initialize chunking components
        # Author has 200K context window, so use much higher limit
        self.chunk_config = chunk_config or ChunkConfig(
            max_tokens=190000  # Author 3.5 Sonnet has 200K context
        )
        self.token_estimator = AuthorTokenEstimator(model=self.model)
        self.log_chunker = LogChunker(self.chunk_config, self.token_estimator)

        # Configure retry settings
        retry_settings = retry_config or RetrySettings()
        max_retries = retry_settings.max_attempts if retry_settings.enabled else 0

        logger.debug(
            f"Initialized Author provider with model={self.model}, "
            f"max_tokens={max_tokens}, chunking_enabled=True, "
            f"chunk_max_tokens={self.chunk_config.max_tokens}, "
            f"retry_enabled={retry_settings.enabled}, max_retries={max_retries}"
        )

        # Initialize LangChain ChatAuthor with retry support
        self.llm = ChatAuthor(
            api_key=api_key,
            model=self.model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            max_retries=max_retries
        )

    def _validate_model(self, model: str, model_config: LLMModelConfig) -> str:
        """
        Validate model against configuration.

        Args:
            model: Model name to validate
            model_config: Model configuration

        Returns:
            Validated model name

        Raises:
            ConfigurationError: If model is not found in configuration
        """
        provider_models = model_config.get_provider_models("Author")

        if provider_models is None:
            logger.warning(
                "No model configuration found for provider 'Author'. "
                f"Using requested model '{model}' without validation."
            )
            return model

        # Check if requested model exists in config
        model_def = provider_models.get_model(model)

        if model_def is None:
            # Model not found - list available models
            available_models = [m.name for m in provider_models.models]
            raise ConfigurationError(
                f"Model '{model}' not found in configuration for provider 'Author'. "
                f"Available models: {', '.join(available_models)}. "
                f"Update your model in settings or add '{model}' to config/llm_models.yaml"
            )

        # Warn if model is not recommended
        if not model_def.recommended:
            recommended_models = [m.name for m in provider_models.list_recommended()]
            logger.warning(
                f"Model '{model}' is not recommended for production use. "
                f"Recommended models for Author: {', '.join(recommended_models)}"
            )

        return model

    def analyze_logs(self, log_entries: List[LogEntry], prompt: str) -> str:
        """
        Analyze log entries using Author Author.

        Automatically chunks large inputs to fit within token limits
        (though Author's 200K context rarely requires chunking).

        Args:
            log_entries: List of log entries to analyze
            prompt: Analysis instructions

        Returns:
            Textual analysis from Author

        Raises:
            LLMProviderError: If API call fails
        """
        try:
            # Get system prompt from configuration
            system_prompt = self.prompts.get_system_prompt("log_analysis")

            # Check if chunking is needed
            chunks = self.log_chunker.chunk_entries(
                log_entries, system_prompt, prompt
            )

            if len(chunks) == 1:
                # Single chunk - use existing logic
                return self._analyze_single_chunk(
                    log_entries, system_prompt, prompt
                )
            else:
                # Multiple chunks - analyze each and combine
                logger.info(f"Analyzing logs in {len(chunks)} chunks")
                return self._analyze_multiple_chunks(
                    chunks, system_prompt, prompt
                )

        except Exception as e:
            raise LLMProviderError(f"Author API error during log analysis: {str(e)}") from e

    def _analyze_single_chunk(
        self, log_entries: List[LogEntry], system_prompt: str, user_prompt: str
    ) -> str:
        """
        Analyze a single chunk of logs (existing logic).

        Args:
            log_entries: List of log entries to analyze
            system_prompt: System prompt for the LLM
            user_prompt: User's analysis instructions

        Returns:
            Textual analysis from Author
        """
        formatted_logs = self._format_logs_for_llm(log_entries)

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"{user_prompt}\n\nLogs:\n{formatted_logs}")
        ]

        response = self.llm.invoke(messages)
        return response.content

    def _analyze_multiple_chunks(
        self,
        chunks: List[Tuple[List[LogEntry], int]],
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        """
        Analyze multiple chunks and combine results.

        Args:
            chunks: List of (chunk_entries, chunk_number) tuples
            system_prompt: System prompt for the LLM
            user_prompt: User's analysis instructions

        Returns:
            Combined analysis from all chunks
        """
        chunk_analyses = []
        total_chunks = len(chunks)

        for chunk_entries, chunk_num in chunks:
            # Add chunk context to prompt
            chunk_prompt = (
                f"{user_prompt}\n\n"
                f"Note: This is chunk {chunk_num} of {total_chunks} from a larger log file. "
                f"Focus on identifying errors, patterns, and anomalies in this chunk."
            )

            # Analyze this chunk
            logger.debug(f"Analyzing chunk {chunk_num}/{total_chunks} with {len(chunk_entries)} entries")
            chunk_analysis = self._analyze_single_chunk(
                chunk_entries, system_prompt, chunk_prompt
            )

            chunk_analyses.append(
                f"=== Analysis of Chunk {chunk_num}/{total_chunks} ===\n{chunk_analysis}"
            )

        # Combine all chunk analyses
        combined = "\n\n".join(chunk_analyses)

        # Add summary header
        total_entries = sum(len(chunk[0]) for chunk in chunks)
        summary_header = f"""LOG ANALYSIS SUMMARY
Total log entries analyzed: {total_entries}
Analyzed in {total_chunks} chunks due to token limits

{combined}

=== CONSOLIDATED FINDINGS ===
This analysis was performed on {total_chunks} chunks of the log file.
Review the chunk analyses above for detailed findings.
Key patterns, errors, and anomalies have been identified across all chunks.
"""

        return summary_header

    def generate_hypotheses(self, analysis: str, count: int = 3) -> List[Dict[str, Any]]:
        """
        Generate root cause hypotheses from analysis.

        Args:
            analysis: Textual analysis from analyze_logs()
            count: Number of hypotheses to generate

        Returns:
            List of hypothesis dictionaries

        Raises:
            LLMProviderError: If hypothesis generation fails
        """
        try:
            # Get system prompt from configuration
            system_prompt = self.prompts.get_system_prompt("hypothesis_generation")

            # Truncate analysis if needed to fit within token budget
            # For Author models (200K context): system_prompt + user_prompt + analysis + response must fit
            # Reserve tokens: max_tokens for response, estimate for prompts
            truncated_analysis = self._truncate_analysis_for_hypotheses(
                analysis, system_prompt, count
            )

            # Construct messages
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"Generate {count} root cause hypotheses for this analysis:\n\n{truncated_analysis}")
            ]

            # Call Author API
            response = self.llm.invoke(messages)

            # Parse JSON response
            hypotheses = self._parse_hypothesis_response(response.content)

            return hypotheses

        except Exception as e:
            raise LLMProviderError(f"Author API error during hypothesis generation: {str(e)}")

    def health_check(self) -> bool:
        """
        Check Author API connectivity.

        Returns:
            True if API is accessible, False otherwise
        """
        try:
            # Simple health check with minimal tokens
            messages = [HumanMessage(content="ping")]
            response = self.llm.invoke(messages)

            return bool(response and response.content)

        except Exception:
            # Health check should not raise, just return False
            return False

    def _format_logs_for_llm(self, log_entries: List[LogEntry]) -> str:
        """
        Format log entries for LLM consumption.

        Args:
            log_entries: List of log entries

        Returns:
            Formatted string representation
        """
        if not log_entries:
            return "No logs provided"

        lines = []
        for entry in log_entries:
            timestamp_str = entry.timestamp.strftime("%Y-%m-%d %H:%M:%S")
            line = f"[{timestamp_str}] {entry.level.value} [{entry.source}] {entry.message}"

            # Add metadata if present
            if entry.metadata:
                metadata_str = ", ".join(f"{k}={v}" for k, v in entry.metadata.items())
                line += f" | {metadata_str}"

            lines.append(line)

        return "\n".join(lines)

    def _parse_hypothesis_response(self, response_text: str) -> List[Dict[str, Any]]:
        """
        Parse hypothesis JSON response from LLM.

        Args:
            response_text: Raw LLM response text

        Returns:
            List of hypothesis dictionaries

        Raises:
            LLMProviderError: If JSON parsing fails
        """
        try:
            # Try JSON parsing first
            try:
                data = json.loads(response_text)
            except json.JSONDecodeError:
                # Fallback: try to extract JSON from markdown code blocks
                if "```json" in response_text:
                    json_start = response_text.find("```json") + 7
                    json_end = response_text.find("```", json_start)
                    json_text = response_text[json_start:json_end].strip()
                    data = json.loads(json_text)
                elif "```" in response_text:
                    json_start = response_text.find("```") + 3
                    json_end = response_text.find("```", json_start)
                    json_text = response_text[json_start:json_end].strip()
                    data = json.loads(json_text)
                else:
                    # Try ast.literal_eval for Python dict strings
                    data = ast.literal_eval(response_text)

            # Extract hypotheses list
            if isinstance(data, dict) and "hypotheses" in data:
                hypotheses = data["hypotheses"]
            elif isinstance(data, list):
                hypotheses = data
            else:
                raise ValueError("Response does not contain hypotheses")

            # Validate structure
            for h in hypotheses:
                if not isinstance(h, dict):
                    raise ValueError("Hypothesis must be a dictionary")
                if "description" not in h or "confidence" not in h:
                    raise ValueError("Hypothesis missing required fields")

            return hypotheses

        except Exception as e:
            raise LLMProviderError(f"Failed to parse hypothesis response: {str(e)}\nResponse: {response_text[:200]}")

    def _truncate_analysis_for_hypotheses(
        self, analysis: str, system_prompt: str, count: int
    ) -> str:
        """
        Truncate analysis text to fit within token budget for hypothesis generation.

        Args:
            analysis: Full analysis text
            system_prompt: System prompt for hypothesis generation
            count: Number of hypotheses to generate

        Returns:
            Truncated analysis that fits within token budget
        """
        # Get model's context window
        # All Author 3 models have 200K context window
        context_window = 200000

        # Estimate tokens for fixed parts
        user_prompt_template = f"Generate {count} root cause hypotheses for this analysis:\n\n"
        system_tokens = self._estimate_text_tokens(system_prompt)
        user_prompt_tokens = self._estimate_text_tokens(user_prompt_template)

        # Reserve tokens for response
        response_tokens = self.max_tokens

        # Calculate available tokens for analysis
        available_tokens = context_window - system_tokens - user_prompt_tokens - response_tokens

        # Add safety margin (10%)
        available_tokens = int(available_tokens * 0.9)

        # Estimate analysis tokens
        analysis_tokens = self._estimate_text_tokens(analysis)

        if analysis_tokens <= available_tokens:
            # No truncation needed
            logger.debug(
                f"No truncation needed for hypothesis generation. "
                f"Analysis: {analysis_tokens} tokens, Available: {available_tokens} tokens"
            )
            return analysis

        # Truncate analysis to fit
        # Rough estimate: keep proportional amount of text
        char_ratio = available_tokens / analysis_tokens
        target_chars = int(len(analysis) * char_ratio)

        # Truncate and add indicator
        truncated = analysis[:target_chars]

        # Try to truncate at sentence boundary
        last_period = truncated.rfind('.')
        if last_period > target_chars * 0.8:  # If period is in last 20%, use it
            truncated = truncated[:last_period + 1]

        truncated += "\n\n[Analysis truncated to fit token limits. Key findings preserved above.]"

        logger.warning(
            f"Truncated analysis for hypothesis generation: "
            f"{analysis_tokens} tokens -> ~{available_tokens} tokens "
            f"(context: {context_window}, reserved for response: {response_tokens})"
        )

        return truncated

    def _estimate_text_tokens(self, text: str) -> int:
        """
        Estimate token count for a text string using character-based estimation.

        Author models: approximately 1 token per 4 characters (conservative: 1 token per 3 chars).

        Args:
            text: Text to estimate

        Returns:
            Estimated token count
        """
        # Conservative estimate: 1 token per 3 characters + overhead
        return len(text) // 3 + 50
