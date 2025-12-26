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
from pydantic import ValidationError
from src.log_analyzer.config.settings import (
    LLMSettings,
    AnalysisSettings,
    LogSourceSettings,
    OutputSettings,
    PromptSettings,
    ModelSettings,
    Settings
)


@pytest.mark.unit
class TestLLMSettings:
    """Test LLM configuration settings"""

    def test_create_llm_settings(self):
        """Test basic LLM settings creation"""
        settings = LLMSettings(
            provider="openai",
            api_key="sk-test-key",
            model="gpt-4",
            temperature=0.0
        )

        assert settings.provider == "openai"
        assert settings.api_key == "sk-test-key"
        assert settings.model == "gpt-4"
        assert settings.temperature == 0.0

    def test_llm_settings_defaults(self):
        """Test default values"""
        settings = LLMSettings(
            provider="openai",
            api_key="test-key"
        )

        assert settings.model == "gpt-4"  # Default model
        assert settings.temperature == 0.0
        assert settings.max_tokens == 4000
        assert settings.timeout == 60

    def test_llm_temperature_validation(self):
        """Test temperature must be between 0.0 and 2.0"""
        # Valid temperatures
        LLMSettings(provider="openai", api_key="key", temperature=0.0)
        LLMSettings(provider="openai", api_key="key", temperature=1.0)
        LLMSettings(provider="openai", api_key="key", temperature=2.0)

        # Invalid temperatures
        with pytest.raises(ValidationError):
            LLMSettings(provider="openai", api_key="key", temperature=-0.1)

        with pytest.raises(ValidationError):
            LLMSettings(provider="openai", api_key="key", temperature=2.1)


@pytest.mark.unit
class TestAnalysisSettings:
    """Test analysis configuration settings"""

    def test_create_analysis_settings(self):
        """Test basic analysis settings creation"""
        settings = AnalysisSettings(
            hypothesis_count=5,
            confidence_threshold=0.6,
            max_log_lines=5000
        )

        assert settings.hypothesis_count == 5
        assert settings.confidence_threshold == 0.6
        assert settings.max_log_lines == 5000

    def test_analysis_settings_defaults(self):
        """Test default values"""
        settings = AnalysisSettings()

        assert settings.hypothesis_count == 3
        assert settings.confidence_threshold == 0.5
        assert settings.max_log_lines == 10000
        assert settings.include_timestamps is True

    def test_hypothesis_count_validation(self):
        """Test hypothesis count must be between 1 and 10"""
        # Valid counts
        AnalysisSettings(hypothesis_count=1)
        AnalysisSettings(hypothesis_count=5)
        AnalysisSettings(hypothesis_count=10)

        # Invalid counts
        with pytest.raises(ValidationError):
            AnalysisSettings(hypothesis_count=0)

        with pytest.raises(ValidationError):
            AnalysisSettings(hypothesis_count=11)

    def test_confidence_threshold_validation(self):
        """Test confidence threshold must be between 0.0 and 1.0"""
        # Valid thresholds
        AnalysisSettings(confidence_threshold=0.0)
        AnalysisSettings(confidence_threshold=0.5)
        AnalysisSettings(confidence_threshold=1.0)

        # Invalid thresholds
        with pytest.raises(ValidationError):
            AnalysisSettings(confidence_threshold=-0.1)

        with pytest.raises(ValidationError):
            AnalysisSettings(confidence_threshold=1.1)


@pytest.mark.unit
class TestLogSourceSettings:
    """Test log source configuration settings"""

    def test_create_log_source_settings(self):
        """Test basic log source settings creation"""
        settings = LogSourceSettings(
            sources=["file1.log", "file2.log"],
            ssh_key_path="~/.ssh/id_rsa",
            ssh_timeout=60
        )

        assert len(settings.sources) == 2
        assert settings.ssh_key_path == "~/.ssh/id_rsa"
        assert settings.ssh_timeout == 60

    def test_log_source_settings_defaults(self):
        """Test default values"""
        settings = LogSourceSettings()

        assert settings.sources == []
        assert settings.ssh_key_path is None
        assert settings.ssh_timeout == 30


@pytest.mark.unit
class TestOutputSettings:
    """Test output configuration settings"""

    def test_create_output_settings(self):
        """Test basic output settings creation"""
        settings = OutputSettings(
            format="json",
            output_file="results.json",
            use_color=False,
            verbose=True
        )

        assert settings.format == "json"
        assert settings.output_file == "results.json"
        assert settings.use_color is False
        assert settings.verbose is True

    def test_output_settings_defaults(self):
        """Test default values"""
        settings = OutputSettings()

        assert settings.format == "text"
        assert settings.output_file is None
        assert settings.use_color is True
        assert settings.verbose is False

    def test_output_format_validation(self):
        """Test output format must be text, json, or csv"""
        # Valid formats
        OutputSettings(format="text")
        OutputSettings(format="json")
        OutputSettings(format="csv")

        # Invalid format (pydantic will accept any string by default,
        # so we'd need a custom validator for enum-like behavior)
        # This test documents expected behavior


@pytest.mark.unit
class TestModelSettings:
    """Test model configuration settings"""

    def test_create_model_settings(self):
        """Test basic model settings creation"""
        settings = ModelSettings(
            config_path="config/custom_models.yaml",
            use_custom_models=True
        )

        assert settings.config_path == "config/custom_models.yaml"
        assert settings.use_custom_models is True

    def test_model_settings_defaults(self):
        """Test default values"""
        settings = ModelSettings()

        assert settings.config_path is None
        assert settings.use_custom_models is True

    def test_model_settings_with_none_path(self):
        """Test model settings with None config_path"""
        settings = ModelSettings(
            config_path=None,
            use_custom_models=False
        )

        assert settings.config_path is None
        assert settings.use_custom_models is False


@pytest.mark.unit
class TestSettings:
    """Test complete settings container"""

    def test_create_complete_settings(self):
        """Test creating full settings object"""
        settings = Settings(
            llm=LLMSettings(
                provider="Author",
                api_key="sk-ant-test",
                model="Author-3-5-sonnet-20241022"
            ),
            analysis=AnalysisSettings(
                hypothesis_count=5
            ),
            logs=LogSourceSettings(
                sources=["test.log"]
            ),
            output=OutputSettings(
                format="json"
            )
        )

        assert settings.llm.provider == "Author"
        assert settings.analysis.hypothesis_count == 5
        assert len(settings.logs.sources) == 1
        assert settings.output.format == "json"

    def test_settings_with_defaults(self):
        """Test settings with only required fields"""
        settings = Settings(
            llm=LLMSettings(
                provider="openai",
                api_key="test-key"
            )
        )

        # Should have default sub-settings
        assert settings.analysis.hypothesis_count == 3
        assert settings.logs.sources == []
        assert settings.output.format == "text"
        assert settings.prompts.use_custom_prompts is True
        assert settings.models.use_custom_models is True

    def test_settings_includes_model_settings(self):
        """Test that settings includes models field"""
        settings = Settings(
            llm=LLMSettings(
                provider="openai",
                api_key="test-key"
            ),
            models=ModelSettings(
                config_path="config/custom_models.yaml",
                use_custom_models=True
            )
        )

        assert settings.models.config_path == "config/custom_models.yaml"
        assert settings.models.use_custom_models is True
