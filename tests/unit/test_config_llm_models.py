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

"""Unit tests for LLM model configuration."""

import os
import pytest
import tempfile
import yaml
from pathlib import Path
from src.log_analyzer.config.llm_models import (
    ModelDefinition,
    ProviderModels,
    LLMModelConfig,
    YAMLModelLoader
)


@pytest.mark.unit
class TestModelDefinition:
    """Test ModelDefinition data model."""

    def test_create_model_definition(self):
        """Test creating a model definition."""
        model = ModelDefinition(
            name="gpt-4",
            description="GPT-4 model",
            recommended=True,
            context_window=8192,
            max_output_tokens=4096
        )

        assert model.name == "gpt-4"
        assert model.description == "GPT-4 model"
        assert model.recommended is True
        assert model.context_window == 8192
        assert model.max_output_tokens == 4096

    def test_model_definition_optional_fields(self):
        """Test model definition with optional fields."""
        model = ModelDefinition(
            name="gpt-3.5-turbo",
            description="GPT-3.5 Turbo"
        )

        assert model.name == "gpt-3.5-turbo"
        assert model.recommended is False  # Default
        assert model.context_window is None
        assert model.max_output_tokens is None


@pytest.mark.unit
class TestProviderModels:
    """Test ProviderModels data model."""

    def test_create_provider_models(self):
        """Test creating provider models container."""
        models = ProviderModels(
            provider="openai",
            default_model="gpt-4",
            models=[
                ModelDefinition(name="gpt-4", description="GPT-4", recommended=True),
                ModelDefinition(name="gpt-3.5-turbo", description="GPT-3.5 Turbo")
            ]
        )

        assert models.provider == "openai"
        assert models.default_model == "gpt-4"
        assert len(models.models) == 2

    def test_get_default_model(self):
        """Test retrieving the default model."""
        models = ProviderModels(
            provider="openai",
            default_model="gpt-4",
            models=[
                ModelDefinition(name="gpt-4", description="GPT-4", recommended=True),
                ModelDefinition(name="gpt-3.5-turbo", description="GPT-3.5 Turbo")
            ]
        )

        default = models.get_default_model()
        assert default.name == "gpt-4"
        assert default.recommended is True

    def test_get_model_by_name(self):
        """Test retrieving model by name."""
        models = ProviderModels(
            provider="openai",
            default_model="gpt-4",
            models=[
                ModelDefinition(name="gpt-4", description="GPT-4", recommended=True),
                ModelDefinition(name="gpt-3.5-turbo", description="GPT-3.5 Turbo")
            ]
        )

        model = models.get_model("gpt-3.5-turbo")
        assert model.name == "gpt-3.5-turbo"
        assert model.recommended is False

    def test_get_model_nonexistent_returns_none(self):
        """Test retrieving nonexistent model returns None."""
        models = ProviderModels(
            provider="openai",
            default_model="gpt-4",
            models=[
                ModelDefinition(name="gpt-4", description="GPT-4")
            ]
        )

        model = models.get_model("nonexistent")
        assert model is None

    def test_list_recommended_models(self):
        """Test listing only recommended models."""
        models = ProviderModels(
            provider="openai",
            default_model="gpt-4",
            models=[
                ModelDefinition(name="gpt-4", description="GPT-4", recommended=True),
                ModelDefinition(name="gpt-4-turbo", description="GPT-4 Turbo", recommended=True),
                ModelDefinition(name="gpt-3.5-turbo", description="GPT-3.5 Turbo", recommended=False)
            ]
        )

        recommended = models.list_recommended()
        assert len(recommended) == 2
        assert all(m.recommended for m in recommended)


@pytest.mark.unit
class TestLLMModelConfig:
    """Test LLMModelConfig data model."""

    def test_create_model_config(self):
        """Test creating model configuration."""
        config = LLMModelConfig(
            version="1.0.0",
            providers={
                "openai": ProviderModels(
                    provider="openai",
                    default_model="gpt-4",
                    models=[ModelDefinition(name="gpt-4", description="GPT-4")]
                )
            }
        )

        assert config.version == "1.0.0"
        assert "openai" in config.providers

    def test_get_provider_models(self):
        """Test retrieving provider models."""
        config = LLMModelConfig(
            version="1.0.0",
            providers={
                "openai": ProviderModels(
                    provider="openai",
                    default_model="gpt-4",
                    models=[ModelDefinition(name="gpt-4", description="GPT-4")]
                ),
                "Author": ProviderModels(
                    provider="Author",
                    default_model="Author-3-5-sonnet-20241022",
                    models=[ModelDefinition(name="Author-3-5-sonnet-20241022", description="Author 3.5 Sonnet")]
                )
            }
        )

        openai = config.get_provider_models("openai")
        assert openai.provider == "openai"
        assert openai.default_model == "gpt-4"

    def test_get_provider_models_nonexistent_returns_none(self):
        """Test retrieving nonexistent provider returns None."""
        config = LLMModelConfig(
            version="1.0.0",
            providers={
                "openai": ProviderModels(
                    provider="openai",
                    default_model="gpt-4",
                    models=[ModelDefinition(name="gpt-4", description="GPT-4")]
                )
            }
        )

        provider = config.get_provider_models("nonexistent")
        assert provider is None

    def test_get_default_model_for_provider(self):
        """Test retrieving default model for a provider."""
        config = LLMModelConfig(
            version="1.0.0",
            providers={
                "openai": ProviderModels(
                    provider="openai",
                    default_model="gpt-4",
                    models=[
                        ModelDefinition(name="gpt-4", description="GPT-4", recommended=True),
                        ModelDefinition(name="gpt-3.5-turbo", description="GPT-3.5")
                    ]
                )
            }
        )

        default = config.get_default_model("openai")
        assert default == "gpt-4"

    def test_get_default_model_nonexistent_provider_returns_none(self):
        """Test retrieving default model for nonexistent provider."""
        config = LLMModelConfig(version="1.0.0", providers={})

        default = config.get_default_model("nonexistent")
        assert default is None


@pytest.mark.unit
class TestYAMLModelLoader:
    """Test YAML model loader."""

    def test_load_from_yaml_file(self):
        """Test loading model config from YAML file."""
        # Create temporary YAML file
        yaml_content = """
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4
    models:
      - name: gpt-4
        description: GPT-4 model
        recommended: true
        context_window: 8192
        max_output_tokens: 4096
      - name: gpt-3.5-turbo
        description: GPT-3.5 Turbo
        recommended: false
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            loader = YAMLModelLoader(config_path=temp_path)
            config = loader.load()

            assert config.version == "1.0.0"
            assert "openai" in config.providers

            openai = config.providers["openai"]
            assert openai.default_model == "gpt-4"
            assert len(openai.models) == 2
        finally:
            Path(temp_path).unlink()

    def test_load_with_missing_file_uses_defaults(self):
        """Test that missing file falls back to defaults."""
        loader = YAMLModelLoader(config_path="/nonexistent/path.yaml")
        config = loader.load()

        # Should have default configuration
        assert config.version == "1.0.0"
        assert "openai" in config.providers
        assert "Author" in config.providers

    def test_load_with_invalid_yaml_uses_defaults(self):
        """Test that invalid YAML falls back to defaults."""
        # Create temporary file with invalid YAML
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("invalid: yaml: content: {\n")
            temp_path = f.name

        try:
            loader = YAMLModelLoader(config_path=temp_path)
            config = loader.load()

            # Should fall back to defaults
            assert config.version == "1.0.0"
            assert "openai" in config.providers
        finally:
            Path(temp_path).unlink()

    def test_defaults_contain_all_supported_providers(self):
        """Test that defaults include OpenAI and Author."""
        loader = YAMLModelLoader(config_path=None)
        config = loader._load_defaults()

        assert "openai" in config.providers
        assert "Author" in config.providers

        # Check OpenAI defaults
        openai = config.providers["openai"]
        assert openai.default_model in ["gpt-4", "gpt-4-turbo", "gpt-4o"]
        assert len(openai.models) > 0

        # Check Author defaults
        Author = config.providers["Author"]
        assert "Author" in Author.default_model.lower()
        assert len(Author.models) > 0

    def test_defaults_have_recommended_models(self):
        """Test that defaults mark recommended models."""
        loader = YAMLModelLoader(config_path=None)
        config = loader._load_defaults()

        # OpenAI should have at least one recommended model
        openai = config.providers["openai"]
        recommended_openai = [m for m in openai.models if m.recommended]
        assert len(recommended_openai) > 0

        # Author should have at least one recommended model
        Author = config.providers["Author"]
        recommended_Author = [m for m in Author.models if m.recommended]
        assert len(recommended_Author) > 0

    def test_load_preserves_comments_in_yaml(self):
        """Test that YAML structure supports comments for documentation."""
        yaml_content = """
# LLM Model Configuration
version: "1.0.0"

providers:
  # OpenAI GPT models
  openai:
    provider: openai
    default_model: gpt-4  # Recommended default
    models:
      - name: gpt-4
        description: GPT-4
        recommended: true
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            loader = YAMLModelLoader(config_path=temp_path)
            config = loader.load()

            # Should successfully load despite comments
            assert config.version == "1.0.0"
            assert "openai" in config.providers
        finally:
            Path(temp_path).unlink()

    def test_load_from_environment_variable(self, monkeypatch):
        """Test that loader respects LLM_MODEL_CONFIG_PATH environment variable."""
        # Create temporary YAML file
        yaml_content = """
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4-turbo
    models:
      - name: gpt-4-turbo
        description: GPT-4 Turbo from env
        recommended: true
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            # Set environment variable
            monkeypatch.setenv('LLM_MODEL_CONFIG_PATH', temp_path)

            # Create loader WITHOUT config_path - should use env var
            loader = YAMLModelLoader(config_path=None)
            config = loader.load()

            # Should load from env var path
            assert config.version == "1.0.0"
            openai = config.providers["openai"]
            assert openai.default_model == "gpt-4-turbo"
            assert openai.models[0].description == "GPT-4 Turbo from env"
        finally:
            Path(temp_path).unlink()

    def test_environment_variable_fallback_to_defaults(self, monkeypatch):
        """Test that invalid env var path falls back to defaults."""
        # Set env var to nonexistent path
        monkeypatch.setenv('LLM_MODEL_CONFIG_PATH', '/nonexistent/env/path.yaml')

        # Create loader without config_path - should use env var, then fallback
        loader = YAMLModelLoader(config_path=None)
        config = loader.load()

        # Should fall back to defaults
        assert config.version == "1.0.0"
        assert "openai" in config.providers
        assert "Author" in config.providers

    def test_explicit_config_path_overrides_environment(self, monkeypatch):
        """Test that explicit config_path takes precedence over env var."""
        # Create two temporary YAML files
        yaml_content_env = """
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-3.5-turbo
    models:
      - name: gpt-3.5-turbo
        description: From env var
        recommended: false
"""

        yaml_content_explicit = """
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        description: From explicit path
        recommended: true
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f_env:
            f_env.write(yaml_content_env)
            env_path = f_env.name

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f_explicit:
            f_explicit.write(yaml_content_explicit)
            explicit_path = f_explicit.name

        try:
            # Set environment variable
            monkeypatch.setenv('LLM_MODEL_CONFIG_PATH', env_path)

            # Create loader WITH explicit config_path - should use explicit, not env
            loader = YAMLModelLoader(config_path=explicit_path)
            config = loader.load()

            # Should load from explicit path, NOT env var
            openai = config.providers["openai"]
            assert openai.default_model == "gpt-4o"
            assert openai.models[0].description == "From explicit path"
        finally:
            Path(env_path).unlink()
            Path(explicit_path).unlink()

    def test_no_config_and_no_env_uses_default_path(self):
        """Test that no config_path and no env var tries default location."""
        # Don't set env var, don't provide config_path
        loader = YAMLModelLoader(config_path=None)

        # Should try DEFAULT_CONFIG_PATH, then fall back to defaults
        config = loader.load()

        # Should use defaults (since default path likely doesn't exist in tests)
        assert config.version == "1.0.0"
        assert "openai" in config.providers
        assert "Author" in config.providers
