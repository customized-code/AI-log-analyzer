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

import pytest
import yaml
import tempfile
from pathlib import Path
from src.log_analyzer.config.loader import ConfigLoader
from src.log_analyzer.config.settings import Settings


@pytest.mark.unit
class TestConfigLoader:
    """Test configuration loading with precedence"""

    def test_load_from_env(self, monkeypatch):
        """Test loading configuration from environment variables"""
        monkeypatch.setenv("OPENAI_API_KEY", "test-key-from-env")
        monkeypatch.setenv("OPENAI_MODEL", "gpt-4")
        monkeypatch.setenv("LLM_PROVIDER", "openai")
        monkeypatch.setenv("HYPOTHESIS_COUNT", "5")

        loader = ConfigLoader()
        settings = loader.load()

        assert settings.llm.provider == "openai"
        assert settings.llm.api_key == "test-key-from-env"
        assert settings.llm.model == "gpt-4"
        assert settings.analysis.hypothesis_count == 5

    def test_load_from_yaml(self, tmp_path):
        """Test loading configuration from YAML file"""
        config_file = tmp_path / "config.yaml"
        config_data = {
            'llm': {
                'provider': 'Author',
                'api_key': 'sk-ant-test',
                'model': 'Author-3-5-sonnet-20241022',
                'temperature': 0.0
            },
            'analysis': {
                'hypothesis_count': 5,
                'confidence_threshold': 0.6
            },
            'output': {
                'format': 'json',
                'use_color': False
            }
        }
        config_file.write_text(yaml.dump(config_data))

        loader = ConfigLoader()
        settings = loader.load(config_file=str(config_file))

        assert settings.llm.provider == "Author"
        assert settings.llm.api_key == "sk-ant-test"
        assert settings.analysis.hypothesis_count == 5
        assert settings.output.format == "json"

    def test_config_file_overrides_env(self, tmp_path, monkeypatch):
        """Test that config file overrides environment variables"""
        # Set env var
        monkeypatch.setenv("OPENAI_API_KEY", "env-key")
        monkeypatch.setenv("OPENAI_MODEL", "gpt-3.5-turbo")

        # Create config file with different value
        config_file = tmp_path / "config.yaml"
        config_data = {
            'llm': {
                'provider': 'openai',
                'api_key': 'file-key',
                'model': 'gpt-4'
            }
        }
        config_file.write_text(yaml.dump(config_data))

        loader = ConfigLoader()
        settings = loader.load(config_file=str(config_file))

        # Config file should override env
        assert settings.llm.api_key == "file-key"
        assert settings.llm.model == "gpt-4"

    def test_cli_overrides_config_file(self, tmp_path):
        """Test that CLI overrides take precedence over config file"""
        # Create config file
        config_file = tmp_path / "config.yaml"
        config_data = {
            'llm': {
                'provider': 'openai',
                'api_key': 'file-key',
                'model': 'gpt-4'
            }
        }
        config_file.write_text(yaml.dump(config_data))

        # CLI overrides
        cli_overrides = {
            'llm.model': 'gpt-4-turbo',
            'llm.temperature': 0.5
        }

        loader = ConfigLoader()
        settings = loader.load(
            config_file=str(config_file),
            cli_overrides=cli_overrides
        )

        # CLI should override config file
        assert settings.llm.model == "gpt-4-turbo"
        assert settings.llm.temperature == 0.5
        # But file values should still be there
        assert settings.llm.api_key == "file-key"

    def test_full_precedence_chain(self, tmp_path, monkeypatch):
        """Test full precedence: CLI > file > env > defaults"""
        # Set environment variables
        monkeypatch.setenv("OPENAI_API_KEY", "env-key")
        monkeypatch.setenv("OPENAI_MODEL", "gpt-3.5-turbo")
        monkeypatch.setenv("HYPOTHESIS_COUNT", "3")

        # Create config file
        config_file = tmp_path / "config.yaml"
        config_data = {
            'llm': {
                'provider': 'openai',
                'api_key': 'env-key',  # Use env key
                'model': 'gpt-4'  # Override env model
            },
            'analysis': {
                'hypothesis_count': 5  # Override env count
            }
        }
        config_file.write_text(yaml.dump(config_data))

        # CLI overrides
        cli_overrides = {
            'llm.model': 'gpt-4-turbo',  # Override file
            'output.format': 'json'  # Add new value
        }

        loader = ConfigLoader()
        settings = loader.load(
            config_file=str(config_file),
            cli_overrides=cli_overrides
        )

        # Check precedence
        assert settings.llm.api_key == "env-key"  # From env (used in file)
        assert settings.llm.model == "gpt-4-turbo"  # CLI override
        assert settings.analysis.hypothesis_count == 5  # From file
        assert settings.output.format == "json"  # From CLI
        assert settings.output.use_color is True  # Default

    def test_load_with_missing_required_field(self):
        """Test that missing required field raises error"""
        loader = ConfigLoader()

        # Missing API key should fail validation
        with pytest.raises(Exception):  # Will be ValidationError from pydantic
            # This should fail because api_key is required in LLMSettings
            loader._create_settings_from_dict({'llm': {'provider': 'openai'}})

    def test_nested_cli_overrides(self):
        """Test deeply nested CLI override paths"""
        cli_overrides = {
            'analysis.hypothesis_count': 7,
            'analysis.confidence_threshold': 0.8,
            'output.format': 'csv',
            'output.verbose': True
        }

        loader = ConfigLoader()

        # Apply overrides to a base config
        config = {
            'llm': {
                'provider': 'openai',
                'api_key': 'test-key'
            }
        }

        result = loader._apply_overrides(config, cli_overrides)

        assert result['analysis']['hypothesis_count'] == 7
        assert result['analysis']['confidence_threshold'] == 0.8
        assert result['output']['format'] == 'csv'
        assert result['output']['verbose'] is True

    def test_merge_configs_deep_merge(self):
        """Test deep merging of configuration dictionaries"""
        loader = ConfigLoader()

        base = {
            'llm': {
                'provider': 'openai',
                'api_key': 'base-key',
                'model': 'gpt-3.5-turbo'
            },
            'analysis': {
                'hypothesis_count': 3
            }
        }

        override = {
            'llm': {
                'model': 'gpt-4',
                'temperature': 0.5
            },
            'output': {
                'format': 'json'
            }
        }

        result = loader._merge_configs(base, override)

        # Should merge deeply
        assert result['llm']['provider'] == 'openai'  # From base
        assert result['llm']['api_key'] == 'base-key'  # From base
        assert result['llm']['model'] == 'gpt-4'  # Overridden
        assert result['llm']['temperature'] == 0.5  # Added
        assert result['analysis']['hypothesis_count'] == 3  # From base
        assert result['output']['format'] == 'json'  # Added

    def test_load_defaults_when_no_config(self, monkeypatch):
        """Test that defaults are used when no config provided"""
        # Clear ALL relevant env vars BEFORE ConfigLoader.__init__ runs
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        monkeypatch.delenv("LLM_PROVIDER", raising=False)
        monkeypatch.delenv("OPENAI_MODEL", raising=False)

        # Mock load_dotenv in the loader module to prevent .env file from loading
        from unittest.mock import patch
        with patch('src.log_analyzer.config.loader.load_dotenv'):
            # Set only required field without model
            monkeypatch.setenv("OPENAI_API_KEY", "test-key")

            loader = ConfigLoader()
            settings = loader.load()

            # Should have defaults from _load_from_env fallback
            assert settings.llm.model == "gpt-4"  # Hardcoded default in loader.py line 85
            assert settings.llm.temperature == 0.0
            assert settings.analysis.hypothesis_count == 3
            assert settings.output.format == "text"

    def test_load_model_config_from_file(self, tmp_path):
        """Test loading model configuration from YAML file"""
        # Create model config file
        model_config_file = tmp_path / "models.yaml"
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
                        }
                    ]
                }
            }
        }
        model_config_file.write_text(yaml.dump(model_config_data))

        loader = ConfigLoader()
        model_config = loader.load_models(config_path=str(model_config_file))

        assert model_config.version == "1.0.0"
        assert "openai" in model_config.providers
        assert model_config.providers["openai"].default_model == "gpt-4-turbo"

    def test_load_model_config_missing_file_uses_defaults(self):
        """Test that missing model config falls back to defaults"""
        loader = ConfigLoader()
        model_config = loader.load_models(config_path="/nonexistent/path.yaml")

        # Should have default configuration
        assert model_config.version == "1.0.0"
        assert "openai" in model_config.providers
        assert "Author" in model_config.providers

    def test_load_model_config_with_use_custom_false(self):
        """Test that use_custom=False forces defaults"""
        loader = ConfigLoader()
        model_config = loader.load_models(use_custom=False)

        # Should use defaults regardless of file existence
        assert model_config.version == "1.0.0"
        assert "openai" in model_config.providers
        assert "Author" in model_config.providers
