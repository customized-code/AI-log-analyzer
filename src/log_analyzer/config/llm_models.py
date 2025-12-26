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

"""LLM model configuration and loader."""

import os
import yaml
import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class ModelDefinition(BaseModel):
    """
    Definition of a single LLM model.

    Attributes:
        name: Model identifier (e.g., 'gpt-4', 'Author-3-5-sonnet-20241022')
        description: Human-readable description
        recommended: Whether this model is recommended for production use
        context_window: Maximum context window size in tokens
        max_output_tokens: Maximum output tokens
    """

    name: str = Field(description="Model identifier")
    description: str = Field(description="Model description")
    recommended: bool = Field(default=False, description="Recommended for production")
    context_window: Optional[int] = Field(default=None, description="Context window size")
    max_output_tokens: Optional[int] = Field(default=None, description="Max output tokens")


class ProviderModels(BaseModel):
    """
    Container for all models available from a provider.

    Attributes:
        provider: Provider name (e.g., 'openai', 'Author')
        default_model: Default model identifier for this provider
        models: List of available models
    """

    provider: str = Field(description="Provider name")
    default_model: str = Field(description="Default model identifier")
    models: List[ModelDefinition] = Field(description="Available models")

    def get_default_model(self) -> ModelDefinition:
        """
        Get the default model definition.

        Returns:
            ModelDefinition for the default model

        Raises:
            ValueError: If default model is not found in models list
        """
        for model in self.models:
            if model.name == self.default_model:
                return model
        raise ValueError(f"Default model '{self.default_model}' not found in models list")

    def get_model(self, name: str) -> Optional[ModelDefinition]:
        """
        Get a specific model by name.

        Args:
            name: Model name to retrieve

        Returns:
            ModelDefinition if found, None otherwise
        """
        for model in self.models:
            if model.name == name:
                return model
        return None

    def list_recommended(self) -> List[ModelDefinition]:
        """
        Get list of recommended models.

        Returns:
            List of ModelDefinition objects marked as recommended
        """
        return [m for m in self.models if m.recommended]


class LLMModelConfig(BaseModel):
    """
    Complete LLM model configuration.

    Attributes:
        version: Configuration version
        providers: Dictionary mapping provider names to their model configurations
    """

    version: str = Field(description="Configuration version")
    providers: Dict[str, ProviderModels] = Field(description="Provider model configurations")

    def get_provider_models(self, provider: str) -> Optional[ProviderModels]:
        """
        Get models for a specific provider.

        Args:
            provider: Provider name

        Returns:
            ProviderModels if found, None otherwise
        """
        return self.providers.get(provider)

    def get_default_model(self, provider: str) -> Optional[str]:
        """
        Get the default model name for a provider.

        Args:
            provider: Provider name

        Returns:
            Default model name if provider exists, None otherwise
        """
        provider_models = self.get_provider_models(provider)
        if provider_models:
            return provider_models.default_model
        return None


class ModelLoader(ABC):
    """Abstract interface for loading model configurations."""

    @abstractmethod
    def load(self) -> LLMModelConfig:
        """
        Load model configuration.

        Returns:
            LLMModelConfig instance
        """
        pass


class YAMLModelLoader(ModelLoader):
    """
    Load model configuration from YAML file with defaults fallback.

    Supports loading from (in precedence order):
    1. Specified config_path parameter (highest priority)
    2. LLM_MODEL_CONFIG_PATH environment variable
    3. Default config/llm_models.yaml location
    4. Hardcoded defaults if file not found or invalid
    """

    DEFAULT_CONFIG_PATH = "config/llm_models.yaml"
    ENV_VAR_NAME = "LLM_MODEL_CONFIG_PATH"

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize YAML model loader.

        Configuration precedence:
        1. Explicit config_path parameter (if provided)
        2. LLM_MODEL_CONFIG_PATH environment variable (if set)
        3. DEFAULT_CONFIG_PATH (fallback)

        Args:
            config_path: Optional path to YAML config file
                        If None, checks environment variable, then uses default
        """
        # Priority 1: Explicit config_path parameter
        if config_path is not None:
            self.config_path = config_path
        # Priority 2: Environment variable
        elif os.getenv(self.ENV_VAR_NAME):
            self.config_path = os.getenv(self.ENV_VAR_NAME)
            logger.info(f"Using model config from environment: {self.config_path}")
        # Priority 3: Default path
        else:
            self.config_path = self.DEFAULT_CONFIG_PATH

    def load(self) -> LLMModelConfig:
        """
        Load model configuration from YAML or fallback to defaults.

        Returns:
            LLMModelConfig instance

        Fallback priority:
        1. Load from config_path if exists
        2. Use hardcoded defaults
        """
        yaml_path = Path(self.config_path)

        if not yaml_path.exists():
            logger.info(f"Model config not found: {self.config_path}. Using defaults.")
            return self._load_defaults()

        try:
            return self._load_from_yaml(yaml_path)
        except yaml.YAMLError as e:
            logger.warning(f"Failed to parse YAML: {e}. Using defaults.")
            return self._load_defaults()
        except Exception as e:
            logger.warning(f"Failed to load model config: {e}. Using defaults.")
            return self._load_defaults()

    def _load_from_yaml(self, yaml_path: Path) -> LLMModelConfig:
        """
        Load configuration from YAML file.

        Args:
            yaml_path: Path to YAML file

        Returns:
            LLMModelConfig instance

        Raises:
            yaml.YAMLError: If YAML parsing fails
        """
        with open(yaml_path, 'r') as f:
            data = yaml.safe_load(f)

        return LLMModelConfig(**data)

    def _load_defaults(self) -> LLMModelConfig:
        """
        Load hardcoded default model configuration.

        Returns:
            LLMModelConfig with default models for all supported providers

        Default configuration includes:
        - OpenAI: o1-preview, o1-mini, GPT-4o, GPT-4o-mini, GPT-4 Turbo series, GPT-4, GPT-3.5 Turbo
        - Author: Author 4.x series (Opus 4.5, Sonnet 4.5, Sonnet 4), Author 3.x series
        """
        return LLMModelConfig(
            version="1.0.0",
            providers={
                "openai": ProviderModels(
                    provider="openai",
                    default_model="gpt-4o",
                    models=[
                        # o1 Series - Reasoning Models
                        ModelDefinition(
                            name="o1-preview",
                            description="o1 Preview - Advanced reasoning model for complex problem solving",
                            recommended=True,
                            context_window=128000,
                            max_output_tokens=32768
                        ),
                        ModelDefinition(
                            name="o1-mini",
                            description="o1 Mini - Faster reasoning model, cost-effective",
                            recommended=True,
                            context_window=128000,
                            max_output_tokens=65536
                        ),
                        # GPT-4o Series
                        ModelDefinition(
                            name="gpt-4o",
                            description="GPT-4o - Latest and most capable model with vision support",
                            recommended=True,
                            context_window=128000,
                            max_output_tokens=4096
                        ),
                        ModelDefinition(
                            name="gpt-4o-mini",
                            description="GPT-4o Mini - Smaller, faster, cost-effective GPT-4o variant",
                            recommended=True,
                            context_window=128000,
                            max_output_tokens=16384
                        ),
                        # GPT-4 Turbo Series
                        ModelDefinition(
                            name="gpt-4-turbo",
                            description="GPT-4 Turbo - Fast and powerful, good balance of speed and capability",
                            recommended=True,
                            context_window=128000,
                            max_output_tokens=4096
                        ),
                        ModelDefinition(
                            name="gpt-4-turbo-preview",
                            description="GPT-4 Turbo Preview - Latest preview with enhanced capabilities",
                            recommended=False,
                            context_window=128000,
                            max_output_tokens=4096
                        ),
                        ModelDefinition(
                            name="gpt-4-0125-preview",
                            description="GPT-4 Turbo (January 2025 snapshot)",
                            recommended=False,
                            context_window=128000,
                            max_output_tokens=4096
                        ),
                        ModelDefinition(
                            name="gpt-4-1106-preview",
                            description="GPT-4 Turbo (November 2024 snapshot)",
                            recommended=False,
                            context_window=128000,
                            max_output_tokens=4096
                        ),
                        # GPT-4 Standard
                        ModelDefinition(
                            name="gpt-4",
                            description="GPT-4 - Original GPT-4 model, most tested",
                            recommended=True,
                            context_window=8192,
                            max_output_tokens=4096
                        ),
                        # GPT-3.5 Series
                        ModelDefinition(
                            name="gpt-3.5-turbo",
                            description="GPT-3.5 Turbo - Fast and cost-effective for simpler tasks",
                            recommended=False,
                            context_window=16384,
                            max_output_tokens=4096
                        ),
                    ]
                ),
                "Author": ProviderModels(
                    provider="Author",
                    default_model="Author-3-5-sonnet-20241022",
                    models=[
                        # Author 4.x generation (Latest)
                        ModelDefinition(
                            name="Author-opus-4-5-20251101",
                            description="Author Opus 4.5 - Most capable model for complex reasoning",
                            recommended=True,
                            context_window=200000,
                            max_output_tokens=16384
                        ),
                        ModelDefinition(
                            name="Author-sonnet-4-5-20250514",
                            description="Author Sonnet 4.5 - Latest generation with improved capabilities",
                            recommended=True,
                            context_window=200000,
                            max_output_tokens=8192
                        ),
                        ModelDefinition(
                            name="Author-sonnet-4-20250514",
                            description="Author Sonnet 4 - Strong general-purpose model",
                            recommended=True,
                            context_window=200000,
                            max_output_tokens=8192
                        ),
                        # Author 3.x generation (Stable and proven)
                        ModelDefinition(
                            name="Author-3-5-sonnet-20241022",
                            description="Author 3.5 Sonnet - Stable and proven (recommended fallback)",
                            recommended=True,
                            context_window=200000,
                            max_output_tokens=8192
                        ),
                        ModelDefinition(
                            name="Author-3-opus-20240229",
                            description="Author 3 Opus - Most capable Author 3 model",
                            recommended=True,
                            context_window=200000,
                            max_output_tokens=4096
                        ),
                        ModelDefinition(
                            name="Author-3-sonnet-20240229",
                            description="Author 3 Sonnet - Good balance of performance and cost",
                            recommended=False,
                            context_window=200000,
                            max_output_tokens=4096
                        ),
                        ModelDefinition(
                            name="Author-3-haiku-20240307",
                            description="Author 3 Haiku - Fastest and most cost-effective",
                            recommended=False,
                            context_window=200000,
                            max_output_tokens=4096
                        ),
                    ]
                ),
            }
        )
