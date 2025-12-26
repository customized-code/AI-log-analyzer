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
Tests for batch command CLI --api-key argument.

RED PHASE: These tests verify the batch command accepts --api-key flag
and passes it correctly to BatchProcessor.
"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock
from argparse import Namespace


@pytest.mark.unit
class TestBatchCommandCLIArguments:
    """Test batch command CLI accepts --api-key argument."""

    @pytest.fixture
    def minimal_batch_config(self, tmp_path):
        """Create minimal batch config for testing."""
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

    # =========================================================================
    # Argument Parsing Tests (4 tests)
    # =========================================================================

    def test_batch_command_accepts_api_key_flag(self):
        """
        RED TEST: Batch command parser should accept --api-key argument.
        """
        from src.log_analyzer.cli.main import create_parser

        parser = create_parser()

        # Parse with --api-key flag
        args = parser.parse_args([
            "batch",
            "config.yaml",
            "--api-key",
            "sk-test-key-12345"
        ])

        assert args.command == "batch"
        assert args.api_key == "sk-test-key-12345"

    def test_batch_command_api_key_flag_optional(self):
        """
        RED TEST: --api-key flag should be optional (can run without it).
        """
        from src.log_analyzer.cli.main import create_parser

        parser = create_parser()

        # Parse WITHOUT --api-key flag
        args = parser.parse_args([
            "batch",
            "config.yaml"
        ])

        assert args.command == "batch"
        # api_key should be None or not set when not provided
        assert not hasattr(args, 'api_key') or args.api_key is None

    def test_api_key_passed_to_batch_processor_constructor(
        self, minimal_batch_config, monkeypatch
    ):
        """
        RED TEST: CLI should pass --api-key value to BatchProcessor constructor.
        """
        import sys
        import importlib
        from unittest.mock import patch

        # Force import the main module (not the main function)
        main_module_name = 'src.log_analyzer.cli.main'
        if main_module_name in sys.modules:
            main_module = sys.modules[main_module_name]
        else:
            main_module = importlib.import_module(main_module_name)

        with patch.object(main_module, 'BatchProcessor') as mock_processor_class:
            # Setup mock
            mock_processor_instance = MagicMock()
            mock_processor_class.return_value = mock_processor_instance
            mock_processor_instance.process_and_output.return_value = 0

            # Create args object with api_key
            args = Namespace(
                config_file=minimal_batch_config,
                api_key="sk-cli-key-99999"
            )

            # Call command_batch
            main_module.command_batch(args)

            # Verify BatchProcessor was called with cli_api_key
            mock_processor_class.assert_called_once_with(
                minimal_batch_config,
                cli_api_key="sk-cli-key-99999"
            )

    def test_help_text_describes_api_key_precedence(self):
        """
        RED TEST: Help text should mention precedence and .env usage.
        """
        from src.log_analyzer.cli.main import create_parser

        parser = create_parser()

        # Get help text for batch command
        batch_subparser = None
        for action in parser._subparsers._actions:
            if hasattr(action, 'choices') and action.choices:
                batch_subparser = action.choices.get('batch')
                if batch_subparser:
                    break

        assert batch_subparser is not None, "Batch subparser not found"

        # Find --api-key argument
        api_key_action = None
        for action in batch_subparser._actions:
            if '--api-key' in action.option_strings:
                api_key_action = action
                break

        assert api_key_action is not None, "--api-key argument not found"
        assert api_key_action.help is not None, "No help text for --api-key"

        # Help should mention YAML or environment
        help_text = api_key_action.help.lower()
        assert "yaml" in help_text or "environment" in help_text or "override" in help_text

    # =========================================================================
    # Integration with Command Handler Tests (3 tests)
    # =========================================================================

    def test_command_batch_uses_cli_api_key_if_provided(
        self, minimal_batch_config, monkeypatch
    ):
        """
        RED TEST: command_batch should use CLI api_key when provided.
        """
        import sys
        import importlib
        from unittest.mock import patch

        # Set env var (should be overridden by CLI)
        monkeypatch.setenv("OPENAI_API_KEY", "env-key-should-be-ignored")

        # Force import the main module (not the main function)
        main_module_name = 'src.log_analyzer.cli.main'
        if main_module_name in sys.modules:
            main_module = sys.modules[main_module_name]
        else:
            main_module = importlib.import_module(main_module_name)

        with patch.object(main_module, 'BatchProcessor') as mock_processor_class:
            # Setup mock
            mock_processor_instance = MagicMock()
            mock_processor_class.return_value = mock_processor_instance
            mock_processor_instance.process_and_output.return_value = 0

            args = Namespace(
                config_file=minimal_batch_config,
                api_key="sk-cli-override-key"
            )

            exit_code = main_module.command_batch(args)

            # Should pass CLI key to processor
            mock_processor_class.assert_called_once()
            call_args = mock_processor_class.call_args
            assert call_args[1]['cli_api_key'] == "sk-cli-override-key"
            assert exit_code == 0

    def test_command_batch_uses_env_api_key_if_no_cli_flag(
        self, minimal_batch_config, monkeypatch
    ):
        """
        RED TEST: command_batch should allow env var to work when no CLI flag.
        """
        import sys
        import importlib
        from unittest.mock import patch

        # Set env var
        monkeypatch.setenv("OPENAI_API_KEY", "env-key-from-dotenv")

        # Force import the main module (not the main function)
        main_module_name = 'src.log_analyzer.cli.main'
        if main_module_name in sys.modules:
            main_module = sys.modules[main_module_name]
        else:
            main_module = importlib.import_module(main_module_name)

        with patch.object(main_module, 'BatchProcessor') as mock_processor_class:
            # Setup mock
            mock_processor_instance = MagicMock()
            mock_processor_class.return_value = mock_processor_instance
            mock_processor_instance.process_and_output.return_value = 0

            args = Namespace(
                config_file=minimal_batch_config,
                api_key=None  # No CLI flag provided
            )

            exit_code = main_module.command_batch(args)

            # Should pass None (let processor use env var)
            mock_processor_class.assert_called_once()
            call_args = mock_processor_class.call_args
            assert call_args[1]['cli_api_key'] is None
            assert exit_code == 0

    def test_command_batch_error_message_when_no_api_key(
        self, minimal_batch_config, monkeypatch
    ):
        """
        RED TEST: Should get clear error when no API key in any source.
        """
        from src.log_analyzer.cli.main import command_batch
        from src.log_analyzer.core.exceptions import ConfigurationError

        # Clear environment variables (prevents load_dotenv from loading real .env)
        monkeypatch.setenv("OPENAI_API_KEY", "")
        monkeypatch.setenv("Author_API_KEY", "")

        # Don't set env var, don't provide CLI flag
        # YAML also has no api_key (minimal_batch_config)

        args = Namespace(
            config_file=minimal_batch_config,
            api_key=None
        )

        # Should catch ConfigurationError and return non-zero exit code
        import sys
        from io import StringIO

        # Capture stderr to verify error message
        old_stderr = sys.stderr
        sys.stderr = StringIO()

        try:
            exit_code = command_batch(args)
            error_output = sys.stderr.getvalue()
        finally:
            sys.stderr = old_stderr

        # Should return error exit code
        assert exit_code == 1

        # Error output should mention API key requirement
        assert "api key" in error_output.lower() or "configuration error" in error_output.lower()
