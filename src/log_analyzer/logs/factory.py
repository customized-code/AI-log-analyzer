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

"""Log source factory for creating log sources from identifiers."""

import os
import re
from urllib.parse import urlparse, parse_qs
from typing import Optional
from .contracts import LogSource
from .local_file import LocalFileSource
from .ssh import SSHRemoteSource
from .stdin_source import StdinSource
from ..core.exceptions import ConfigurationError


class LogSourceFactory:
    """
    Factory for creating log source instances from source identifiers.

    Supports:
    - Standard input: "-" or "stdin://"
    - Local files: "/path/to/file.log" or "file:///path/to/file.log"
    - SSH remote: "ssh://user@host:port/path/to/file.log?sudo=true"
    - Future: journald:, tcp: sources

    Usage:
        source = LogSourceFactory.create("/var/log/syslog")
        entries = source.read(max_lines=1000)
        source.close()
    """

    @classmethod
    def create(cls, source_identifier: str, **kwargs) -> LogSource:
        """
        Create log source instance from identifier.

        Args:
            source_identifier: Source identifier string
                - "-" -> StdinSource (standard input)
                - "stdin://" -> StdinSource
                - "/path/to/file.log" -> LocalFileSource
                - "file:///path/to/file.log" -> LocalFileSource
                - "ssh://user@host:port/path?sudo=true" -> SSHRemoteSource
            **kwargs: Additional keyword arguments passed to source constructor

        Returns:
            Concrete LogSource instance

        Raises:
            ConfigurationError: If source identifier is invalid or unsupported

        Example:
            >>> source = LogSourceFactory.create("/var/log/syslog")
            >>> isinstance(source, LogSource)
            True
            >>> source = LogSourceFactory.create("ssh://ubuntu@web01/var/log/nginx/access.log")
            >>> isinstance(source, SSHRemoteSource)
            True
            >>> source = LogSourceFactory.create("-")
            >>> isinstance(source, StdinSource)
            True
        """
        if not source_identifier or not source_identifier.strip():
            raise ConfigurationError("Source identifier cannot be empty")

        # Handle standard input (stdin)
        if source_identifier == "-" or source_identifier.startswith("stdin://"):
            return StdinSource(**kwargs)

        # Handle SSH remote sources
        if source_identifier.startswith("ssh://"):
            return cls._create_ssh_source(source_identifier, **kwargs)

        # Remove file:// prefix if present
        if source_identifier.startswith("file://"):
            source_identifier = source_identifier[7:]

        # Default: Treat as local file path
        try:
            return LocalFileSource(source_identifier, **kwargs)
        except Exception as e:
            raise ConfigurationError(
                f"Failed to create log source from '{source_identifier}': {str(e)}"
            )

    @classmethod
    def _normalize_hostname(cls, hostname: str) -> str:
        """
        Normalize hostname for environment variable lookup.

        Converts hostname to uppercase and replaces dashes/dots with underscores.
        Removes common domain suffixes.

        Args:
            hostname: Original hostname (e.g., "web-server-01.example.com")

        Returns:
            Normalized hostname (e.g., "WEB_SERVER_01")

        Example:
            >>> LogSourceFactory._normalize_hostname("web-server-01.example.com")
            'WEB_SERVER_01'
        """
        # Remove common domain suffixes
        hostname_base = hostname.split('.')[0]

        # Replace dashes and dots with underscores, convert to uppercase
        normalized = re.sub(r'[-.]', '_', hostname_base).upper()

        return normalized

    @classmethod
    def _get_ssh_sudo_password(cls, hostname: str, use_sudo: bool) -> Optional[str]:
        """
        Get SSH sudo password from environment variables.

        Looks for hostname-specific password first, then falls back to default.

        Environment variable precedence:
        1. SSH_SUDO_PASSWORD_<NORMALIZED_HOSTNAME>
        2. SSH_SUDO_PASSWORD_DEFAULT

        Args:
            hostname: Remote server hostname
            use_sudo: Whether sudo is enabled

        Returns:
            Sudo password or None

        Example:
            >>> # With SSH_SUDO_PASSWORD_WEB_SERVER_01 set
            >>> LogSourceFactory._get_ssh_sudo_password("web-server-01.example.com", True)
            'specific_password'
        """
        if not use_sudo:
            return None

        # Try hostname-specific password
        normalized_hostname = cls._normalize_hostname(hostname)
        specific_key = f"SSH_SUDO_PASSWORD_{normalized_hostname}"
        sudo_password = os.getenv(specific_key)

        # Fall back to default password
        if not sudo_password:
            sudo_password = os.getenv("SSH_SUDO_PASSWORD_DEFAULT")

        return sudo_password

    @classmethod
    def _create_ssh_source(cls, uri: str, **kwargs) -> SSHRemoteSource:
        """
        Create SSH remote source from URI.

        Args:
            uri: SSH URI in format: ssh://user@host:port/path/to/file.log?sudo=true
            **kwargs: Override parameters from URI

        Returns:
            SSHRemoteSource instance

        Raises:
            ConfigurationError: If URI is malformed

        Example:
            >>> source = LogSourceFactory._create_ssh_source("ssh://ubuntu@web01:22/var/log/syslog")
        """
        try:
            parsed = urlparse(uri)

            if parsed.scheme != "ssh":
                raise ConfigurationError(f"Invalid SSH URI scheme: {parsed.scheme}")

            # Extract components
            username = kwargs.get('username', parsed.username or "ubuntu")
            host = parsed.hostname
            port = kwargs.get('port', parsed.port or 22)
            log_path = parsed.path.lstrip('/') if parsed.path else None

            if not host:
                raise ConfigurationError("SSH URI must include hostname")
            if not log_path:
                raise ConfigurationError("SSH URI must include log path")

            # Parse query parameters
            query_params = parse_qs(parsed.query)
            use_sudo = kwargs.get('use_sudo', query_params.get('sudo', ['false'])[0].lower() == 'true')

            # Load SSH configuration from environment variables
            # Explicit kwargs override environment variables
            ssh_key_path = kwargs.get('ssh_key_path') or os.getenv('SSH_KEY_PATH')
            sudo_password = kwargs.get('sudo_password') or cls._get_ssh_sudo_password(host, use_sudo)
            timeout = kwargs.get('timeout') or int(os.getenv('SSH_TIMEOUT', '30'))

            # Create SSH source
            return SSHRemoteSource(
                host=host,
                log_path=f"/{log_path}",
                username=username,
                port=port,
                ssh_key_path=ssh_key_path,
                use_sudo=use_sudo,
                sudo_password=sudo_password,
                timeout=timeout,
                **{k: v for k, v in kwargs.items() if k not in ['username', 'port', 'use_sudo', 'ssh_key_path', 'sudo_password', 'timeout']}
            )

        except Exception as e:
            if isinstance(e, ConfigurationError):
                raise
            raise ConfigurationError(
                f"Failed to parse SSH URI '{uri}': {str(e)}"
            )
