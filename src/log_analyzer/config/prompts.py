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

"""Prompt configuration system for LLM providers.

This module provides abstraction for LLM prompts, supporting:
- Static and templated prompts
- YAML configuration loading
- Provider-agnostic prompt management
- Graceful fallback to defaults
"""

import os
import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Any, Optional
import yaml
from pydantic import BaseModel, Field, ValidationError

logger = logging.getLogger(__name__)


# ==============================================================================
# Core Models
# ==============================================================================

class PromptDefinition(BaseModel):
    """
    Definition of a single prompt with template support.

    Attributes:
        content: The prompt text (may contain {variable} placeholders)
        description: Human-readable description of the prompt's purpose
        supports_templating: Whether the prompt uses template variables
        required_variables: List of required variable names for templating
    """

    content: str = Field(..., description="The prompt text")
    description: str = Field(..., description="Prompt description")
    supports_templating: bool = Field(
        default=False,
        description="Whether the prompt supports variable substitution"
    )
    required_variables: List[str] = Field(
        default_factory=list,
        description="Required template variables"
    )

    def render(self, **kwargs) -> str:
        """
        Render the prompt with template variable substitution.

        Args:
            **kwargs: Template variables to substitute

        Returns:
            Rendered prompt string

        Raises:
            ValueError: If required variables are missing

        Example:
            >>> prompt = PromptDefinition(
            ...     content="Hello {name}",
            ...     description="Greeting",
            ...     supports_templating=True,
            ...     required_variables=["name"]
            ... )
            >>> prompt.render(name="Alice")
            'Hello Alice'
        """
        if not self.supports_templating:
            return self.content

        # Check for missing required variables
        missing = [var for var in self.required_variables if var not in kwargs]
        if missing:
            raise ValueError(
                f"Missing required variables for prompt rendering: {missing}"
            )

        # Render template
        return self.content.format(**kwargs)


class SystemPrompts(BaseModel):
    """Container for system-level prompts sent to LLMs."""

    log_analysis: PromptDefinition = Field(
        ...,
        description="System prompt for initial log analysis"
    )
    hypothesis_generation: PromptDefinition = Field(
        ...,
        description="System prompt for root cause hypothesis generation"
    )


class UserPrompts(BaseModel):
    """Container for user-facing prompts."""

    initial_analysis: PromptDefinition = Field(
        ...,
        description="Initial analysis prompt for CLI and REPL"
    )
    followup_query: PromptDefinition = Field(
        ...,
        description="Follow-up question template for REPL mode"
    )


class PromptConfig(BaseModel):
    """
    Main prompt configuration.

    Contains all system and user prompts with accessor methods.
    """

    version: str = Field(default="1.0.0", description="Configuration version")
    system: SystemPrompts = Field(..., description="System prompts")
    user: UserPrompts = Field(..., description="User prompts")

    def get_system_prompt(self, key: str, provider: Optional[str] = None) -> str:
        """
        Get system prompt by key.

        Args:
            key: Prompt key ('log_analysis', 'hypothesis_generation')
            provider: Optional provider name (for future provider-specific prompts)

        Returns:
            Rendered prompt string

        Raises:
            KeyError: If prompt key is invalid

        Example:
            >>> config.get_system_prompt("log_analysis")
            'You are an expert SRE...'
        """
        if not hasattr(self.system, key):
            raise KeyError(f"Unknown system prompt key: {key}")

        prompt_def = getattr(self.system, key)
        return prompt_def.render()

    def get_user_prompt(self, key: str, **kwargs) -> str:
        """
        Get user prompt by key with template rendering.

        Args:
            key: Prompt key ('initial_analysis', 'followup_query')
            **kwargs: Template variables for rendering

        Returns:
            Rendered prompt string

        Raises:
            KeyError: If prompt key is invalid
            ValueError: If required variables are missing

        Example:
            >>> config.get_user_prompt("followup_query", context="...", question="...")
            'Context: ...\nQuestion: ...'
        """
        if not hasattr(self.user, key):
            raise KeyError(f"Unknown user prompt key: {key}")

        prompt_def = getattr(self.user, key)
        return prompt_def.render(**kwargs)


# ==============================================================================
# Prompt Loaders
# ==============================================================================

class PromptLoader(ABC):
    """Abstract interface for loading prompt configurations."""

    @abstractmethod
    def load(self) -> PromptConfig:
        """
        Load prompt configuration.

        Returns:
            PromptConfig instance

        Raises:
            Exception: If loading fails (implementation-specific)
        """
        pass


class YAMLPromptLoader(PromptLoader):
    """
    Load prompt configuration from YAML file with defaults fallback.

    Configuration precedence:
    1. CLI-provided path (config_path parameter)
    2. Environment variable PROMPT_CONFIG_PATH
    3. Default location: config/prompts.yaml
    4. Hardcoded defaults
    """

    DEFAULT_CONFIG_PATH = "config/prompts.yaml"

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize YAML loader.

        Args:
            config_path: Optional path to YAML config file
        """
        self.config_path = config_path or os.getenv(
            "PROMPT_CONFIG_PATH",
            self.DEFAULT_CONFIG_PATH
        )

    def load(self) -> PromptConfig:
        """
        Load prompt configuration from YAML or defaults.

        Returns:
            PromptConfig instance

        Fallback behavior:
        - If YAML file doesn't exist → use defaults
        - If YAML is malformed → log warning, use defaults
        - If validation fails → log error, use defaults
        """
        yaml_path = Path(self.config_path)

        if not yaml_path.exists():
            logger.info(
                f"Prompt config file not found: {self.config_path}. Using defaults."
            )
            return self._load_defaults()

        try:
            return self._load_from_yaml(yaml_path)
        except yaml.YAMLError as e:
            logger.warning(
                f"Failed to parse YAML prompt config: {e}. Using defaults."
            )
            return self._load_defaults()
        except ValidationError as e:
            logger.error(
                f"Invalid prompt configuration: {e}. Using defaults."
            )
            return self._load_defaults()
        except Exception as e:
            logger.error(
                f"Unexpected error loading prompts: {e}. Using defaults."
            )
            return self._load_defaults()

    def _load_from_yaml(self, yaml_path: Path) -> PromptConfig:
        """
        Load and parse YAML configuration file.

        Args:
            yaml_path: Path to YAML file

        Returns:
            PromptConfig instance

        Raises:
            yaml.YAMLError: If YAML parsing fails
            ValidationError: If validation fails
        """
        with open(yaml_path, 'r') as f:
            data = yaml.safe_load(f)

        # Extract prompt definitions from YAML structure
        prompts_data = data.get('prompts', {})
        system_data = prompts_data.get('system', {})
        user_data = prompts_data.get('user', {})

        # Build SystemPrompts
        system_prompts = SystemPrompts(
            log_analysis=PromptDefinition(**system_data['log_analysis']),
            hypothesis_generation=PromptDefinition(**system_data['hypothesis_generation'])
        )

        # Build UserPrompts
        user_prompts = UserPrompts(
            initial_analysis=PromptDefinition(**user_data['initial_analysis']),
            followup_query=PromptDefinition(**user_data['followup_query'])
        )

        # Build PromptConfig
        return PromptConfig(
            version=data.get('version', '1.0.0'),
            system=system_prompts,
            user=user_prompts
        )

    def _load_defaults(self) -> PromptConfig:
        """
        Load hardcoded default prompts.

        Returns:
            PromptConfig with default prompts

        These defaults match the current hardcoded prompts in:
        - openai_provider.py:96-103 (log analysis)
        - openai_provider.py:131-156 (hypothesis generation)
        - cli/main.py:247 (initial analysis)
        """
        system_prompts = SystemPrompts(
            log_analysis=PromptDefinition(
                content="""You are an expert SRE analyzing log files to identify issues and root causes.
Provide clear, actionable analysis focusing on:
- Error patterns and frequencies
- Timeline of events
- Potential correlations between events
- Severity assessment
""",
                description="System prompt for initial log analysis",
                supports_templating=False
            ),
            hypothesis_generation=PromptDefinition(
                content="""You are an expert SRE generating root cause hypotheses.
Generate hypotheses with:
- description: Clear hypothesis statement
- confidence: Score 0.0-1.0 based on evidence strength
- supporting_evidence: List of facts supporting this hypothesis
- missing_data: List of unknowns that limit confidence
- assumptions: List of assumptions made
- validation_steps: List of commands/checks to validate hypothesis

Return ONLY valid JSON in this exact format:
{
  "hypotheses": [
    {
      "description": "...",
      "confidence": 0.85,
      "supporting_evidence": ["...", "..."],
      "missing_data": ["..."],
      "assumptions": ["..."],
      "validation_steps": [
        {"command": "...", "purpose": "...", "expected_output": "..."}
      ]
    }
  ]
}
""",
                description="System prompt for root cause hypothesis generation",
                supports_templating=False
            )
        )

        user_prompts = UserPrompts(
            initial_analysis=PromptDefinition(
                content="Analyze these log entries for errors, warnings, and potential issues. Identify patterns and root causes.",
                description="Initial analysis prompt for CLI and REPL",
                supports_templating=False
            ),
            followup_query=PromptDefinition(
                content="{context}\n\nUser question: {question}\n\nProvide a clear, concise answer based on the log analysis.",
                description="Follow-up question template for REPL mode",
                supports_templating=True,
                required_variables=["context", "question"]
            )
        )

        return PromptConfig(
            version="1.0.0",
            system=system_prompts,
            user=user_prompts
        )
