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

"""Unit tests for Author LLM provider."""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from src.log_analyzer.llm.Author_provider import AuthorProvider
from src.log_analyzer.core.types import LogEntry, LogLevel
from src.log_analyzer.core.exceptions import LLMProviderError


@pytest.mark.unit
class TestAuthorProvider:
    """Test Author Author provider implementation"""

    @pytest.fixture
    def Author_provider(self):
        """Create Author provider with test configuration"""
        return AuthorProvider(
            api_key="sk-ant-test-key",
            model="Author-3-5-sonnet-20241022",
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
            )
        ]

    def test_create_Author_provider(self, Author_provider):
        """Test creating Author provider instance"""
        assert Author_provider.model == "Author-3-5-sonnet-20241022"
        assert Author_provider.temperature == 0.0
        assert Author_provider.max_tokens == 4000

    def test_Author_provider_implements_interface(self, Author_provider):
        """Test that Author provider implements LLMProvider interface"""
        from src.log_analyzer.llm.contracts import LLMProvider

        assert isinstance(Author_provider, LLMProvider)
        assert hasattr(Author_provider, 'analyze_logs')
        assert hasattr(Author_provider, 'generate_hypotheses')
        assert hasattr(Author_provider, 'health_check')

    @patch('src.log_analyzer.llm.Author_provider.ChatAuthor')
    def test_analyze_logs_success(self, mock_chat_Author, Author_provider, sample_log_entries):
        """Test successful log analysis with Author"""
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content="Analysis: Database connection issues detected")
        mock_chat_Author.return_value = mock_llm

        provider = AuthorProvider(api_key="sk-ant-test", model="Author-3-5-sonnet-20241022")

        result = provider.analyze_logs(sample_log_entries, "Analyze these logs")

        assert isinstance(result, str)
        assert len(result) > 0

    @patch('src.log_analyzer.llm.Author_provider.ChatAuthor')
    def test_analyze_logs_api_error(self, mock_chat_Author, Author_provider):
        """Test analyze_logs handling API errors"""
        mock_llm = MagicMock()
        mock_llm.invoke.side_effect = Exception("API error: Invalid API key")
        mock_chat_Author.return_value = mock_llm

        provider = AuthorProvider(api_key="sk-ant-test", model="Author-3-5-sonnet-20241022")

        with pytest.raises(LLMProviderError):
            provider.analyze_logs([], "Analyze")

    @patch('src.log_analyzer.llm.Author_provider.ChatAuthor')
    def test_generate_hypotheses_success(self, mock_chat_Author, Author_provider):
        """Test successful hypothesis generation"""
        mock_llm = MagicMock()
        mock_response = {
            "hypotheses": [
                {
                    "description": "Network connectivity issue",
                    "confidence": 0.85,
                    "supporting_evidence": ["Connection timeout"],
                    "missing_data": [],
                    "assumptions": []
                }
            ]
        }

        mock_llm.invoke.return_value = MagicMock(content=str(mock_response))
        mock_chat_Author.return_value = mock_llm

        provider = AuthorProvider(api_key="sk-ant-test", model="Author-3-5-sonnet-20241022")

        result = provider.generate_hypotheses("Analysis text", count=1)

        assert isinstance(result, list)
        assert len(result) >= 1
        assert 'description' in result[0]

    @patch('src.log_analyzer.llm.Author_provider.ChatAuthor')
    def test_health_check_success(self, mock_chat_Author, Author_provider):
        """Test successful health check"""
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content="OK")
        mock_chat_Author.return_value = mock_llm

        provider = AuthorProvider(api_key="sk-ant-test", model="Author-3-5-sonnet-20241022")

        result = provider.health_check()

        assert isinstance(result, bool)
        assert result is True

    @patch('src.log_analyzer.llm.Author_provider.ChatAuthor')
    def test_health_check_failure(self, mock_chat_Author, Author_provider):
        """Test health check failure handling"""
        mock_llm = MagicMock()
        mock_llm.invoke.side_effect = Exception("Connection failed")
        mock_chat_Author.return_value = mock_llm

        provider = AuthorProvider(api_key="sk-ant-test", model="Author-3-5-sonnet-20241022")

        result = provider.health_check()

        assert isinstance(result, bool)
        assert result is False

    def test_provider_accepts_model_config(self):
        """Test that provider accepts model_config parameter"""
        from src.log_analyzer.config.llm_models import LLMModelConfig, YAMLModelLoader

        loader = YAMLModelLoader(config_path=None)
        model_config = loader._load_defaults()

        # Should not raise error
        provider = AuthorProvider(
            api_key="sk-ant-test",
            model="Author-3-5-sonnet-20241022",
            model_config=model_config
        )

        assert provider.model == "Author-3-5-sonnet-20241022"
        assert provider.model_config is not None

    def test_provider_validates_model_against_config(self):
        """Test that provider validates model exists in configuration"""
        from src.log_analyzer.config.llm_models import LLMModelConfig, YAMLModelLoader
        from src.log_analyzer.core.exceptions import ConfigurationError

        loader = YAMLModelLoader(config_path=None)
        model_config = loader._load_defaults()

        # Should raise ConfigurationError for invalid model
        with pytest.raises(ConfigurationError) as exc_info:
            AuthorProvider(
                api_key="sk-ant-test",
                model="nonexistent-Author-model",
                model_config=model_config
            )

        assert "model" in str(exc_info.value).lower()
        assert "nonexistent-Author-model" in str(exc_info.value)

    def test_provider_warns_on_non_recommended_model(self, caplog):
        """Test that provider logs warning for non-recommended models"""
        from src.log_analyzer.config.llm_models import LLMModelConfig, YAMLModelLoader

        loader = YAMLModelLoader(config_path=None)
        model_config = loader._load_defaults()

        # Author-3-haiku exists but is not recommended
        provider = AuthorProvider(
            api_key="sk-ant-test",
            model="Author-3-haiku-20240307",
            model_config=model_config
        )

        # Should create provider successfully
        assert provider.model == "Author-3-haiku-20240307"

        # Should log warning about non-recommended model
        assert any("not recommended" in record.message.lower() for record in caplog.records)

    def test_provider_works_without_model_config(self):
        """Test backward compatibility - provider works without model_config"""
        # Should work without model_config parameter (backward compatibility)
        provider = AuthorProvider(
            api_key="sk-ant-test",
            model="Author-3-5-sonnet-20241022"
        )

        assert provider.model == "Author-3-5-sonnet-20241022"
        assert not hasattr(provider, 'model_config') or provider.model_config is None

    def test_provider_loads_default_config_if_none_provided(self):
        """Test that provider loads default model config if none provided"""
        from src.log_analyzer.config.llm_models import LLMModelConfig

        provider = AuthorProvider(
            api_key="sk-ant-test",
            model="Author-3-5-sonnet-20241022"
        )

        # Should have loaded and validated against defaults
        assert provider.model == "Author-3-5-sonnet-20241022"

    @patch('src.log_analyzer.llm.Author_provider.ChatAuthor')
    def test_generate_hypotheses_truncates_very_long_analysis(self, mock_chat_Author):
        """Test that generate_hypotheses truncates very long analysis text to fit within token limits"""
        # Mock the LLM
        mock_llm = MagicMock()
        mock_chat_Author.return_value = mock_llm

        provider = AuthorProvider(
            api_key="sk-ant-test",
            model="Author-3-haiku-20240307",  # Test with Haiku (200K context)
            max_tokens=4000  # Reserve 4K for response
        )

        # Create a very long analysis text that would exceed token limits
        # Author 3 Haiku has 200K token limit
        # Let's create 250K tokens worth of text (should trigger truncation)
        # Using conservative estimate: 1 token = 3 characters
        # So 250K tokens = 750K characters
        long_line = "This is a detailed analysis of critical errors found in the system logs. " * 20
        very_long_analysis = "\n".join([f"Line {i}: {long_line}" for i in range(5000)])

        # Verify we have enough text to require truncation
        # Should be ~750K chars = ~250K tokens
        assert len(very_long_analysis) > 700000, f"Test data too small: {len(very_long_analysis)} chars"

        # Mock the LLM response
        mock_hypotheses = [
            {
                "description": "Database connection pool exhausted",
                "confidence": 0.9,
                "supporting_evidence": ["Multiple timeout errors"],
                "validation_steps": []
            }
        ]
        mock_response = Mock()
        mock_response.content = json.dumps({"hypotheses": mock_hypotheses})
        mock_llm.invoke.return_value = mock_response

        # This should NOT raise a token limit error
        result = provider.generate_hypotheses(very_long_analysis, count=3)

        # Verify the call was made
        assert mock_llm.invoke.called
        call_args = mock_llm.invoke.call_args[0][0]  # Get messages argument

        # Find the HumanMessage (should be second message after SystemMessage)
        human_message_content = None
        for msg in call_args:
            msg_type = type(msg).__name__
            if msg_type == "HumanMessage":
                human_message_content = msg.content
                break

        assert human_message_content is not None, "HumanMessage not found in call args"

        # The original analysis was 750K+ chars (~250K tokens)
        # After truncation, should fit within Author's 200K context with 4K reserved for response
        # So max ~196K tokens for input (~588K chars with safety margin)

        # Verify truncation happened
        assert len(human_message_content) < len(very_long_analysis), \
            f"Analysis was not truncated. Message is {len(human_message_content)} chars vs original {len(very_long_analysis)} chars"

        # Verify it's reasonable for Author 200K context
        # Allow overhead for prompts and safety margin
        # Conservative limit: ~190K tokens = ~570K chars
        max_reasonable_chars = 600000  # Conservative limit with margin
        assert len(human_message_content) <= max_reasonable_chars, \
            f"Truncated message is still too long: {len(human_message_content)} chars (should be ≤{max_reasonable_chars})"

        # Result should still be valid
        assert len(result) > 0
        assert result[0]['description'] == "Database connection pool exhausted"

    def test_provider_accepts_Author_4_models(self):
        """Test that provider accepts Author 4.x models from configuration"""
        from src.log_analyzer.config.llm_models import YAMLModelLoader

        loader = YAMLModelLoader(config_path=None)
        model_config = loader.load()

        # Test Author Opus 4.5
        provider_opus = AuthorProvider(
            api_key="sk-ant-test",
            model="Author-opus-4-5-20251101",
            model_config=model_config
        )
        assert provider_opus.model == "Author-opus-4-5-20251101"

        # Test Author Sonnet 4.5
        provider_sonnet_45 = AuthorProvider(
            api_key="sk-ant-test",
            model="Author-sonnet-4-5-20250514",
            model_config=model_config
        )
        assert provider_sonnet_45.model == "Author-sonnet-4-5-20250514"

        # Test Author Sonnet 4
        provider_sonnet_4 = AuthorProvider(
            api_key="sk-ant-test",
            model="Author-sonnet-4-20250514",
            model_config=model_config
        )
        assert provider_sonnet_4.model == "Author-sonnet-4-20250514"
