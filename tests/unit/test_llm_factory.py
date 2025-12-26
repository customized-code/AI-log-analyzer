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

"""Unit tests for LLM provider factory."""

import pytest
import tempfile
import yaml
from pathlib import Path
from src.log_analyzer.llm.factory import LLMProviderFactory
from src.log_analyzer.llm.contracts import LLMProvider
from src.log_analyzer.llm.openai_provider import OpenAIProvider
from src.log_analyzer.llm.Author_provider import AuthorProvider
from src.log_analyzer.config.settings import LLMSettings
from src.log_analyzer.config.llm_models import LLMModelConfig, YAMLModelLoader
from src.log_analyzer.config.prompts import PromptConfig, YAMLPromptLoader
from src.log_analyzer.core.exceptions import ConfigurationError


@pytest.mark.unit
class TestLLMProviderFactory:
    """Test LLM provider factory"""

    def test_create_openai_provider(self):
        """Test creating OpenAI provider via factory"""
        settings = LLMSettings(
            provider="openai",
            api_key="sk-test-key",
            model="gpt-4",
            temperature=0.0
        )

        provider = LLMProviderFactory.create(settings)

        assert isinstance(provider, LLMProvider)
        assert isinstance(provider, OpenAIProvider)
        assert provider.model == "gpt-4"
        assert provider.temperature == 0.0

    def test_create_Author_provider(self):
        """Test creating Author provider via factory"""
        settings = LLMSettings(
            provider="Author",
            api_key="sk-ant-test-key",
            model="Author-3-5-sonnet-20241022",
            temperature=0.0
        )

        provider = LLMProviderFactory.create(settings)

        assert isinstance(provider, LLMProvider)
        assert isinstance(provider, AuthorProvider)
        assert provider.model == "Author-3-5-sonnet-20241022"

    def test_create_with_custom_timeout(self):
        """Test factory respects custom timeout"""
        settings = LLMSettings(
            provider="openai",
            api_key="sk-test",
            timeout=120
        )

        provider = LLMProviderFactory.create(settings)

        assert provider.timeout == 120

    def test_create_with_custom_max_tokens(self):
        """Test factory respects custom max_tokens"""
        settings = LLMSettings(
            provider="openai",
            api_key="sk-test",
            max_tokens=8000
        )

        provider = LLMProviderFactory.create(settings)

        assert provider.max_tokens == 8000

    def test_create_unsupported_provider(self):
        """Test creating provider with unsupported provider name"""
        settings = LLMSettings(
            provider="unsupported-provider",
            api_key="test-key"
        )

        with pytest.raises(ConfigurationError) as exc_info:
            LLMProviderFactory.create(settings)

        assert "unsupported" in str(exc_info.value).lower() or "unknown" in str(exc_info.value).lower()

    def test_create_provider_case_insensitive(self):
        """Test provider name is case-insensitive"""
        settings_upper = LLMSettings(
            provider="OPENAI",
            api_key="sk-test"
        )

        provider = LLMProviderFactory.create(settings_upper)

        assert isinstance(provider, OpenAIProvider)

    def test_factory_returns_interface_type(self):
        """Test factory always returns LLMProvider interface"""
        openai_settings = LLMSettings(provider="openai", api_key="sk-test", model="gpt-4o")
        Author_settings = LLMSettings(provider="Author", api_key="sk-ant-test", model="Author-3-5-sonnet-20241022")

        openai_provider = LLMProviderFactory.create(openai_settings)
        Author_provider = LLMProviderFactory.create(Author_settings)

        # Both should be LLMProvider instances
        assert isinstance(openai_provider, LLMProvider)
        assert isinstance(Author_provider, LLMProvider)

        # Both should have interface methods
        assert hasattr(openai_provider, 'analyze_logs')
        assert hasattr(Author_provider, 'analyze_logs')

    def test_get_supported_providers(self):
        """Test getting list of supported providers"""
        providers = LLMProviderFactory.get_supported_providers()

        assert isinstance(providers, list)
        assert "openai" in providers
        assert "Author" in providers
        assert len(providers) >= 2

    def test_is_provider_supported(self):
        """Test checking if provider is supported"""
        assert LLMProviderFactory.is_supported("openai") is True
        assert LLMProviderFactory.is_supported("Author") is True
        assert LLMProviderFactory.is_supported("OPENAI") is True  # Case-insensitive
        assert LLMProviderFactory.is_supported("unknown-provider") is False

    def test_factory_validates_against_custom_model_config(self):
        """Test that factory validates models against custom model configuration"""
        # Create model config with only gpt-4-turbo
        model_config_data = {
            'version': '1.0.0',
            'providers': {
                'openai': {
                    'provider': 'openai',
                    'default_model': 'gpt-4-turbo',
                    'models': [
                        {
                            'name': 'gpt-4-turbo',
                            'description': 'GPT-4 Turbo',
                            'recommended': True
                        },
                        {
                            'name': 'gpt-4',
                            'description': 'GPT-4',
                            'recommended': True
                        }
                    ]
                }
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml.dump(model_config_data))
            temp_path = f.name

        try:
            loader = YAMLModelLoader(config_path=temp_path)
            model_config = loader.load()

            # Settings with valid model
            settings = LLMSettings(
                provider="openai",
                api_key="sk-test",
                model="gpt-4"
            )

            # Factory should validate and create provider
            provider = LLMProviderFactory.create(settings, model_config=model_config)

            assert provider.model == "gpt-4"
            assert isinstance(provider, OpenAIProvider)
        finally:
            Path(temp_path).unlink()

    def test_factory_uses_specified_model_over_default(self):
        """Test that explicitly specified model takes precedence over config default"""
        loader = YAMLModelLoader(config_path=None)
        model_config = loader._load_defaults()

        settings = LLMSettings(
            provider="openai",
            api_key="sk-test",
            model="gpt-3.5-turbo"  # Explicit model choice
        )

        provider = LLMProviderFactory.create(settings, model_config=model_config)

        assert provider.model == "gpt-3.5-turbo"  # Respects explicit choice

    def test_factory_validates_model_exists_in_config(self):
        """Test that factory validates model exists in provider's model list"""
        loader = YAMLModelLoader(config_path=None)
        model_config = loader._load_defaults()

        settings = LLMSettings(
            provider="openai",
            api_key="sk-test",
            model="nonexistent-model-xyz"
        )

        # Should raise ConfigurationError for invalid model
        with pytest.raises(ConfigurationError) as exc_info:
            LLMProviderFactory.create(settings, model_config=model_config)

        assert "model" in str(exc_info.value).lower()
        assert "nonexistent-model-xyz" in str(exc_info.value)

    def test_factory_works_without_model_config(self):
        """Test that factory still works without model config (backward compatibility)"""
        settings = LLMSettings(
            provider="openai",
            api_key="sk-test",
            model="gpt-4"
        )

        # Should work without model_config parameter
        provider = LLMProviderFactory.create(settings)

        assert isinstance(provider, OpenAIProvider)
        assert provider.model == "gpt-4"

    def test_factory_loads_default_config_if_none_provided(self):
        """Test that factory loads default model config if none provided"""
        settings = LLMSettings(
            provider="Author",
            api_key="sk-ant-test",
            model="Author-3-5-sonnet-20241022"
        )

        # Factory should load default config internally
        provider = LLMProviderFactory.create(settings)

        assert isinstance(provider, AuthorProvider)
        assert provider.model == "Author-3-5-sonnet-20241022"

    def test_factory_warns_on_non_recommended_model(self, caplog):
        """Test that factory logs warning for non-recommended models"""
        loader = YAMLModelLoader(config_path=None)
        model_config = loader._load_defaults()

        settings = LLMSettings(
            provider="openai",
            api_key="sk-test",
            model="gpt-3.5-turbo"  # Valid but not recommended
        )

        provider = LLMProviderFactory.create(settings, model_config=model_config)

        # Should create provider successfully
        assert isinstance(provider, OpenAIProvider)

        # Should log warning about non-recommended model
        assert any("not recommended" in record.message.lower() for record in caplog.records)

    def test_factory_accepts_prompt_config(self):
        """Test that factory accepts and passes prompt_config to providers"""
        # Load prompt config
        prompt_loader = YAMLPromptLoader()
        prompt_config = prompt_loader._load_defaults()

        settings = LLMSettings(
            provider="openai",
            api_key="sk-test",
            model="gpt-4o"
        )

        # Factory should accept prompt_config parameter
        provider = LLMProviderFactory.create(settings, prompt_config=prompt_config)

        assert isinstance(provider, OpenAIProvider)
        assert hasattr(provider, 'prompts')
        assert provider.prompts is not None

    def test_factory_creates_provider_with_custom_prompts(self):
        """Test that factory creates provider with custom prompt configuration"""
        # Create custom prompt config
        prompt_loader = YAMLPromptLoader()
        prompt_config = prompt_loader._load_defaults()

        settings = LLMSettings(
            provider="Author",
            api_key="sk-ant-test",
            model="Author-3-5-sonnet-20241022"
        )

        # Create provider with custom prompts
        provider = LLMProviderFactory.create(settings, prompt_config=prompt_config)

        assert isinstance(provider, AuthorProvider)
        assert provider.prompts is not None
        # Verify prompts are accessible
        system_prompt = provider.prompts.get_system_prompt("log_analysis")
        assert isinstance(system_prompt, str)
        assert len(system_prompt) > 0

    def test_factory_works_without_prompt_config(self):
        """Test backward compatibility - factory works without prompt_config parameter"""
        settings = LLMSettings(
            provider="openai",
            api_key="sk-test",
            model="gpt-4o"
        )

        # Should work without prompt_config parameter (loads defaults internally)
        provider = LLMProviderFactory.create(settings)

        assert isinstance(provider, OpenAIProvider)
        assert hasattr(provider, 'prompts')
        assert provider.prompts is not None

    def test_factory_passes_both_model_and_prompt_config(self):
        """Test that factory can pass both model_config and prompt_config to providers"""
        # Load both configs
        model_loader = YAMLModelLoader()
        model_config = model_loader._load_defaults()

        prompt_loader = YAMLPromptLoader()
        prompt_config = prompt_loader._load_defaults()

        settings = LLMSettings(
            provider="openai",
            api_key="sk-test",
            model="gpt-4-turbo"
        )

        # Factory should accept both parameters
        provider = LLMProviderFactory.create(
            settings,
            model_config=model_config,
            prompt_config=prompt_config
        )

        assert isinstance(provider, OpenAIProvider)
        assert provider.model == "gpt-4-turbo"
        assert provider.prompts is not None
        assert provider.model_config is not None
