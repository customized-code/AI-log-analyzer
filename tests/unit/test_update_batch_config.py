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

"""Tests for batch configuration updater script."""

import pytest
import tempfile
from pathlib import Path
from typing import Dict, Any

# Module will be created during GREEN phase
# from scripts.update_batch_config import BatchConfigUpdater, LogSourceValidator


@pytest.mark.unit
class TestBatchConfigUpdater:
    """Test BatchConfigUpdater loads model config and updates batch config."""

    def test_load_model_config_from_llm_models_yaml(self, tmp_path):
        """
        BatchConfigUpdater should load model configuration from llm_models.yaml.

        RED TEST: This will fail because BatchConfigUpdater doesn't exist yet.
        """
        from scripts.update_batch_config import BatchConfigUpdater

        # Create minimal llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        description: GPT-4o
        recommended: true
        context_window: 128000
        max_output_tokens: 4096
  Author:
    provider: Author
    default_model: Author-3-5-sonnet-20241022
    models:
      - name: Author-3-5-sonnet-20241022
        description: Author 3.5 Sonnet
        recommended: true
        context_window: 200000
        max_output_tokens: 8192
""")

        updater = BatchConfigUpdater(model_config_path=str(models_file))
        model_config = updater.load_model_config()

        # Verify model config loaded
        assert model_config is not None
        assert "openai" in model_config.providers
        assert "Author" in model_config.providers
        assert model_config.providers["openai"].default_model == "gpt-4o"
        assert model_config.providers["Author"].default_model == "Author-3-5-sonnet-20241022"

    def test_update_batch_config_with_openai_defaults(self, tmp_path):
        """
        BatchConfigUpdater should update batch config with OpenAI defaults from llm_models.yaml.

        RED TEST: Will fail - implementation doesn't exist.
        """
        from scripts.update_batch_config import BatchConfigUpdater

        # Create llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        description: GPT-4o
        recommended: true
        context_window: 128000
        max_output_tokens: 4096
""")

        # Create batch config WITHOUT model details
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai
  api_key: test-key

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        updater = BatchConfigUpdater(model_config_path=str(models_file))
        updated_config = updater.update_batch_config(str(batch_file))

        # Verify model defaults applied
        assert updated_config["llm"]["provider"] == "openai"
        assert updated_config["llm"]["model"] == "gpt-4o"
        assert updated_config["llm"]["max_tokens"] == 4096
        assert updated_config["llm"]["timeout"] == 60  # Default timeout
        assert updated_config["llm"]["api_key"] == "test-key"  # Preserved

    def test_update_batch_config_with_Author_defaults(self, tmp_path):
        """
        BatchConfigUpdater should update batch config with Author defaults.

        RED TEST: Will fail - implementation doesn't exist.
        """
        from scripts.update_batch_config import BatchConfigUpdater

        # Create llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  Author:
    provider: Author
    default_model: Author-3-5-sonnet-20241022
    models:
      - name: Author-3-5-sonnet-20241022
        description: Author 3.5 Sonnet
        recommended: true
        context_window: 200000
        max_output_tokens: 8192
""")

        # Create batch config with Author provider
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: Author
  api_key: test-key

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        updater = BatchConfigUpdater(model_config_path=str(models_file))
        updated_config = updater.update_batch_config(str(batch_file))

        # Verify Author defaults applied
        assert updated_config["llm"]["provider"] == "Author"
        assert updated_config["llm"]["model"] == "Author-3-5-sonnet-20241022"
        assert updated_config["llm"]["max_tokens"] == 8192

    def test_preserve_existing_model_if_specified(self, tmp_path):
        """
        BatchConfigUpdater should preserve explicit model if already specified.

        RED TEST: Will fail - implementation doesn't exist.
        """
        from scripts.update_batch_config import BatchConfigUpdater

        # Create llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        description: GPT-4o
      - name: gpt-4-turbo
        description: GPT-4 Turbo
        context_window: 128000
        max_output_tokens: 4096
""")

        # Create batch config WITH explicit model
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai
  api_key: test-key
  model: gpt-4-turbo  # Explicit override

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        updater = BatchConfigUpdater(model_config_path=str(models_file))
        updated_config = updater.update_batch_config(str(batch_file))

        # Verify explicit model preserved
        assert updated_config["llm"]["model"] == "gpt-4-turbo"
        assert updated_config["llm"]["max_tokens"] == 4096  # From gpt-4-turbo

    def test_write_updated_config_to_file(self, tmp_path):
        """
        BatchConfigUpdater should write updated config back to file.

        RED TEST: Will fail - implementation doesn't exist.
        """
        from scripts.update_batch_config import BatchConfigUpdater

        # Create llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        context_window: 128000
        max_output_tokens: 4096
""")

        # Create batch config
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai
  api_key: test-key

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        updater = BatchConfigUpdater(model_config_path=str(models_file))
        updater.update_and_save(str(batch_file), str(batch_file))

        # Read updated file
        import yaml
        with open(batch_file, 'r') as f:
            updated = yaml.safe_load(f)

        # Verify changes persisted
        assert updated["llm"]["model"] == "gpt-4o"
        assert updated["llm"]["max_tokens"] == 4096


@pytest.mark.unit
class TestLogSourceValidator:
    """Test LogSourceValidator validates log source syntax."""

    def test_validate_local_file_source(self):
        """
        LogSourceValidator should validate local file path syntax.

        RED TEST: Will fail - LogSourceValidator doesn't exist yet.
        """
        from scripts.update_batch_config import LogSourceValidator

        validator = LogSourceValidator()

        source = {
            "name": "app-logs",
            "path": "/var/log/app/application.log"
        }

        result = validator.validate_source(source)
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_validate_ssh_source_with_valid_uri(self):
        """
        LogSourceValidator should validate SSH URI syntax.

        RED TEST: Will fail - LogSourceValidator doesn't exist yet.
        """
        from scripts.update_batch_config import LogSourceValidator

        validator = LogSourceValidator()

        source = {
            "name": "web-logs",
            "path": "ssh://ansible@web01.example.com/var/log/nginx/access.log"
        }

        result = validator.validate_source(source)
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_validate_ssh_source_with_sudo_and_port(self):
        """
        LogSourceValidator should validate SSH URI with sudo and custom port.

        RED TEST: Will fail - LogSourceValidator doesn't exist yet.
        """
        from scripts.update_batch_config import LogSourceValidator

        validator = LogSourceValidator()

        source = {
            "name": "system-logs",
            "path": "ssh://ansible@web01:2222/var/log/syslog?sudo=true"
        }

        result = validator.validate_source(source)
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_detect_invalid_ssh_uri_missing_user(self):
        """
        LogSourceValidator should detect SSH URI missing username.

        RED TEST: Will fail - LogSourceValidator doesn't exist yet.
        """
        from scripts.update_batch_config import LogSourceValidator

        validator = LogSourceValidator()

        source = {
            "name": "bad-ssh",
            "path": "ssh://web01/var/log/syslog"  # Missing user@
        }

        result = validator.validate_source(source)
        assert result.is_valid is False
        assert any("username" in err.lower() for err in result.errors)

    def test_detect_missing_required_fields(self):
        """
        LogSourceValidator should detect missing required fields (name, path).

        RED TEST: Will fail - LogSourceValidator doesn't exist yet.
        """
        from scripts.update_batch_config import LogSourceValidator

        validator = LogSourceValidator()

        # Missing 'name'
        source1 = {"path": "/var/log/test.log"}
        result1 = validator.validate_source(source1)
        assert result1.is_valid is False
        assert any("name" in err.lower() for err in result1.errors)

        # Missing 'path'
        source2 = {"name": "test-logs"}
        result2 = validator.validate_source(source2)
        assert result2.is_valid is False
        assert any("path" in err.lower() for err in result2.errors)

    def test_validate_filters_syntax(self):
        """
        LogSourceValidator should validate filter syntax.

        RED TEST: Will fail - LogSourceValidator doesn't exist yet.
        """
        from scripts.update_batch_config import LogSourceValidator

        validator = LogSourceValidator()

        source = {
            "name": "filtered-logs",
            "path": "/var/log/app.log",
            "filters": [
                {
                    "type": "regex",
                    "include_patterns": ["ERROR", "CRITICAL"]
                },
                {
                    "type": "line_range",
                    "first_n": 1000
                }
            ]
        }

        result = validator.validate_source(source)
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_detect_invalid_filter_type(self):
        """
        LogSourceValidator should detect invalid filter types.

        RED TEST: Will fail - LogSourceValidator doesn't exist yet.
        """
        from scripts.update_batch_config import LogSourceValidator

        validator = LogSourceValidator()

        source = {
            "name": "bad-filter",
            "path": "/var/log/app.log",
            "filters": [
                {
                    "type": "invalid_filter_type"
                }
            ]
        }

        result = validator.validate_source(source)
        assert result.is_valid is False
        assert any("filter type" in err.lower() for err in result.errors)

    def test_validate_all_sources_in_batch_config(self, tmp_path):
        """
        LogSourceValidator should validate all sources in batch config.

        RED TEST: Will fail - LogSourceValidator doesn't exist yet.
        """
        from scripts.update_batch_config import LogSourceValidator

        # Create batch config with multiple sources
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai
  api_key: test-key

logs:
  sources:
    - name: app-logs
      path: /var/log/app.log
    - name: web-logs
      path: ssh://ansible@web01/var/log/nginx/access.log
    - name: bad-logs
      path: ssh://web01/var/log/syslog  # Missing user
""")

        validator = LogSourceValidator()
        results = validator.validate_batch_config(str(batch_file))

        # Should have 3 results: 2 valid, 1 invalid
        assert len(results) == 3
        assert sum(1 for r in results if r.is_valid) == 2
        assert sum(1 for r in results if not r.is_valid) == 1


@pytest.mark.unit
class TestCLIInterface:
    """Test CLI interface for update-batch-model.py script."""

    def test_cli_update_batch_config(self, tmp_path):
        """
        CLI should accept batch config path and update it.

        RED TEST: Will fail - CLI doesn't exist yet.
        """
        from scripts.update_batch_config import main

        # Create llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        context_window: 128000
        max_output_tokens: 4096
""")

        # Create batch config
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai
  api_key: test-key

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        # Run CLI
        exit_code = main([
            "--batch-config", str(batch_file),
            "--model-config", str(models_file)
        ])

        assert exit_code == 0

        # Verify file updated
        import yaml
        with open(batch_file, 'r') as f:
            updated = yaml.safe_load(f)
        assert updated["llm"]["model"] == "gpt-4o"

    def test_cli_validate_only_mode(self, tmp_path):
        """
        CLI should support --validate-only mode that doesn't modify files.

        RED TEST: Will fail - CLI doesn't exist yet.
        """
        from scripts.update_batch_config import main

        # Create batch config with invalid source
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai
  api_key: test-key

logs:
  sources:
    - name: bad-ssh
      path: ssh://web01/var/log/syslog  # Missing user
""")

        # Run CLI in validate-only mode
        exit_code = main([
            "--batch-config", str(batch_file),
            "--validate-only"
        ])

        # Should fail validation
        assert exit_code != 0

    def test_cli_dry_run_mode(self, tmp_path):
        """
        CLI should support --dry-run to preview changes without writing.

        RED TEST: Will fail - CLI doesn't exist yet.
        """
        from scripts.update_batch_config import main
        import yaml

        # Create llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        max_output_tokens: 4096
""")

        # Create batch config
        batch_file = tmp_path / "batch.yaml"
        original_content = """
llm:
  provider: openai
  api_key: test-key

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
"""
        batch_file.write_text(original_content)

        # Run CLI in dry-run mode
        exit_code = main([
            "--batch-config", str(batch_file),
            "--model-config", str(models_file),
            "--dry-run"
        ])

        assert exit_code == 0

        # Verify file NOT modified
        with open(batch_file, 'r') as f:
            content = f.read()
        assert content.strip() == original_content.strip()


@pytest.mark.unit
class TestBatchConfigUpdaterAPIKeyRemoval:
    """
    Test BatchConfigUpdater removes api_key field and supports .env fallback.

    RED PHASE: These tests extend existing functionality with security migration.
    """

    # =========================================================================
    # API Key Removal Tests (5 tests)
    # =========================================================================

    def test_removes_api_key_from_llm_section_when_present(self, tmp_path):
        """
        RED TEST: BatchConfigUpdater should remove api_key field from YAML.

        Security migration: API keys should not be stored in YAML files.
        """
        from scripts.update_batch_config import BatchConfigUpdater

        # Create llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        max_output_tokens: 4096
""")

        # Create batch config WITH api_key
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai
  api_key: sk-should-be-removed-12345
  model: gpt-4o

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        updater = BatchConfigUpdater(model_config_path=str(models_file))
        updated_config = updater.update_batch_config(str(batch_file))

        # API key should be REMOVED
        assert "api_key" not in updated_config["llm"]

    def test_preserves_other_llm_fields_when_removing_api_key(self, tmp_path):
        """
        RED TEST: Removing api_key should preserve all other LLM config fields.
        """
        from scripts.update_batch_config import BatchConfigUpdater

        # Create llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        max_output_tokens: 4096
""")

        # Create batch config with api_key and other fields
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai
  api_key: sk-should-be-removed
  model: gpt-4o
  temperature: 0.5
  timeout: 120

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        updater = BatchConfigUpdater(model_config_path=str(models_file))
        updated_config = updater.update_batch_config(str(batch_file))

        # API key removed, other fields preserved
        assert "api_key" not in updated_config["llm"]
        assert updated_config["llm"]["provider"] == "openai"
        assert updated_config["llm"]["model"] == "gpt-4o"
        assert updated_config["llm"]["temperature"] == 0.5
        assert updated_config["llm"]["timeout"] == 120

    def test_does_not_error_if_api_key_already_absent(self, tmp_path):
        """
        RED TEST: Should work fine if api_key already absent (idempotent).
        """
        from scripts.update_batch_config import BatchConfigUpdater

        # Create llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        max_output_tokens: 4096
""")

        # Create batch config WITHOUT api_key (already migrated)
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        updater = BatchConfigUpdater(model_config_path=str(models_file))
        updated_config = updater.update_batch_config(str(batch_file))

        # Should not error, api_key still absent
        assert "api_key" not in updated_config["llm"]
        assert updated_config["llm"]["model"] == "gpt-4o"

    def test_dry_run_shows_api_key_removal_in_preview(self, tmp_path, capsys):
        """
        RED TEST: Dry-run mode should show api_key removal in preview output.
        """
        from scripts.update_batch_config import main

        # Create llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        max_output_tokens: 4096
""")

        # Create batch config WITH api_key
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai
  api_key: sk-should-be-removed-in-preview

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        # Run in dry-run mode
        exit_code = main([
            "--batch-config", str(batch_file),
            "--model-config", str(models_file),
            "--dry-run"
        ])

        assert exit_code == 0

        # Capture output
        captured = capsys.readouterr()

        # Preview should NOT show api_key
        assert "api_key" not in captured.out

        # Original file should still have api_key (dry-run doesn't modify)
        import yaml
        with open(batch_file, 'r') as f:
            original = yaml.safe_load(f)
        assert "api_key" in original["llm"]

    def test_validate_only_mode_ignores_api_key_field(self, tmp_path):
        """
        RED TEST: Validate-only mode should not care about api_key field.

        Validation is about log source syntax, not API key presence.
        """
        from scripts.update_batch_config import main

        # Create batch config with api_key
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai
  api_key: sk-validation-should-ignore-this

logs:
  sources:
    - name: valid-logs
      path: /var/log/test.log
""")

        # Run in validate-only mode
        exit_code = main([
            "--batch-config", str(batch_file),
            "--validate-only"
        ])

        # Should succeed (valid log sources)
        assert exit_code == 0

    # =========================================================================
    # .env Fallback Support Tests (4 tests)
    # =========================================================================

    def test_reads_provider_from_env_if_not_in_yaml(self, tmp_path, monkeypatch):
        """
        RED TEST: Should read LLM_PROVIDER from .env if not in YAML.
        """
        from scripts.update_batch_config import BatchConfigUpdater

        # Set environment variable
        monkeypatch.setenv("LLM_PROVIDER", "Author")

        # Create llm_models.yaml with both providers
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        max_output_tokens: 4096
  Author:
    provider: Author
    default_model: Author-3-5-sonnet-20241022
    models:
      - name: Author-3-5-sonnet-20241022
        max_output_tokens: 8192
""")

        # Create batch config WITHOUT provider
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  # Provider not specified - should use LLM_PROVIDER env var

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        updater = BatchConfigUpdater(model_config_path=str(models_file))
        updated_config = updater.update_batch_config(str(batch_file))

        # Should use provider from env
        assert updated_config["llm"]["provider"] == "Author"
        assert updated_config["llm"]["model"] == "Author-3-5-sonnet-20241022"

    def test_reads_model_from_provider_specific_env_var(self, tmp_path, monkeypatch):
        """
        RED TEST: Should read model from OPENAI_MODEL or Author_MODEL env var.
        """
        from scripts.update_batch_config import BatchConfigUpdater

        # Set model via environment variable
        monkeypatch.setenv("OPENAI_MODEL", "gpt-4-turbo")

        # Create llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        max_output_tokens: 4096
      - name: gpt-4-turbo
        max_output_tokens: 4096
""")

        # Create batch config without model
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai
  # Model not specified - should use OPENAI_MODEL env var

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        updater = BatchConfigUpdater(model_config_path=str(models_file))
        updated_config = updater.update_batch_config(str(batch_file))

        # Should use model from env
        assert updated_config["llm"]["model"] == "gpt-4-turbo"

    def test_env_var_precedence_yaml_overrides_env(self, tmp_path, monkeypatch):
        """
        RED TEST: YAML values should override .env values (YAML has higher precedence).
        """
        from scripts.update_batch_config import BatchConfigUpdater

        # Set env vars
        monkeypatch.setenv("LLM_PROVIDER", "Author")
        monkeypatch.setenv("OPENAI_MODEL", "gpt-3.5-turbo")

        # Create llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        max_output_tokens: 4096
      - name: gpt-4-turbo
        max_output_tokens: 4096
""")

        # Create batch config with explicit values
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai
  model: gpt-4-turbo

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        updater = BatchConfigUpdater(model_config_path=str(models_file))
        updated_config = updater.update_batch_config(str(batch_file))

        # YAML should override env
        assert updated_config["llm"]["provider"] == "openai"  # Not Author from env
        assert updated_config["llm"]["model"] == "gpt-4-turbo"  # Not gpt-3.5-turbo from env

    def test_loads_dotenv_before_reading_env_vars(self, tmp_path, monkeypatch):
        """
        RED TEST: Should call load_dotenv() to load .env file before reading env vars.
        """
        from scripts.update_batch_config import BatchConfigUpdater
        from unittest.mock import patch, MagicMock

        # Create llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        max_output_tokens: 4096
""")

        # Create batch config
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        # Mock load_dotenv to verify it's called
        with patch('scripts.update_batch_config.load_dotenv') as mock_load_dotenv:
            updater = BatchConfigUpdater(model_config_path=str(models_file))
            updater.update_batch_config(str(batch_file))

            # load_dotenv should have been called
            mock_load_dotenv.assert_called_once()

    def test_writes_provider_field_from_env_to_yaml(self, tmp_path, monkeypatch):
        """
        RED TEST: Should write provider field to YAML when read from .env.

        This ensures that when provider comes from LLM_PROVIDER env var,
        it gets persisted in the batch.yaml file for visibility.
        """
        from scripts.update_batch_config import BatchConfigUpdater
        import yaml

        # Set environment variables (override any from .env file)
        monkeypatch.setenv("LLM_PROVIDER", "Author")
        monkeypatch.setenv("Author_MODEL", "")  # Clear to use default
        monkeypatch.setenv("OPENAI_MODEL", "")  # Clear to use default

        # Create llm_models.yaml with both providers
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        description: GPT-4o
        recommended: true
        context_window: 128000
        max_output_tokens: 4096
  Author:
    provider: Author
    default_model: Author-3-5-sonnet-20241022
    models:
      - name: Author-3-5-sonnet-20241022
        description: Author 3.5 Sonnet
        recommended: true
        context_window: 200000
        max_output_tokens: 8192
""")

        # Create batch config WITHOUT provider field
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  temperature: 0.0

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        updater = BatchConfigUpdater(model_config_path=str(models_file))
        updated_config = updater.update_batch_config(str(batch_file))

        # Should include provider in returned config
        assert updated_config["llm"]["provider"] == "Author"
        assert updated_config["llm"]["model"] == "Author-3-5-sonnet-20241022"
        assert updated_config["llm"]["max_tokens"] == 8192

        # Write to file and verify provider is persisted
        with open(batch_file, 'w') as f:
            yaml.dump(updated_config, f)

        # Read back from file
        with open(batch_file, 'r') as f:
            saved_config = yaml.safe_load(f)

        # Provider should be in the saved file
        assert "provider" in saved_config["llm"]
        assert saved_config["llm"]["provider"] == "Author"

    # =========================================================================
    # Integration Tests (3 tests)
    # =========================================================================

    def test_api_key_removal_combined_with_model_update(self, tmp_path):
        """
        RED TEST: API key removal should work alongside model updates.
        """
        from scripts.update_batch_config import BatchConfigUpdater

        # Create llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        max_output_tokens: 4096
""")

        # Create batch config with api_key but no model
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai
  api_key: sk-old-key-to-remove

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        updater = BatchConfigUpdater(model_config_path=str(models_file))
        updated_config = updater.update_batch_config(str(batch_file))

        # Both operations should work
        assert "api_key" not in updated_config["llm"]  # Removed
        assert updated_config["llm"]["model"] == "gpt-4o"  # Added

    def test_preserves_explicit_model_and_removes_api_key(self, tmp_path):
        """
        RED TEST: Should preserve explicit model while removing api_key.
        """
        from scripts.update_batch_config import BatchConfigUpdater

        # Create llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        max_output_tokens: 4096
      - name: gpt-4-turbo
        max_output_tokens: 4096
""")

        # Create batch config with explicit model and api_key
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai
  api_key: sk-to-remove
  model: gpt-4-turbo

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        updater = BatchConfigUpdater(model_config_path=str(models_file))
        updated_config = updater.update_batch_config(str(batch_file))

        # Remove api_key, preserve explicit model
        assert "api_key" not in updated_config["llm"]
        assert updated_config["llm"]["model"] == "gpt-4-turbo"  # Preserved

    def test_update_and_save_writes_yaml_without_api_key(self, tmp_path):
        """
        RED TEST: update_and_save() should write YAML file without api_key.
        """
        from scripts.update_batch_config import BatchConfigUpdater
        import yaml

        # Create llm_models.yaml
        models_file = tmp_path / "llm_models.yaml"
        models_file.write_text("""
version: "1.0.0"
providers:
  openai:
    provider: openai
    default_model: gpt-4o
    models:
      - name: gpt-4o
        max_output_tokens: 4096
""")

        # Create batch config with api_key
        batch_file = tmp_path / "batch.yaml"
        batch_file.write_text("""
llm:
  provider: openai
  api_key: sk-will-be-removed-from-file

logs:
  sources:
    - name: test-logs
      path: /var/log/test.log
""")

        updater = BatchConfigUpdater(model_config_path=str(models_file))
        updater.update_and_save(str(batch_file), str(batch_file))

        # Read saved file
        with open(batch_file, 'r') as f:
            saved_config = yaml.safe_load(f)

        # File should not contain api_key
        assert "api_key" not in saved_config["llm"]
        assert saved_config["llm"]["model"] == "gpt-4o"
