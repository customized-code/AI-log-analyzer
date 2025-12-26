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

"""LLM provider factory for creating providers based on configuration."""

import logging
from typing import List, Optional
from .contracts import LLMProvider
from .openai_provider import OpenAIProvider
from .Author_provider import AuthorProvider
from ..config.settings import LLMSettings
from ..config.llm_models import LLMModelConfig, YAMLModelLoader
from ..config.prompts import PromptConfig, YAMLPromptLoader
from ..core.exceptions import ConfigurationError

logger = logging.getLogger(__name__)


class LLMProviderFactory:
    """
    Factory for creating LLM provider instances.

    Supports multiple providers:
    - openai: OpenAI GPT models
    - Author: Author Author models
    - openrouter: OpenRouter proxy (future)
    - ollama: Self-hosted Ollama (future)

    Usage:
        settings = LLMSettings(provider="openai", api_key="sk-...")
        provider = LLMProviderFactory.create(settings)
        result = provider.analyze_logs(entries, "Analyze these logs")
    """

    # Registry of supported providers
    _PROVIDERS = {
        "openai": OpenAIProvider,
        "Author": AuthorProvider,
        # Future providers:
        # "openrouter": OpenRouterProvider,
        # "ollama": OllamaProvider,
    }

    @classmethod
    def create(
        cls,
        settings: LLMSettings,
        model_config: Optional[LLMModelConfig] = None,
        prompt_config: Optional[PromptConfig] = None
    ) -> LLMProvider:
        """
        Create LLM provider instance from settings.

        Args:
            settings: LLM configuration settings
            model_config: Optional model configuration for validation and defaults
                         If None, loads default configuration
            prompt_config: Optional prompt configuration for customizable prompts
                          If None, providers load default prompts internally

        Returns:
            Concrete LLM provider instance

        Raises:
            ConfigurationError: If provider is unsupported, model is invalid,
                              or configuration is invalid

        Example:
            >>> settings = LLMSettings(provider="openai", api_key="sk-...")
            >>> provider = LLMProviderFactory.create(settings)
            >>> isinstance(provider, LLMProvider)
            True
        """
        provider_name = settings.provider.lower()

        if provider_name not in cls._PROVIDERS:
            supported = ", ".join(cls._PROVIDERS.keys())
            raise ConfigurationError(
                f"Unsupported LLM provider: '{settings.provider}'. "
                f"Supported providers: {supported}"
            )

        # Load model config if not provided
        if model_config is None:
            loader = YAMLModelLoader()
            model_config = loader.load()

        # Validate and get model
        model = cls._validate_and_get_model(
            provider_name=provider_name,
            requested_model=settings.model,
            model_config=model_config
        )

        provider_class = cls._PROVIDERS[provider_name]

        try:
            # Create provider instance with settings, model config, prompt config, and retry config
            return provider_class(
                api_key=settings.api_key,
                model=model,
                temperature=settings.temperature,
                max_tokens=settings.max_tokens,
                timeout=settings.timeout,
                model_config=model_config,
                prompt_config=prompt_config,
                retry_config=settings.retry
            )
        except Exception as e:
            raise ConfigurationError(
                f"Failed to create {settings.provider} provider: {str(e)}"
            )

    @classmethod
    def _validate_and_get_model(
        cls,
        provider_name: str,
        requested_model: str,
        model_config: LLMModelConfig
    ) -> str:
        """
        Validate model against config and return appropriate model.

        Args:
            provider_name: Provider name (e.g., 'openai')
            requested_model: Model requested in settings
            model_config: Model configuration

        Returns:
            Validated model name to use

        Raises:
            ConfigurationError: If model is not found in config
        """
        provider_models = model_config.get_provider_models(provider_name)

        if provider_models is None:
            logger.warning(
                f"No model configuration found for provider '{provider_name}'. "
                f"Using requested model '{requested_model}' without validation."
            )
            return requested_model

        # Check if requested model exists in config
        model_def = provider_models.get_model(requested_model)

        if model_def is None:
            # Model not found - list available models
            available_models = [m.name for m in provider_models.models]
            raise ConfigurationError(
                f"Model '{requested_model}' not found in configuration for provider '{provider_name}'. "
                f"Available models: {', '.join(available_models)}. "
                f"Update your model in settings or add '{requested_model}' to config/llm_models.yaml"
            )

        # Warn if model is not recommended
        if not model_def.recommended:
            recommended_models = [m.name for m in provider_models.list_recommended()]
            logger.warning(
                f"Model '{requested_model}' is not recommended for production use. "
                f"Recommended models for {provider_name}: {', '.join(recommended_models)}"
            )

        return requested_model

    @classmethod
    def get_supported_providers(cls) -> List[str]:
        """
        Get list of supported provider names.

        Returns:
            List of provider name strings

        Example:
            >>> providers = LLMProviderFactory.get_supported_providers()
            >>> "openai" in providers
            True
        """
        return list(cls._PROVIDERS.keys())

    @classmethod
    def is_supported(cls, provider_name: str) -> bool:
        """
        Check if a provider is supported.

        Args:
            provider_name: Provider name to check (case-insensitive)

        Returns:
            True if provider is supported, False otherwise

        Example:
            >>> LLMProviderFactory.is_supported("openai")
            True
            >>> LLMProviderFactory.is_supported("OPENAI")
            True
            >>> LLMProviderFactory.is_supported("unknown")
            False
        """
        return provider_name.lower() in cls._PROVIDERS
