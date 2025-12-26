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

"""Unit tests for log source factory."""

import pytest
import os
from unittest.mock import patch
from src.log_analyzer.logs.factory import LogSourceFactory
from src.log_analyzer.logs.contracts import LogSource
from src.log_analyzer.logs.local_file import LocalFileSource
from src.log_analyzer.logs.ssh import SSHRemoteSource
from src.log_analyzer.core.exceptions import ConfigurationError


@pytest.mark.unit
class TestLogSourceFactory:
    """Test log source factory"""

    @pytest.fixture
    def temp_log_file(self, tmp_path):
        """Create a temporary log file"""
        log_file = tmp_path / "test.log"
        log_file.write_text("2025-01-15 10:30:45 INFO Test message\n")
        return str(log_file)

    def test_create_local_file_source(self, temp_log_file):
        """Test creating local file source via factory"""
        source = LogSourceFactory.create(temp_log_file)

        assert isinstance(source, LogSource)
        assert isinstance(source, LocalFileSource)

    def test_create_with_file_prefix(self, temp_log_file):
        """Test factory handles file:// URI prefix"""
        source = LogSourceFactory.create(f"file://{temp_log_file}")

        assert isinstance(source, LocalFileSource)

    def test_factory_returns_interface_type(self, temp_log_file):
        """Test factory always returns LogSource interface"""
        source = LogSourceFactory.create(temp_log_file)

        # Should be LogSource instance
        assert isinstance(source, LogSource)

        # Should have interface methods
        assert hasattr(source, 'read')
        assert hasattr(source, 'name')
        assert hasattr(source, 'close')

    def test_create_with_empty_identifier(self):
        """Test error handling for empty source identifier"""
        with pytest.raises(ConfigurationError):
            LogSourceFactory.create("")

    def test_create_with_invalid_path(self):
        """Test error handling for invalid file path"""
        with pytest.raises(ConfigurationError):
            LogSourceFactory.create("/nonexistent/path/to/file.log")


@pytest.mark.unit
class TestLogSourceFactorySSHEnvConfig:
    """Test SSH source factory with environment variable configuration"""

    def test_ssh_source_loads_key_path_from_env(self):
        """Test that SSH source loads SSH_KEY_PATH from environment"""
        uri = "ssh://ansible@provisioner.customized.local/var/log/messages?sudo=true"

        with patch.dict(os.environ, {
            'SSH_KEY_PATH': '/Users/test/.ssh/id_rsa',
            'SSH_SUDO_PASSWORD_DEFAULT': 'test_password'
        }):
            # Mock SSH connection to prevent actual connection
            with patch('paramiko.SSHClient'):
                source = LogSourceFactory.create(uri)

                assert isinstance(source, SSHRemoteSource)
                assert source.ssh_key_path == '/Users/test/.ssh/id_rsa'
                assert source.sudo_password == 'test_password'
                assert source.use_sudo is True

    def test_ssh_source_loads_hostname_specific_sudo_password(self):
        """Test that SSH source loads hostname-specific sudo password"""
        uri = "ssh://ansible@provisioner.customized.local/var/log/messages?sudo=true"

        with patch.dict(os.environ, {
            'SSH_KEY_PATH': '/Users/test/.ssh/id_rsa',
            'SSH_SUDO_PASSWORD_PROVISIONER': 'specific_password',
            'SSH_SUDO_PASSWORD_DEFAULT': 'default_password'
        }):
            with patch('paramiko.SSHClient'):
                source = LogSourceFactory.create(uri)

                assert isinstance(source, SSHRemoteSource)
                # Should prefer hostname-specific password over default
                assert source.sudo_password == 'specific_password'

    def test_ssh_source_falls_back_to_default_sudo_password(self):
        """Test that SSH source falls back to default sudo password"""
        uri = "ssh://ansible@unknown-host.example.com/var/log/messages?sudo=true"

        with patch.dict(os.environ, {
            'SSH_KEY_PATH': '/Users/test/.ssh/id_rsa',
            'SSH_SUDO_PASSWORD_DEFAULT': 'default_password'
        }):
            with patch('paramiko.SSHClient'):
                source = LogSourceFactory.create(uri)

                assert isinstance(source, SSHRemoteSource)
                assert source.sudo_password == 'default_password'

    def test_ssh_source_normalizes_hostname_for_env_lookup(self):
        """Test hostname normalization: web-server-01.example.com -> WEB_SERVER_01"""
        uri = "ssh://user@web-server-01.example.com/var/log/syslog?sudo=true"

        with patch.dict(os.environ, {
            'SSH_KEY_PATH': '/Users/test/.ssh/id_rsa',
            'SSH_SUDO_PASSWORD_WEB_SERVER_01': 'web_password'
        }):
            with patch('paramiko.SSHClient'):
                source = LogSourceFactory.create(uri)

                assert isinstance(source, SSHRemoteSource)
                assert source.sudo_password == 'web_password'

    def test_ssh_source_works_without_sudo(self):
        """Test SSH source without sudo doesn't require sudo password"""
        uri = "ssh://user@host.example.com/var/log/nginx/access.log"

        with patch.dict(os.environ, {
            'SSH_KEY_PATH': '/Users/test/.ssh/id_rsa'
        }):
            with patch('paramiko.SSHClient'):
                source = LogSourceFactory.create(uri)

                assert isinstance(source, SSHRemoteSource)
                assert source.use_sudo is False
                assert source.ssh_key_path == '/Users/test/.ssh/id_rsa'
                # sudo_password can be None since sudo is not used
                assert source.sudo_password is None or source.sudo_password == ''

    def test_ssh_source_respects_explicit_parameters_over_env(self):
        """Test that explicit parameters override environment variables"""
        uri = "ssh://user@host.example.com/var/log/syslog?sudo=true"

        with patch.dict(os.environ, {
            'SSH_KEY_PATH': '/Users/test/.ssh/id_rsa',
            'SSH_SUDO_PASSWORD_DEFAULT': 'env_password'
        }):
            with patch('paramiko.SSHClient'):
                # Pass explicit parameters
                source = LogSourceFactory.create(
                    uri,
                    ssh_key_path='/custom/key/path',
                    sudo_password='explicit_password'
                )

                assert isinstance(source, SSHRemoteSource)
                # Explicit parameters should override environment
                assert source.ssh_key_path == '/custom/key/path'
                assert source.sudo_password == 'explicit_password'
