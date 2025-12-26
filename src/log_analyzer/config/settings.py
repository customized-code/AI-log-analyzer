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

"""Configuration settings models for the AI Log Analyzer."""

import os
from typing import Optional, List, Dict
from pydantic import BaseModel, Field, ConfigDict


class RetrySettings(BaseModel):
    """
    LLM API retry configuration for handling rate limits.

    Attributes:
        enabled: Enable automatic retry on rate limit errors
        max_attempts: Maximum retry attempts (0 = no retry, max 10)
        max_wait_seconds: Maximum wait time between retries in seconds

    Example:
        >>> settings = RetrySettings()
        >>> settings.enabled
        True
        >>> settings.max_attempts
        5

        >>> # Disable retry
        >>> settings = RetrySettings(enabled=False)
        >>> settings.enabled
        False

        >>> # Custom retry configuration
        >>> settings = RetrySettings(max_attempts=10, max_wait_seconds=300)
    """

    model_config = ConfigDict(env_prefix="LLM_RETRY_")

    enabled: bool = Field(
        default=True,
        description="Enable automatic retry on rate limit errors"
    )
    max_attempts: int = Field(
        default=5,
        ge=0,
        le=10,
        description="Maximum retry attempts (0 = no retry, max 10)"
    )
    max_wait_seconds: int = Field(
        default=120,
        ge=0,
        le=300,
        description="Maximum wait time between retries in seconds"
    )


class LLMSettings(BaseModel):
    """
    LLM provider configuration settings.

    Attributes:
        provider: LLM provider name (openai, Author, openrouter, ollama)
        api_key: API key for the provider
        model: Model identifier to use
        temperature: Sampling temperature (0.0 = deterministic, 2.0 = creative)
        max_tokens: Maximum tokens in response
        timeout: API request timeout in seconds
        retry: Retry configuration for rate limit handling
    """

    provider: str = Field(description="LLM provider name")
    api_key: str = Field(description="API key for the provider")
    model: str = Field(default="gpt-4", description="Model identifier")
    temperature: float = Field(
        default=0.0,
        ge=0.0,
        le=2.0,
        description="Sampling temperature"
    )
    max_tokens: int = Field(default=4000, description="Maximum tokens in response")
    timeout: int = Field(default=60, description="API request timeout in seconds")
    retry: RetrySettings = Field(
        default_factory=RetrySettings,
        description="Retry configuration for rate limit handling"
    )


class AnalysisSettings(BaseModel):
    """
    Analysis configuration settings.

    Attributes:
        hypothesis_count: Number of root cause hypotheses to generate (1-10)
        confidence_threshold: Minimum confidence threshold for hypotheses (0.0-1.0)
        max_log_lines: Maximum number of log lines to analyze
        include_timestamps: Whether to include timestamps in analysis
    """

    hypothesis_count: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Number of hypotheses to generate"
    )
    confidence_threshold: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Minimum confidence threshold"
    )
    max_log_lines: int = Field(
        default=10000,
        gt=0,
        description="Maximum log lines to analyze"
    )
    include_timestamps: bool = Field(
        default=True,
        description="Include timestamps in analysis"
    )


class LogSourceSettings(BaseModel):
    """
    Log source configuration settings.

    Attributes:
        sources: List of log source paths or identifiers
        ssh_key_path: Path to SSH private key for remote access
        ssh_timeout: SSH connection timeout in seconds
    """

    sources: List[str] = Field(
        default_factory=list,
        description="List of log sources"
    )
    ssh_key_path: Optional[str] = Field(
        default=None,
        description="SSH private key path"
    )
    ssh_timeout: int = Field(
        default=30,
        description="SSH connection timeout"
    )


class SSHSudoSettings(BaseModel):
    """
    Configuration for SSH sudo password management.

    Supports server-specific passwords loaded from environment variables:
    - SSH_SUDO_PASSWORD_HOSTNAME: Password for specific server
    - SSH_SUDO_PASSWORD_DEFAULT: Fallback password for all servers

    Hostname normalization:
    - web-server-01.example.com -> WEB_SERVER_01
    - Removes domain suffix
    - Converts dashes to underscores
    - Converts to uppercase

    Example:
        >>> settings = SSHSudoSettings.from_env()
        >>> password = settings.get_password("web-server-01.example.com")
        >>> # Returns SSH_SUDO_PASSWORD_WEB_SERVER_01 or fallback to DEFAULT
    """

    # Server-specific passwords (loaded from SSH_SUDO_PASSWORD_HOSTNAME)
    passwords: Dict[str, str] = Field(
        default_factory=dict,
        description="Server-specific sudo passwords"
    )

    # Default password for all servers
    default_password: Optional[str] = Field(
        default=None,
        description="Default sudo password"
    )

    @classmethod
    def from_env(cls) -> "SSHSudoSettings":
        """
        Load sudo passwords from environment variables.

        Scans environment for:
        - SSH_SUDO_PASSWORD_* variables (server-specific)
        - SSH_SUDO_PASSWORD_DEFAULT (fallback)

        Returns:
            SSHSudoSettings instance with loaded passwords

        Example:
            >>> os.environ["SSH_SUDO_PASSWORD_WEB01"] = "secret"
            >>> os.environ["SSH_SUDO_PASSWORD_DEFAULT"] = "default"
            >>> settings = SSHSudoSettings.from_env()
            >>> settings.passwords["web01"]
            'secret'
        """
        passwords = {}
        default_password = os.getenv("SSH_SUDO_PASSWORD_DEFAULT")

        # Find all SSH_SUDO_PASSWORD_* variables
        for key, value in os.environ.items():
            if key.startswith("SSH_SUDO_PASSWORD_") and key != "SSH_SUDO_PASSWORD_DEFAULT":
                # Extract hostname from variable name
                # SSH_SUDO_PASSWORD_WEB_SERVER_01 -> WEB_SERVER_01 -> web_server_01
                hostname = key.replace("SSH_SUDO_PASSWORD_", "")
                passwords[hostname.lower()] = value

        return cls(passwords=passwords, default_password=default_password)

    def get_password(self, hostname: str) -> Optional[str]:
        """
        Get sudo password for specific hostname.

        Normalizes hostname and looks up password:
        1. Exact match (case-insensitive)
        2. Falls back to default password

        Hostname normalization:
        - provisioner.customized.local -> PROVISIONER
        - web-server-01.example.com -> WEB_SERVER_01

        Args:
            hostname: Server hostname (may include domain)

        Returns:
            Sudo password for server, or None if not found

        Example:
            >>> settings = SSHSudoSettings(
            ...     passwords={"web_server_01": "secret"},
            ...     default_password="default"
            ... )
            >>> settings.get_password("web-server-01.example.com")
            'secret'
            >>> settings.get_password("unknown-server")
            'default'
        """
        # Normalize hostname (remove domain, convert to uppercase with underscores)
        normalized = hostname.split('.')[0].upper().replace('-', '_')

        # Try exact match (uppercase)
        if normalized in self.passwords:
            return self.passwords[normalized]

        # Try lowercase match
        if normalized.lower() in self.passwords:
            return self.passwords[normalized.lower()]

        # Fall back to default
        return self.default_password


class OutputSettings(BaseModel):
    """
    Output configuration settings.

    Attributes:
        format: Output format (text, json, csv)
        output_file: Optional output file path (None = stdout)
        use_color: Whether to use colored output
        verbose: Enable verbose logging
    """

    format: str = Field(default="text", description="Output format")
    output_file: Optional[str] = Field(default=None, description="Output file path")
    use_color: bool = Field(default=True, description="Use colored output")
    verbose: bool = Field(default=False, description="Verbose logging")


class PromptSettings(BaseModel):
    """
    Prompt configuration settings.

    Attributes:
        config_path: Path to prompts.yaml configuration file
        use_custom_prompts: Whether to use custom prompts from file
    """

    config_path: Optional[str] = Field(
        default=None,
        description="Path to prompts.yaml file"
    )
    use_custom_prompts: bool = Field(
        default=True,
        description="Use custom prompts if available"
    )


class ModelSettings(BaseModel):
    """
    Model configuration settings.

    Attributes:
        config_path: Path to llm_models.yaml configuration file
        use_custom_models: Whether to use custom model config from file
    """

    config_path: Optional[str] = Field(
        default=None,
        description="Path to llm_models.yaml file"
    )
    use_custom_models: bool = Field(
        default=True,
        description="Use custom model config if available"
    )


class Settings(BaseModel):
    """
    Complete application settings container.

    Attributes:
        llm: LLM provider settings
        analysis: Analysis configuration
        logs: Log source configuration
        output: Output formatting configuration
        prompts: Prompt configuration settings
        models: Model configuration settings
    """

    llm: LLMSettings = Field(description="LLM settings")
    analysis: AnalysisSettings = Field(
        default_factory=AnalysisSettings,
        description="Analysis settings"
    )
    logs: LogSourceSettings = Field(
        default_factory=LogSourceSettings,
        description="Log source settings"
    )
    output: OutputSettings = Field(
        default_factory=OutputSettings,
        description="Output settings"
    )
    prompts: PromptSettings = Field(
        default_factory=PromptSettings,
        description="Prompt settings"
    )
    models: ModelSettings = Field(
        default_factory=ModelSettings,
        description="Model configuration settings"
    )
