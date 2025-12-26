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

"""Unit tests for OpenAI provider retry configuration."""

import pytest
from unittest.mock import Mock, patch, MagicMock

from src.log_analyzer.llm.openai_provider import OpenAIProvider
from src.log_analyzer.config.settings import RetrySettings


class TestOpenAIProviderRetry:
    """Test suite for OpenAI provider retry integration."""

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_openai_provider_uses_max_retries_from_config(self, mock_chat_class):
        """Verify ChatOpenAI initialized with max_retries from config."""
        retry_config = RetrySettings(enabled=True, max_attempts=3)

        provider = OpenAIProvider(
            api_key="test-key",
            model="gpt-4",
            retry_config=retry_config
        )

        # Verify ChatOpenAI was called with max_retries=3
        mock_chat_class.assert_called_once()
        call_kwargs = mock_chat_class.call_args.kwargs

        assert 'max_retries' in call_kwargs
        assert call_kwargs['max_retries'] == 3

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_retry_disabled_sets_max_retries_zero(self, mock_chat_class):
        """Verify disabling retry sets max_retries=0."""
        retry_config = RetrySettings(enabled=False, max_attempts=5)

        provider = OpenAIProvider(
            api_key="test-key",
            model="gpt-4",
            retry_config=retry_config
        )

        # Verify ChatOpenAI was called with max_retries=0
        call_kwargs = mock_chat_class.call_args.kwargs

        assert call_kwargs['max_retries'] == 0

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_default_retry_settings_when_none_provided(self, mock_chat_class):
        """Verify default RetrySettings used when retry_config=None."""
        provider = OpenAIProvider(
            api_key="test-key",
            model="gpt-4",
            retry_config=None  # No retry config provided
        )

        # Verify ChatOpenAI was called with default max_retries=5
        call_kwargs = mock_chat_class.call_args.kwargs

        assert call_kwargs['max_retries'] == 5  # Default from RetrySettings

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_retry_enabled_with_zero_attempts(self, mock_chat_class):
        """Verify enabled=True but max_attempts=0 sets max_retries=0."""
        retry_config = RetrySettings(enabled=True, max_attempts=0)

        provider = OpenAIProvider(
            api_key="test-key",
            model="gpt-4",
            retry_config=retry_config
        )

        # Verify max_retries=0 (enabled flag is True but attempts is 0)
        call_kwargs = mock_chat_class.call_args.kwargs

        assert call_kwargs['max_retries'] == 0

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_retry_disabled_with_high_attempts(self, mock_chat_class):
        """Verify enabled=False overrides max_attempts setting."""
        retry_config = RetrySettings(enabled=False, max_attempts=10)

        provider = OpenAIProvider(
            api_key="test-key",
            model="gpt-4",
            retry_config=retry_config
        )

        # Verify max_retries=0 (enabled flag controls retry)
        call_kwargs = mock_chat_class.call_args.kwargs

        assert call_kwargs['max_retries'] == 0

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_max_retries_preserved_in_provider_init(self, mock_chat_class):
        """Verify other ChatOpenAI parameters preserved with retry config."""
        retry_config = RetrySettings(enabled=True, max_attempts=3)

        provider = OpenAIProvider(
            api_key="test-api-key",
            model="gpt-4-turbo",
            temperature=0.5,
            max_tokens=2000,
            timeout=30,
            retry_config=retry_config
        )

        call_kwargs = mock_chat_class.call_args.kwargs

        # Verify all parameters passed correctly
        assert call_kwargs['api_key'] == "test-api-key"
        assert call_kwargs['model'] == "gpt-4-turbo"
        assert call_kwargs['temperature'] == 0.5
        assert call_kwargs['max_tokens'] == 2000
        assert call_kwargs['timeout'] == 30
        assert call_kwargs['max_retries'] == 3

    @patch('src.log_analyzer.llm.openai_provider.ChatOpenAI')
    def test_retry_config_with_various_models(self, mock_chat_class):
        """Verify retry config works with different OpenAI models."""
        retry_config = RetrySettings(enabled=True, max_attempts=7)

        for model in ["gpt-4", "gpt-4-turbo", "gpt-4o", "gpt-3.5-turbo"]:
            mock_chat_class.reset_mock()

            provider = OpenAIProvider(
                api_key="test-key",
                model=model,
                retry_config=retry_config
            )

            call_kwargs = mock_chat_class.call_args.kwargs

            assert call_kwargs['model'] == model
            assert call_kwargs['max_retries'] == 7
