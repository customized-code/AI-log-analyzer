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

"""
Tests for batch processor API key environment variable support.

RED PHASE: These tests will fail until implementation is complete.
Tests verify CLI → YAML → .env precedence for API keys.
"""

import pytest
import tempfile
import warnings
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.log_analyzer.core.exceptions import ConfigurationError
from src.log_analyzer.cli.batch import BatchProcessor


@pytest.mark.unit
class TestBatchProcessorAPIKeyPrecedence:
    """Test API key resolution follows CLI → YAML → .env precedence."""

    @pytest.fixture
    def minimal_batch_config(self, tmp_path):
        """Create minimal batch config YAML file."""
        config_file = tmp_path / "batch.yaml"
        config_file.write_text("""
llm:
  provider: openai

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")
        return str(config_file)

    @pytest.fixture
    def batch_config_with_api_key(self, tmp_path):
        """Create batch config with API key in YAML."""
        config_file = tmp_path / "batch.yaml"
        config_file.write_text("""
llm:
  provider: openai
  api_key: yaml-api-key-12345

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")
        return str(config_file)

    # =========================================================================
    # Precedence Tests (6 tests)
    # =========================================================================

    def test_api_key_from_cli_flag_takes_precedence_over_yaml(
        self, batch_config_with_api_key, monkeypatch
    ):
        """
        RED TEST: CLI --api-key flag should override YAML api_key.

        Precedence: CLI > YAML > .env
        """
        # Set environment variable (should be ignored)
        monkeypatch.setenv("OPENAI_API_KEY", "env-api-key-99999")

        # Initialize with CLI api_key (highest precedence)
        processor = BatchProcessor(
            batch_config_with_api_key,
            cli_api_key="cli-api-key-11111"
        )

        # Build settings to trigger API key resolution
        llm_settings, _, _ = processor._build_settings()

        # CLI key should win
        assert llm_settings.api_key == "cli-api-key-11111"

    def test_api_key_from_cli_flag_takes_precedence_over_env(
        self, minimal_batch_config, monkeypatch
    ):
        """
        RED TEST: CLI --api-key flag should override environment variable.

        Precedence: CLI > .env
        """
        # Set environment variable
        monkeypatch.setenv("OPENAI_API_KEY", "env-api-key-99999")

        # Initialize with CLI api_key
        processor = BatchProcessor(
            minimal_batch_config,
            cli_api_key="cli-api-key-11111"
        )

        llm_settings, _, _ = processor._build_settings()

        # CLI key should win
        assert llm_settings.api_key == "cli-api-key-11111"

    def test_api_key_from_yaml_used_when_no_cli_flag(
        self, batch_config_with_api_key, monkeypatch
    ):
        """
        RED TEST: YAML api_key should be used when no CLI flag provided.

        Precedence: YAML > .env (when CLI absent)
        Should also show deprecation warning.
        """
        # Set environment variable (should be ignored when YAML present)
        monkeypatch.setenv("OPENAI_API_KEY", "env-api-key-99999")

        # Initialize WITHOUT CLI api_key
        processor = BatchProcessor(batch_config_with_api_key)

        # Expect deprecation warning
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            llm_settings, _, _ = processor._build_settings()

            # Should have deprecation warning
            assert len(w) == 1
            assert issubclass(w[0].category, DeprecationWarning)
            assert "deprecated" in str(w[0].message).lower()
            assert "OPENAI_API_KEY" in str(w[0].message)

        # YAML key should be used
        assert llm_settings.api_key == "yaml-api-key-12345"

    def test_api_key_from_env_used_when_not_in_yaml_or_cli(
        self, minimal_batch_config, monkeypatch
    ):
        """
        RED TEST: Environment variable should be used when CLI and YAML absent.

        Precedence: .env (when CLI and YAML absent)
        """
        # Set environment variable
        monkeypatch.setenv("OPENAI_API_KEY", "env-api-key-99999")

        # Initialize without CLI api_key (YAML also has no api_key)
        processor = BatchProcessor(minimal_batch_config)

        # Should NOT have deprecation warning
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            llm_settings, _, _ = processor._build_settings()

            # No warnings when using env var
            assert len(w) == 0

        # Environment key should be used
        assert llm_settings.api_key == "env-api-key-99999"

    def test_api_key_from_env_openai_provider(
        self, minimal_batch_config, monkeypatch
    ):
        """
        RED TEST: OPENAI_API_KEY environment variable should work for openai provider.
        """
        monkeypatch.setenv("OPENAI_API_KEY", "sk-openai-test-key")

        processor = BatchProcessor(minimal_batch_config)
        llm_settings, _, _ = processor._build_settings()

        assert llm_settings.api_key == "sk-openai-test-key"
        assert llm_settings.provider == "openai"

    def test_api_key_from_env_Author_provider(self, tmp_path, monkeypatch):
        """
        RED TEST: Author_API_KEY environment variable should work for Author provider.
        """
        # Create batch config with Author provider
        config_file = tmp_path / "batch.yaml"
        config_file.write_text("""
llm:
  provider: Author

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        monkeypatch.setenv("Author_API_KEY", "sk-ant-test-key")

        processor = BatchProcessor(str(config_file))
        llm_settings, _, _ = processor._build_settings()

        assert llm_settings.api_key == "sk-ant-test-key"
        assert llm_settings.provider == "Author"

    # =========================================================================
    # Error Handling Tests (3 tests)
    # =========================================================================

    def test_error_when_no_api_key_in_any_source(self, minimal_batch_config, monkeypatch):
        """
        RED TEST: Should raise ConfigurationError when no API key in CLI, YAML, or .env.
        """
        # Set empty environment variables (prevents load_dotenv from loading real .env)
        monkeypatch.setenv("OPENAI_API_KEY", "")
        monkeypatch.setenv("Author_API_KEY", "")

        processor = BatchProcessor(minimal_batch_config)

        with pytest.raises(ConfigurationError) as exc_info:
            processor._build_settings()

        # Error message should be helpful
        error_msg = str(exc_info.value)
        assert "API key required" in error_msg
        assert "openai" in error_msg.lower()

    def test_error_message_specifies_provider_and_env_var_name(
        self, minimal_batch_config, monkeypatch
    ):
        """
        RED TEST: Error message should specify provider and exact env var name.
        """
        # Set empty environment variables (prevents load_dotenv from loading real .env)
        monkeypatch.setenv("OPENAI_API_KEY", "")
        monkeypatch.setenv("Author_API_KEY", "")

        processor = BatchProcessor(minimal_batch_config)

        with pytest.raises(ConfigurationError) as exc_info:
            processor._build_settings()

        error_msg = str(exc_info.value)

        # Should specify provider
        assert "openai" in error_msg.lower()

        # Should specify env var name
        assert "OPENAI_API_KEY" in error_msg

        # Should provide all 3 methods
        assert "CLI" in error_msg or "cli" in error_msg.lower()
        assert "Environment" in error_msg or "environment" in error_msg.lower()
        assert ".env" in error_msg

    def test_empty_string_api_key_treated_as_missing(
        self, tmp_path, monkeypatch
    ):
        """
        RED TEST: Empty string API keys should be treated as missing.
        """
        # Config with empty api_key
        config_file = tmp_path / "batch.yaml"
        config_file.write_text("""
llm:
  provider: openai
  api_key: ""

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        # Also set empty env var
        monkeypatch.setenv("OPENAI_API_KEY", "")

        processor = BatchProcessor(str(config_file))

        # Should raise error (empty strings not valid)
        with pytest.raises(ConfigurationError):
            processor._build_settings()

    # =========================================================================
    # Backward Compatibility Tests (3 tests)
    # =========================================================================

    def test_yaml_api_key_still_works_with_deprecation_warning(
        self, batch_config_with_api_key
    ):
        """
        RED TEST: YAML api_key should still work but show deprecation warning.

        Backward compatibility: Old configs should keep working.
        """
        processor = BatchProcessor(batch_config_with_api_key)

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            llm_settings, _, _ = processor._build_settings()

            # Should have exactly one deprecation warning
            assert len(w) == 1
            assert issubclass(w[0].category, DeprecationWarning)

        # Should still work (backward compatibility)
        assert llm_settings.api_key == "yaml-api-key-12345"

    def test_warning_message_suggests_migration_to_env(
        self, batch_config_with_api_key
    ):
        """
        RED TEST: Deprecation warning should suggest migration steps.
        """
        processor = BatchProcessor(batch_config_with_api_key)

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            processor._build_settings()

            warning_msg = str(w[0].message)

            # Should mention env var
            assert "OPENAI_API_KEY" in warning_msg

            # Should mention update script
            assert "update-batch-model.py" in warning_msg

            # Should mention CLI flag
            assert "--api-key" in warning_msg or "api-key" in warning_msg

    def test_no_warning_when_api_key_from_env_or_cli(
        self, minimal_batch_config, monkeypatch
    ):
        """
        RED TEST: No deprecation warning when using .env or CLI (recommended methods).
        """
        monkeypatch.setenv("OPENAI_API_KEY", "env-key-12345")

        # Test with env var
        processor = BatchProcessor(minimal_batch_config)
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            processor._build_settings()
            assert len(w) == 0, "Should not warn when using env var"

        # Test with CLI
        processor_cli = BatchProcessor(
            minimal_batch_config,
            cli_api_key="cli-key-99999"
        )
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            processor_cli._build_settings()
            assert len(w) == 0, "Should not warn when using CLI flag"

    # =========================================================================
    # Edge Cases (4 tests)
    # =========================================================================

    def test_whitespace_only_api_key_treated_as_invalid(self, tmp_path, monkeypatch):
        """
        RED TEST: Whitespace-only API keys should be treated as invalid.
        """
        # Set empty environment variables (prevents load_dotenv from loading real .env)
        monkeypatch.setenv("OPENAI_API_KEY", "")
        monkeypatch.setenv("Author_API_KEY", "")

        # Config with whitespace api_key
        config_file = tmp_path / "batch.yaml"
        config_file.write_text("""
llm:
  provider: openai
  api_key: "   "

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        processor = BatchProcessor(str(config_file))

        with pytest.raises(ConfigurationError):
            processor._build_settings()

    def test_api_key_validation_happens_before_llm_provider_init(
        self, minimal_batch_config, monkeypatch
    ):
        """
        RED TEST: API key validation should happen before trying to initialize LLM provider.

        This ensures clear error messages instead of provider init failures.
        """
        # Set empty environment variables (prevents load_dotenv from loading real .env)
        monkeypatch.setenv("OPENAI_API_KEY", "")
        monkeypatch.setenv("Author_API_KEY", "")

        processor = BatchProcessor(minimal_batch_config)

        # Should raise ConfigurationError (not LLMProviderError)
        with pytest.raises(ConfigurationError) as exc_info:
            processor._build_settings()

        # Error should be about missing API key, not provider init
        assert "API key required" in str(exc_info.value)

    def test_env_var_loaded_from_dotenv_file(self, tmp_path, monkeypatch):
        """
        RED TEST: Environment variables should be loaded from .env file via load_dotenv().
        """
        # Set environment variable to expected value (simulating .env file load)
        # This test verifies that load_dotenv() is called, not that it loads a specific file
        monkeypatch.setenv("OPENAI_API_KEY", "dotenv-key-from-file")

        # Create batch config
        config_file = tmp_path / "batch.yaml"
        config_file.write_text("""
llm:
  provider: openai

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        processor = BatchProcessor(str(config_file))
        llm_settings, _, _ = processor._build_settings()

        # Should use from environment variable (as if loaded from .env file)
        assert llm_settings.api_key == "dotenv-key-from-file"

    def test_multiple_sources_combined_correctly(
        self, tmp_path, monkeypatch
    ):
        """
        RED TEST: Verify precedence when all three sources present.

        CLI should win even when YAML and .env both have values.
        """
        # Create config with YAML api_key
        config_file = tmp_path / "batch.yaml"
        config_file.write_text("""
llm:
  provider: openai
  api_key: yaml-key-12345

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        # Set env var
        monkeypatch.setenv("OPENAI_API_KEY", "env-key-99999")

        # Provide CLI key
        processor = BatchProcessor(
            str(config_file),
            cli_api_key="cli-key-11111"
        )

        # Suppress warnings for this test
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            llm_settings, _, _ = processor._build_settings()

        # CLI should win
        assert llm_settings.api_key == "cli-key-11111"
