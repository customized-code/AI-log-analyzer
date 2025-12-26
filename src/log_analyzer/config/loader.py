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

"""Configuration loader with precedence system."""

import os
import yaml
from pathlib import Path
from typing import Optional, Dict, Any
from dotenv import load_dotenv
from .settings import Settings, LLMSettings, AnalysisSettings, LogSourceSettings, OutputSettings, PromptSettings
from .prompts import PromptConfig, YAMLPromptLoader
from .llm_models import LLMModelConfig, YAMLModelLoader


class ConfigLoader:
    """
    Configuration loader with precedence system.

    Precedence order (highest to lowest):
    1. CLI flags (passed as cli_overrides)
    2. Config file (YAML)
    3. Environment variables (.env)
    4. Built-in defaults
    """

    def __init__(self):
        """Initialize config loader and load environment variables."""
        load_dotenv()

    def load(
        self,
        config_file: Optional[str] = None,
        cli_overrides: Optional[Dict[str, Any]] = None
    ) -> Settings:
        """
        Load configuration with precedence rules.

        Args:
            config_file: Optional path to YAML config file
            cli_overrides: Optional dictionary of CLI override values

        Returns:
            Settings object with merged configuration

        Precedence: CLI > config_file > environment > defaults
        """
        # Start with environment variables
        config = self._load_from_env()

        # Merge config file if provided
        if config_file:
            file_config = self._load_from_file(config_file)
            config = self._merge_configs(config, file_config)

        # Apply CLI overrides
        if cli_overrides:
            config = self._apply_overrides(config, cli_overrides)

        # Create and validate Settings object
        return self._create_settings_from_dict(config)

    def _load_from_env(self) -> Dict[str, Any]:
        """
        Load configuration from environment variables.

        Returns:
            Dictionary with configuration from environment
        """
        return {
            'llm': {
                'provider': os.getenv('LLM_PROVIDER', 'openai'),
                'api_key': os.getenv('OPENAI_API_KEY', ''),
                'model': os.getenv('OPENAI_MODEL', 'gpt-4'),
                'temperature': float(os.getenv('OPENAI_TEMPERATURE', '0.0')),
                'max_tokens': int(os.getenv('OPENAI_MAX_TOKENS', '4000')),
                'timeout': int(os.getenv('OPENAI_TIMEOUT', '60')),
            },
            'analysis': {
                'hypothesis_count': int(os.getenv('HYPOTHESIS_COUNT', '3')),
                'confidence_threshold': float(os.getenv('CONFIDENCE_THRESHOLD', '0.5')),
                'max_log_lines': int(os.getenv('MAX_LOG_LINES', '10000')),
                'include_timestamps': os.getenv('INCLUDE_TIMESTAMPS', 'true').lower() == 'true',
            },
            'logs': {
                'sources': [],  # Sources are typically provided via CLI or config file
                'ssh_key_path': os.getenv('SSH_KEY_PATH'),
                'ssh_timeout': int(os.getenv('SSH_TIMEOUT', '30')),
            },
            'output': {
                'format': os.getenv('OUTPUT_FORMAT', 'text'),
                'output_file': os.getenv('OUTPUT_FILE'),
                'use_color': os.getenv('USE_COLOR', 'true').lower() == 'true',
                'verbose': os.getenv('VERBOSE', 'false').lower() == 'true',
            },
            'prompts': {
                'config_path': os.getenv('PROMPT_CONFIG_PATH'),
                'use_custom_prompts': os.getenv('USE_CUSTOM_PROMPTS', 'true').lower() == 'true',
            }
        }

    def _load_from_file(self, file_path: str) -> Dict[str, Any]:
        """
        Load configuration from YAML file.

        Args:
            file_path: Path to YAML configuration file

        Returns:
            Dictionary with configuration from file
        """
        with open(file_path, 'r') as f:
            config = yaml.safe_load(f)
            return config if config else {}

    def _merge_configs(self, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """
        Deep merge two configuration dictionaries.

        Args:
            base: Base configuration dictionary
            override: Override configuration dictionary

        Returns:
            Merged configuration dictionary
        """
        result = base.copy()

        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                # Recursively merge nested dictionaries
                result[key] = self._merge_configs(result[key], value)
            else:
                # Override value
                result[key] = value

        return result

    def _apply_overrides(self, config: Dict[str, Any], overrides: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply dot-notation CLI overrides to configuration.

        Args:
            config: Base configuration dictionary
            overrides: Dictionary with dot-notation keys (e.g., 'llm.model')

        Returns:
            Configuration with overrides applied

        Example:
            overrides = {'llm.model': 'gpt-4', 'output.format': 'json'}
        """
        result = config.copy()

        for key, value in overrides.items():
            keys = key.split('.')
            current = result

            # Navigate to the correct nested dictionary
            for k in keys[:-1]:
                if k not in current:
                    current[k] = {}
                current = current[k]

            # Set the final value
            current[keys[-1]] = value

        return result

    def _create_settings_from_dict(self, config: Dict[str, Any]) -> Settings:
        """
        Create Settings object from configuration dictionary.

        Args:
            config: Configuration dictionary

        Returns:
            Validated Settings object
        """
        return Settings(**config)

    def load_prompts(
        self,
        config_path: Optional[str] = None,
        use_custom: bool = True
    ) -> PromptConfig:
        """
        Load prompt configuration.

        Args:
            config_path: Optional path to prompts.yaml file
            use_custom: Whether to use custom prompts if available

        Returns:
            PromptConfig instance with loaded prompts

        Precedence:
        1. Explicit config_path parameter
        2. PROMPT_CONFIG_PATH environment variable
        3. Default config/prompts.yaml location
        4. Hardcoded defaults
        """
        if not use_custom:
            # Force defaults
            loader = YAMLPromptLoader(config_path=None)
            return loader._load_defaults()

        # Determine which config path to use
        prompt_path = config_path or os.getenv('PROMPT_CONFIG_PATH', 'config/prompts.yaml')

        loader = YAMLPromptLoader(config_path=prompt_path)
        return loader.load()

    def load_models(
        self,
        config_path: Optional[str] = None,
        use_custom: bool = True
    ) -> LLMModelConfig:
        """
        Load LLM model configuration.

        Args:
            config_path: Optional path to llm_models.yaml file
            use_custom: Whether to use custom model config if available

        Returns:
            LLMModelConfig instance with loaded model definitions

        Precedence:
        1. Explicit config_path parameter
        2. LLM_MODEL_CONFIG_PATH environment variable
        3. Default config/llm_models.yaml location
        4. Hardcoded defaults
        """
        if not use_custom:
            # Force defaults
            loader = YAMLModelLoader(config_path=None)
            return loader._load_defaults()

        # Determine which config path to use
        model_path = config_path or os.getenv('LLM_MODEL_CONFIG_PATH', 'config/llm_models.yaml')

        loader = YAMLModelLoader(config_path=model_path)
        return loader.load()
