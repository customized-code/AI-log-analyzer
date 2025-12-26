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

"""Unit tests for OpenAI LLM provider."""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from src.log_analyzer.llm.openai_provider import OpenAIProvider
from src.log_analyzer.core.types import LogEntry, LogLevel
from src.log_analyzer.core.exceptions import LLMProviderError


@pytest.mark.unit
class TestOpenAIProvider:
    """Test OpenAI provider implementation"""

    @pytest.fixture
    def openai_provider(self):
        """Create OpenAI provider with test configuration"""
        return OpenAIProvider(
            api_key="sk-test-key",
            model="gpt-4",
            temperature=0.0,
            max_tokens=4000,
            timeout=60
        )

    @pytest.fixture
    def sample_log_entries(self):
        """Sample log entries for testing"""
        return [
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 30),
                level=LogLevel.ERROR,
                source="app",
                message="Connection timeout to database"
            ),
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 31),
                level=LogLevel.WARNING,
                source="app",
                message="Retrying connection (attempt 2/3)"
            ),
            LogEntry(
                timestamp=datetime(2025, 1, 15, 10, 32),
                level=LogLevel.ERROR,
                source="app",
                message="Connection failed: Network unreachable"
            )
        ]

    def test_create_openai_provider(self, openai_provider):
        """Test creating OpenAI provider instance"""
        assert openai_provider.model == "gpt-4"
        assert openai_provider.temperature == 0.0
        assert openai_provider.max_tokens == 4000
        assert openai_provider.timeout == 60

    def test_openai_provider_implements_interface(self, openai_provider):
        """Test that OpenAI provider implements LLMProvider interface"""
        from src.log_analyzer.llm.contracts import LLMProvider

        assert isinstance(openai_provider, LLMProvider)
        assert hasattr(openai_provider, 'analyze_logs')
        assert hasattr(openai_provider, 'generate_hypotheses')
        assert hasattr(openai_provider, 'health_check')

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_analyze_logs_success(self, mock_chat_openai, openai_provider, sample_log_entries):
        """Test successful log analysis"""
        # Mock LangChain ChatOpenAI
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content="Analysis: Database connection issues detected")
        mock_chat_openai.return_value = mock_llm

        # Create fresh provider to pick up mock
        provider = OpenAIProvider(api_key="sk-test", model="gpt-4")

        result = provider.analyze_logs(sample_log_entries, "Analyze these logs")

        assert isinstance(result, str)
        assert len(result) > 0
        assert "Analysis" in result or "Database" in result or "connection" in result

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_analyze_logs_with_empty_list(self, mock_chat_openai, openai_provider):
        """Test analyze_logs with empty log list"""
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content="No logs to analyze")
        mock_chat_openai.return_value = mock_llm

        provider = OpenAIProvider(api_key="sk-test", model="gpt-4")

        result = provider.analyze_logs([], "Analyze these logs")

        assert isinstance(result, str)

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_analyze_logs_api_error(self, mock_chat_openai, openai_provider):
        """Test analyze_logs handling API errors"""
        mock_llm = MagicMock()
        mock_llm.invoke.side_effect = Exception("API error: Rate limit exceeded")
        mock_chat_openai.return_value = mock_llm

        provider = OpenAIProvider(api_key="sk-test", model="gpt-4")

        with pytest.raises(LLMProviderError) as exc_info:
            provider.analyze_logs([], "Analyze")

        assert "API error" in str(exc_info.value) or "Rate limit" in str(exc_info.value)

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_generate_hypotheses_success(self, mock_chat_openai, openai_provider):
        """Test successful hypothesis generation"""
        mock_llm = MagicMock()
        mock_response = {
            "hypotheses": [
                {
                    "description": "Network connectivity issue",
                    "confidence": 0.85,
                    "supporting_evidence": ["Connection timeout errors", "Network unreachable"],
                    "missing_data": ["Network topology"],
                    "assumptions": ["Database was running"]
                },
                {
                    "description": "Database overload",
                    "confidence": 0.60,
                    "supporting_evidence": ["Multiple connection attempts"],
                    "missing_data": ["Database metrics"],
                    "assumptions": []
                }
            ]
        }

        mock_llm.invoke.return_value = MagicMock(content=str(mock_response))
        mock_chat_openai.return_value = mock_llm

        provider = OpenAIProvider(api_key="sk-test", model="gpt-4")

        result = provider.generate_hypotheses("Analysis text", count=2)

        assert isinstance(result, list)
        assert len(result) >= 1
        assert 'description' in result[0]
        assert 'confidence' in result[0]
        assert 'supporting_evidence' in result[0]

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_generate_hypotheses_respects_count(self, mock_chat_openai, openai_provider):
        """Test that generate_hypotheses respects count parameter"""
        mock_llm = MagicMock()
        hypotheses = [
            {
                "description": f"Hypothesis {i}",
                "confidence": 0.8 - (i * 0.1),
                "supporting_evidence": ["evidence"],
                "missing_data": [],
                "assumptions": []
            }
            for i in range(5)
        ]

        mock_llm.invoke.return_value = MagicMock(content=str({"hypotheses": hypotheses}))
        mock_chat_openai.return_value = mock_llm

        provider = OpenAIProvider(api_key="sk-test", model="gpt-4")

        result = provider.generate_hypotheses("Analysis", count=5)

        assert len(result) >= 3  # Should get at least a few hypotheses

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_generate_hypotheses_invalid_json(self, mock_chat_openai, openai_provider):
        """Test handling of invalid JSON response"""
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content="Not valid JSON response")
        mock_chat_openai.return_value = mock_llm

        provider = OpenAIProvider(api_key="sk-test", model="gpt-4")

        with pytest.raises(LLMProviderError):
            provider.generate_hypotheses("Analysis", count=3)

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_health_check_success(self, mock_chat_openai, openai_provider):
        """Test successful health check"""
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content="OK")
        mock_chat_openai.return_value = mock_llm

        provider = OpenAIProvider(api_key="sk-test", model="gpt-4")

        result = provider.health_check()

        assert isinstance(result, bool)
        assert result is True

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_health_check_failure(self, mock_chat_openai, openai_provider):
        """Test health check failure handling"""
        mock_llm = MagicMock()
        mock_llm.invoke.side_effect = Exception("Connection failed")
        mock_chat_openai.return_value = mock_llm

        provider = OpenAIProvider(api_key="sk-test", model="gpt-4")

        result = provider.health_check()

        assert isinstance(result, bool)
        assert result is False

    def test_format_logs_for_llm(self, openai_provider, sample_log_entries):
        """Test internal log formatting for LLM consumption"""
        formatted = openai_provider._format_logs_for_llm(sample_log_entries)

        assert isinstance(formatted, str)
        assert len(formatted) > 0

        # Should contain key information from logs
        assert "ERROR" in formatted
        assert "WARNING" in formatted
        assert "Connection timeout" in formatted

    def test_format_logs_with_timestamps(self, openai_provider, sample_log_entries):
        """Test log formatting includes timestamps"""
        formatted = openai_provider._format_logs_for_llm(sample_log_entries)

        # Should include timestamp information
        assert "2025-01-15" in formatted or "10:30" in formatted

    def test_deterministic_temperature(self):
        """Test that temperature=0.0 ensures deterministic behavior"""
        provider = OpenAIProvider(
            api_key="sk-test",
            model="gpt-4",
            temperature=0.0
        )

        assert provider.temperature == 0.0

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_parse_json_with_markdown_code_block(self, mock_chat_openai, openai_provider):
        """Test parsing hypothesis response with markdown code blocks"""
        mock_llm = MagicMock()
        json_response = """Here are the hypotheses:
```json
{
  "hypotheses": [
    {
      "description": "Test hypothesis",
      "confidence": 0.9,
      "supporting_evidence": ["evidence1"]
    }
  ]
}
```
"""
        mock_llm.invoke.return_value = MagicMock(content=json_response)
        mock_chat_openai.return_value = mock_llm

        provider = OpenAIProvider(api_key="sk-test", model="gpt-4")

        result = provider.generate_hypotheses("Analysis", count=1)

        assert len(result) >= 1
        assert result[0]['description'] == "Test hypothesis"

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_parse_hypothesis_list_directly(self, mock_chat_openai, openai_provider):
        """Test parsing when LLM returns list directly"""
        mock_llm = MagicMock()
        list_response = [
            {
                "description": "Direct list hypothesis",
                "confidence": 0.75,
                "supporting_evidence": ["fact1", "fact2"]
            }
        ]
        mock_llm.invoke.return_value = MagicMock(content=str(list_response))
        mock_chat_openai.return_value = mock_llm

        provider = OpenAIProvider(api_key="sk-test", model="gpt-4")

        result = provider.generate_hypotheses("Analysis", count=1)

        assert len(result) >= 1
        assert result[0]['description'] == "Direct list hypothesis"

    def test_provider_accepts_model_config(self):
        """Test that provider accepts model_config parameter"""
        from src.log_analyzer.config.llm_models import LLMModelConfig, YAMLModelLoader

        loader = YAMLModelLoader(config_path=None)
        model_config = loader._load_defaults()

        # Should not raise error
        provider = OpenAIProvider(
            api_key="sk-test",
            model="gpt-4o",
            model_config=model_config
        )

        assert provider.model == "gpt-4o"
        assert provider.model_config is not None

    def test_provider_validates_model_against_config(self):
        """Test that provider validates model exists in configuration"""
        from src.log_analyzer.config.llm_models import LLMModelConfig, YAMLModelLoader
        from src.log_analyzer.core.exceptions import ConfigurationError

        loader = YAMLModelLoader(config_path=None)
        model_config = loader._load_defaults()

        # Should raise ConfigurationError for invalid model
        with pytest.raises(ConfigurationError) as exc_info:
            OpenAIProvider(
                api_key="sk-test",
                model="nonexistent-model-xyz",
                model_config=model_config
            )

        assert "model" in str(exc_info.value).lower()
        assert "nonexistent-model-xyz" in str(exc_info.value)

    def test_provider_warns_on_non_recommended_model(self, caplog):
        """Test that provider logs warning for non-recommended models"""
        from src.log_analyzer.config.llm_models import LLMModelConfig, YAMLModelLoader

        loader = YAMLModelLoader(config_path=None)
        model_config = loader._load_defaults()

        # gpt-3.5-turbo exists but is not recommended
        provider = OpenAIProvider(
            api_key="sk-test",
            model="gpt-3.5-turbo",
            model_config=model_config
        )

        # Should create provider successfully
        assert provider.model == "gpt-3.5-turbo"

        # Should log warning about non-recommended model
        assert any("not recommended" in record.message.lower() for record in caplog.records)

    def test_provider_works_without_model_config(self):
        """Test backward compatibility - provider works without model_config"""
        # Should work without model_config parameter (backward compatibility)
        provider = OpenAIProvider(
            api_key="sk-test",
            model="gpt-4"
        )

        assert provider.model == "gpt-4"
        assert not hasattr(provider, 'model_config') or provider.model_config is None

    def test_provider_loads_default_config_if_none_provided(self):
        """Test that provider loads default model config if none provided"""
        from src.log_analyzer.config.llm_models import LLMModelConfig

        provider = OpenAIProvider(
            api_key="sk-test",
            model="gpt-4o"
        )

        # Should have loaded and validated against defaults
        assert provider.model == "gpt-4o"

    def test_generate_hypotheses_truncates_long_analysis_text(self):
        """Test that generate_hypotheses truncates very long analysis text to fit within token limits"""
        with patch('src.log_analyzer.llm.openai_provider.ChatOpenAI') as MockChatOpenAI:
            # Mock the LLM
            mock_llm_instance = Mock()
            MockChatOpenAI.return_value = mock_llm_instance

            provider = OpenAIProvider(
                api_key="sk-test",
                model="gpt-4",  # 8K context limit
                max_tokens=2000  # Reserve 2K for response
            )

            # Create a very long analysis text (simulate analyzing many logs)
            # Each line is ~100 chars, 50 lines = ~5000 chars = ~1250 tokens
            # Repeat 4x to get ~5000 tokens in analysis alone
            long_line = "This is a detailed analysis of critical errors found in the system logs. " * 10
            very_long_analysis = "\n".join([f"Line {i}: {long_line}" for i in range(200)])

            # Mock the LLM response
            mock_response = Mock()
            mock_hypotheses = [
                {
                    "description": "Database connection pool exhausted",
                    "confidence": 0.9,
                    "supporting_evidence": ["Multiple timeout errors"],
                    "validation_steps": []
                }
            ]
            mock_response.content = json.dumps({"hypotheses": mock_hypotheses})
            mock_llm_instance.invoke.return_value = mock_response

            # This should NOT raise a token limit error
            result = provider.generate_hypotheses(very_long_analysis, count=3)

            # Verify the call was made
            assert mock_llm_instance.invoke.called
            call_args = mock_llm_instance.invoke.call_args[0][0]  # Get messages argument

            # Find the HumanMessage (should be second message after SystemMessage)
            human_message_content = None
            for msg in call_args:
                msg_type = type(msg).__name__
                if msg_type == "HumanMessage":
                    human_message_content = msg.content
                    break

            assert human_message_content is not None, "HumanMessage not found in call args"

            # The original analysis was 148K chars (~37K tokens)
            # After truncation, should fit within GPT-4's 8K context with 2K reserved for response
            # So max ~6K tokens for input (~24K chars, but can be higher due to token estimation)

            #  Verify truncation happened
            assert len(human_message_content) < len(very_long_analysis), \
                f"Analysis was not truncated. Message is {len(human_message_content)} chars vs original {len(very_long_analysis)} chars"

            # Verify it's reasonable for GPT-4 8K context
            # Allow some overhead beyond character-based estimation
            max_reasonable_chars = 30000  # Conservative limit that accounts for token estimation variance
            assert len(human_message_content) <= max_reasonable_chars, \
                f"Truncated message is still too long: {len(human_message_content)} chars (should be ≤{max_reasonable_chars})"

            # Result should still be valid
            assert len(result) > 0
            assert result[0]['description'] == "Database connection pool exhausted"

    def test_provider_accepts_all_openai_models(self):
        """Test that provider accepts all OpenAI models from configuration"""
        from src.log_analyzer.config.llm_models import YAMLModelLoader

        loader = YAMLModelLoader(config_path=None)
        model_config = loader.load()

        # Test o1 series (reasoning models)
        provider_o1_preview = OpenAIProvider(
            api_key="sk-test",
            model="o1-preview",
            model_config=model_config
        )
        assert provider_o1_preview.model == "o1-preview"

        provider_o1_mini = OpenAIProvider(
            api_key="sk-test",
            model="o1-mini",
            model_config=model_config
        )
        assert provider_o1_mini.model == "o1-mini"

        # Test GPT-4o mini
        provider_gpt4o_mini = OpenAIProvider(
            api_key="sk-test",
            model="gpt-4o-mini",
            model_config=model_config
        )
        assert provider_gpt4o_mini.model == "gpt-4o-mini"

        # Test GPT-4 Turbo preview versions
        provider_gpt4_turbo_preview = OpenAIProvider(
            api_key="sk-test",
            model="gpt-4-turbo-preview",
            model_config=model_config
        )
        assert provider_gpt4_turbo_preview.model == "gpt-4-turbo-preview"

        provider_gpt4_0125 = OpenAIProvider(
            api_key="sk-test",
            model="gpt-4-0125-preview",
            model_config=model_config
        )
        assert provider_gpt4_0125.model == "gpt-4-0125-preview"

        provider_gpt4_1106 = OpenAIProvider(
            api_key="sk-test",
            model="gpt-4-1106-preview",
            model_config=model_config
        )
        assert provider_gpt4_1106.model == "gpt-4-1106-preview"
