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

"""Tests for BatchProcessor integration with LLM model configuration."""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch


@pytest.mark.unit
class TestBatchProcessorLLMModelConfig:
    """Test BatchProcessor integration with llm_models.yaml configuration."""

    def test_batch_processor_uses_default_model_from_llm_models_yaml(self, tmp_path):
        """
        BatchProcessor should use default model from llm_models.yaml when model not specified.

        RED TEST: This test will fail because BatchProcessor doesn't yet integrate YAMLModelLoader.
        """
        from src.log_analyzer.cli.batch import BatchProcessor

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text("2025-01-15 10:00:00 ERROR Test error\n")

        # Create minimal batch config WITHOUT model specification
        # Provider is specified, but model should come from llm_models.yaml
        config_file = tmp_path / "config.yaml"
        config_file.write_text(f"""
llm:
  provider: openai
  api_key: test-key
  # NO model specified - should use default from llm_models.yaml

logs:
  sources:
    - name: test-logs
      path: {str(log_file)}

analysis:
  hypothesis_count: 3

output:
  format: text
""")

        # Mock LLM provider factory to capture the model being used
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create') as mock_create:
            mock_llm = Mock()
            mock_llm.health_check.return_value = True
            mock_llm.analyze_logs.return_value = "Test analysis"
            mock_llm.generate_hypotheses.return_value = []
            mock_create.return_value = mock_llm

            # Process batch
            processor = BatchProcessor(str(config_file))
            processor.process()

            # Verify that LLMProviderFactory was called with default model from llm_models.yaml
            # Default for OpenAI is 'gpt-4o' according to llm_models.yaml
            mock_create.assert_called_once()
            llm_settings = mock_create.call_args[0][0]
            assert llm_settings.model == "gpt-4o", f"Expected default model 'gpt-4o', got '{llm_settings.model}'"

    def test_batch_processor_explicit_model_overrides_default(self, tmp_path):
        """
        BatchProcessor should use explicit model when specified, overriding llm_models.yaml default.
        """
        from src.log_analyzer.cli.batch import BatchProcessor

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text("2025-01-15 10:00:00 ERROR Test error\n")

        # Create batch config WITH explicit model
        config_file = tmp_path / "config.yaml"
        config_file.write_text(f"""
llm:
  provider: openai
  api_key: test-key
  model: gpt-4-turbo  # Explicit model override

logs:
  sources:
    - name: test-logs
      path: {str(log_file)}

analysis:
  hypothesis_count: 3

output:
  format: text
""")

        # Mock LLM provider
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create') as mock_create:
            mock_llm = Mock()
            mock_llm.health_check.return_value = True
            mock_llm.analyze_logs.return_value = "Test analysis"
            mock_llm.generate_hypotheses.return_value = []
            mock_create.return_value = mock_llm

            # Process batch
            processor = BatchProcessor(str(config_file))
            processor.process()

            # Verify explicit model is used
            mock_create.assert_called_once()
            llm_settings = mock_create.call_args[0][0]
            assert llm_settings.model == "gpt-4-turbo"

    def test_batch_processor_Author_uses_default_model(self, tmp_path):
        """
        BatchProcessor should use Author default model from llm_models.yaml.
        """
        from src.log_analyzer.cli.batch import BatchProcessor

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text("2025-01-15 10:00:00 ERROR Test error\n")

        # Create batch config for Author WITHOUT model
        config_file = tmp_path / "config.yaml"
        config_file.write_text(f"""
llm:
  provider: Author
  api_key: test-key
  # NO model specified

logs:
  sources:
    - name: test-logs
      path: {str(log_file)}

output:
  format: text
""")

        # Mock LLM provider
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create') as mock_create:
            mock_llm = Mock()
            mock_llm.health_check.return_value = True
            mock_llm.analyze_logs.return_value = "Test analysis"
            mock_llm.generate_hypotheses.return_value = []
            mock_create.return_value = mock_llm

            # Process batch
            processor = BatchProcessor(str(config_file))
            processor.process()

            # Verify Author default model is used (Author-3-5-sonnet-20241022)
            mock_create.assert_called_once()
            llm_settings = mock_create.call_args[0][0]
            assert llm_settings.model == "Author-3-5-sonnet-20241022"

    def test_batch_processor_with_custom_model_config_path(self, tmp_path):
        """
        BatchProcessor should support custom llm_models.yaml path via environment variable.
        """
        from src.log_analyzer.cli.batch import BatchProcessor

        # Create custom llm_models.yaml
        custom_models_file = tmp_path / "custom_models.yaml"
        custom_models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-3.5-turbo  # Custom default
    models:
      - name: gpt-3.5-turbo
        description: Custom default model
        recommended: true
""")

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text("2025-01-15 10:00:00 ERROR Test error\n")

        # Create batch config WITHOUT model
        config_file = tmp_path / "config.yaml"
        config_file.write_text(f"""
llm:
  provider: openai
  api_key: test-key

logs:
  sources:
    - name: test-logs
      path: {str(log_file)}

output:
  format: text
""")

        # Mock LLM provider
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create') as mock_create:
            mock_llm = Mock()
            mock_llm.health_check.return_value = True
            mock_llm.analyze_logs.return_value = "Test analysis"
            mock_llm.generate_hypotheses.return_value = []
            mock_create.return_value = mock_llm

            # Set custom model config path via environment
            import os
            original_env = os.environ.get('LLM_MODEL_CONFIG_PATH')
            try:
                os.environ['LLM_MODEL_CONFIG_PATH'] = str(custom_models_file)

                # Process batch
                processor = BatchProcessor(str(config_file))
                processor.process()

                # Verify custom default model is used
                mock_create.assert_called_once()
                llm_settings = mock_create.call_args[0][0]
                assert llm_settings.model == "gpt-3.5-turbo"
            finally:
                # Restore original environment
                if original_env:
                    os.environ['LLM_MODEL_CONFIG_PATH'] = original_env
                else:
                    os.environ.pop('LLM_MODEL_CONFIG_PATH', None)

    def test_batch_processor_fallback_when_provider_not_in_model_config(self, tmp_path):
        """
        BatchProcessor should fallback gracefully when provider not in llm_models.yaml.
        """
        from src.log_analyzer.cli.batch import BatchProcessor

        # Create test log file
        log_file = tmp_path / "test.log"
        log_file.write_text("2025-01-15 10:00:00 ERROR Test error\n")

        # Create batch config with hypothetical unsupported provider
        config_file = tmp_path / "config.yaml"
        config_file.write_text(f"""
llm:
  provider: unsupported_provider
  api_key: test-key
  model: some-model  # Must provide model since no default exists

logs:
  sources:
    - name: test-logs
      path: {str(log_file)}

output:
  format: text
""")

        # Mock LLM provider (factory should still accept it)
        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create') as mock_create:
            mock_llm = Mock()
            mock_llm.health_check.return_value = True
            mock_llm.analyze_logs.return_value = "Test analysis"
            mock_llm.generate_hypotheses.return_value = []
            mock_create.return_value = mock_llm

            # Process batch - should NOT crash
            processor = BatchProcessor(str(config_file))
            processor.process()

            # Verify model is used as-is (no default available)
            mock_create.assert_called_once()
            llm_settings = mock_create.call_args[0][0]
            assert llm_settings.model == "some-model"
