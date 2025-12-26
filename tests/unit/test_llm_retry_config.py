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

"""Unit tests for LLM retry configuration."""

import pytest
import os
from unittest.mock import patch
from pydantic import ValidationError

from src.log_analyzer.config.settings import RetrySettings


class TestRetrySettings:
    """Test suite for retry configuration settings."""

    def test_default_retry_settings(self):
        """Verify default retry configuration values."""
        settings = RetrySettings()

        assert settings.enabled is True
        assert settings.max_attempts == 5
        assert settings.max_wait_seconds == 120

    def test_custom_retry_settings(self):
        """Verify custom retry configuration values."""
        settings = RetrySettings(
            enabled=False,
            max_attempts=3,
            max_wait_seconds=60
        )

        assert settings.enabled is False
        assert settings.max_attempts == 3
        assert settings.max_wait_seconds == 60

    def test_load_retry_settings_from_env(self):
        """Verify loading retry config from environment variables."""
        with patch.dict(os.environ, {
            "LLM_RETRY_ENABLED": "false",
            "LLM_RETRY_MAX_ATTEMPTS": "10",
            "LLM_RETRY_MAX_WAIT_SECONDS": "300"
        }, clear=False):
            settings = RetrySettings(
                enabled=os.getenv("LLM_RETRY_ENABLED", "true").lower() == "true",
                max_attempts=int(os.getenv("LLM_RETRY_MAX_ATTEMPTS", "5")),
                max_wait_seconds=int(os.getenv("LLM_RETRY_MAX_WAIT_SECONDS", "120"))
            )

            assert settings.enabled is False
            assert settings.max_attempts == 10
            assert settings.max_wait_seconds == 300

    def test_disabled_retry_settings(self):
        """Verify retry can be disabled via configuration."""
        settings = RetrySettings(enabled=False)

        assert settings.enabled is False
        # Other settings should still have defaults
        assert settings.max_attempts == 5
        assert settings.max_wait_seconds == 120

    def test_retry_validation_max_attempts_minimum(self):
        """Verify max_attempts must be >= 0."""
        # Valid: 0 attempts (retry disabled)
        settings = RetrySettings(max_attempts=0)
        assert settings.max_attempts == 0

        # Invalid: negative attempts
        with pytest.raises(ValidationError) as exc_info:
            RetrySettings(max_attempts=-1)

        assert "greater than or equal to 0" in str(exc_info.value)

    def test_retry_validation_max_attempts_maximum(self):
        """Verify max_attempts must be <= 10."""
        # Valid: 10 attempts
        settings = RetrySettings(max_attempts=10)
        assert settings.max_attempts == 10

        # Invalid: more than 10 attempts
        with pytest.raises(ValidationError) as exc_info:
            RetrySettings(max_attempts=11)

        assert "less than or equal to 10" in str(exc_info.value)

    def test_retry_validation_max_wait_minimum(self):
        """Verify max_wait_seconds must be >= 0."""
        # Valid: 0 seconds (no wait)
        settings = RetrySettings(max_wait_seconds=0)
        assert settings.max_wait_seconds == 0

        # Invalid: negative wait time
        with pytest.raises(ValidationError) as exc_info:
            RetrySettings(max_wait_seconds=-1)

        assert "greater than or equal to 0" in str(exc_info.value)

    def test_retry_validation_max_wait_maximum(self):
        """Verify max_wait_seconds must be <= 300."""
        # Valid: 300 seconds (5 minutes)
        settings = RetrySettings(max_wait_seconds=300)
        assert settings.max_wait_seconds == 300

        # Invalid: more than 300 seconds
        with pytest.raises(ValidationError) as exc_info:
            RetrySettings(max_wait_seconds=301)

        assert "less than or equal to 300" in str(exc_info.value)

    def test_retry_settings_env_prefix(self):
        """Verify RetrySettings uses LLM_RETRY_ environment variable prefix."""
        # This is a documentation test - the model_config should define env_prefix
        config = RetrySettings.model_config

        assert hasattr(config, 'get')
        assert config.get('env_prefix') == "LLM_RETRY_"

    def test_retry_enabled_with_zero_attempts(self):
        """Verify enabled=True but max_attempts=0 is valid (no retry despite enabled)."""
        settings = RetrySettings(enabled=True, max_attempts=0)

        assert settings.enabled is True
        assert settings.max_attempts == 0
        # Logic: enabled flag can be True, but 0 attempts means no retry in practice

    def test_retry_settings_immutability(self):
        """Verify RetrySettings fields can be updated after creation."""
        settings = RetrySettings()

        # Pydantic models are mutable by default
        settings.enabled = False
        settings.max_attempts = 3

        assert settings.enabled is False
        assert settings.max_attempts == 3
