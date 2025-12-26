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
Script to update batch.yaml configuration with model settings from llm_models.yaml.

This script:
1. Loads model configuration from llm_models.yaml
2. Updates batch.yaml with appropriate provider, model, max_tokens, timeout
3. **REMOVES api_key field (migrated to .env)**
4. Supports .env fallback for provider and model
5. Validates log source syntax (local files, SSH URIs)
6. Supports dry-run and validate-only modes

Security: API keys auto-removed. Use .env instead:
  OPENAI_API_KEY=sk-proj-...
  Author_API_KEY=sk-ant-...

Usage:
    python scripts/update_batch_config.py --batch-config config/batch.yaml
    python scripts/update_batch_config.py --batch-config config/batch.yaml --dry-run
    python scripts/update_batch_config.py --batch-config config/batch.yaml --validate-only
"""

import argparse
import os
import sys
import yaml
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from urllib.parse import urlparse
from dotenv import load_dotenv

# Import existing model loader
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.log_analyzer.config.llm_models import YAMLModelLoader, LLMModelConfig


@dataclass
class ValidationResult:
    """Result of log source validation."""
    is_valid: bool
    errors: List[str]
    source_name: Optional[str] = None


class LogSourceValidator:
    """
    Validates log source configuration syntax.

    Validates:
    - Required fields (name, path)
    - Local file paths
    - SSH URI syntax (user@host:/path format, optional port and sudo)
    - Filter configuration syntax
    """

    VALID_FILTER_TYPES = {"regex", "command", "timestamp", "line_range"}

    def validate_source(self, source: Dict[str, Any]) -> ValidationResult:
        """
        Validate a single log source configuration.

        Args:
            source: Log source configuration dictionary

        Returns:
            ValidationResult with validation status and any errors
        """
        errors = []
        source_name = source.get("name", "unknown")

        # Check required fields
        if "name" not in source:
            errors.append("Missing required field: 'name'")
        if "path" not in source:
            errors.append("Missing required field: 'path'")
            return ValidationResult(is_valid=False, errors=errors, source_name=source_name)

        path = source["path"]

        # Validate SSH URI format
        if path.startswith("ssh://"):
            ssh_errors = self._validate_ssh_uri(path)
            errors.extend(ssh_errors)

        # Validate filters if present
        if "filters" in source:
            filter_errors = self._validate_filters(source["filters"])
            errors.extend(filter_errors)

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            source_name=source_name
        )

    def _validate_ssh_uri(self, uri: str) -> List[str]:
        """
        Validate SSH URI syntax.

        Expected format:
            ssh://user@host/path
            ssh://user@host:port/path
            ssh://user@host/path?sudo=true

        Args:
            uri: SSH URI string

        Returns:
            List of error messages (empty if valid)
        """
        errors = []

        try:
            parsed = urlparse(uri)

            # Check scheme
            if parsed.scheme != "ssh":
                errors.append(f"Invalid SSH URI scheme: '{parsed.scheme}' (expected 'ssh')")

            # Check username
            if not parsed.username:
                errors.append("SSH URI missing username (expected format: ssh://user@host/path)")

            # Check hostname
            if not parsed.hostname:
                errors.append("SSH URI missing hostname")

            # Check path
            if not parsed.path or parsed.path == "/":
                errors.append("SSH URI missing remote file path")

            # Validate query parameters if present
            if parsed.query:
                valid_params = {"sudo"}
                for param in parsed.query.split("&"):
                    key = param.split("=")[0]
                    if key not in valid_params:
                        errors.append(f"Invalid SSH URI query parameter: '{key}'")

        except Exception as e:
            errors.append(f"Failed to parse SSH URI: {str(e)}")

        return errors

    def _validate_filters(self, filters: List[Dict[str, Any]]) -> List[str]:
        """
        Validate filter configuration.

        Args:
            filters: List of filter configurations

        Returns:
            List of error messages (empty if valid)
        """
        errors = []

        for idx, filter_config in enumerate(filters):
            if "type" not in filter_config:
                errors.append(f"Filter {idx}: missing required field 'type'")
                continue

            filter_type = filter_config["type"]
            if filter_type not in self.VALID_FILTER_TYPES:
                errors.append(
                    f"Filter {idx}: invalid filter type '{filter_type}' "
                    f"(valid types: {', '.join(sorted(self.VALID_FILTER_TYPES))})"
                )

        return errors

    def validate_batch_config(self, batch_config_path: str) -> List[ValidationResult]:
        """
        Validate all log sources in a batch configuration file.

        Args:
            batch_config_path: Path to batch configuration YAML file

        Returns:
            List of ValidationResult for each source
        """
        with open(batch_config_path, 'r') as f:
            config = yaml.safe_load(f)

        results = []
        sources = config.get("logs", {}).get("sources", [])

        for source in sources:
            result = self.validate_source(source)
            results.append(result)

        return results


class BatchConfigUpdater:
    """
    Updates batch configuration files with model settings from llm_models.yaml.

    Features:
    - Loads model configuration using YAMLModelLoader
    - Updates batch config with default model for specified provider
    - Preserves explicit model if already specified
    - Sets max_tokens and timeout from model config
    - Preserves API key and other settings
    """

    DEFAULT_TIMEOUT = 60

    def __init__(self, model_config_path: Optional[str] = None):
        """
        Initialize BatchConfigUpdater.

        Args:
            model_config_path: Optional path to llm_models.yaml file
                             If None, uses YAMLModelLoader defaults
        """
        self.model_config_path = model_config_path
        self.model_config: Optional[LLMModelConfig] = None

    def load_model_config(self) -> LLMModelConfig:
        """
        Load model configuration from llm_models.yaml.

        Returns:
            LLMModelConfig instance

        Raises:
            FileNotFoundError: If config file not found
            yaml.YAMLError: If YAML parsing fails
        """
        loader = YAMLModelLoader(config_path=self.model_config_path)
        self.model_config = loader.load()
        return self.model_config

    def update_batch_config(self, batch_config_path: str) -> Dict[str, Any]:
        """
        Update batch configuration with model settings.

        Logic:
        1. Load .env for environment variable support
        2. Load batch config from file
        3. If model config not loaded, load it
        4. Get provider from batch config (or .env fallback)
        5. If model not specified, use default from llm_models.yaml or .env
        6. Set max_tokens from model definition
        7. Set timeout (use existing or default)
        8. **REMOVE api_key field (security migration to .env)**

        Args:
            batch_config_path: Path to batch configuration file

        Returns:
            Updated configuration dictionary
        """
        # Load .env for environment variable support
        load_dotenv()

        # Load batch config
        with open(batch_config_path, 'r') as f:
            batch_config = yaml.safe_load(f)

        # Ensure model config is loaded
        if self.model_config is None:
            self.load_model_config()

        # Get LLM configuration section
        llm_config = batch_config.get("llm", {})

        # REMOVE api_key field FIRST (security migration to .env)
        if "api_key" in llm_config:
            del llm_config["api_key"]

        # Get provider: YAML takes precedence over .env
        provider = llm_config.get("provider") or os.getenv("LLM_PROVIDER", "openai")

        # Get provider models from llm_models.yaml
        provider_models = self.model_config.get_provider_models(provider)

        if provider_models is None:
            # Provider not in model config, still save with api_key removed
            batch_config["llm"] = llm_config
            return batch_config

        # Determine which model to use: YAML > .env > default
        explicit_model = llm_config.get("model")
        env_model = os.getenv(f"{provider.upper()}_MODEL")

        if explicit_model:
            # Preserve explicit model from YAML
            model_name = explicit_model
            # Look up model definition for max_tokens
            model_def = provider_models.get_model(model_name)
        elif env_model:
            # Use model from environment variable
            model_name = env_model
            model_def = provider_models.get_model(model_name)
        else:
            # Use default model for provider
            model_name = provider_models.default_model
            model_def = provider_models.get_default_model()

        # Update configuration
        llm_config["provider"] = provider  # Persist provider (from YAML or .env)
        llm_config["model"] = model_name

        # Set max_tokens from model definition if available
        if model_def and model_def.max_output_tokens:
            llm_config["max_tokens"] = model_def.max_output_tokens

        # Set timeout if not specified
        if "timeout" not in llm_config:
            llm_config["timeout"] = self.DEFAULT_TIMEOUT

        # Update batch config (api_key already removed earlier)
        batch_config["llm"] = llm_config

        return batch_config

    def update_and_save(self, batch_config_path: str, output_path: str):
        """
        Update batch configuration and save to file.

        Args:
            batch_config_path: Path to input batch configuration file
            output_path: Path to output file (can be same as input)
        """
        updated_config = self.update_batch_config(batch_config_path)

        with open(output_path, 'w') as f:
            yaml.dump(updated_config, f, default_flow_style=False, sort_keys=False)


def main(argv: Optional[List[str]] = None) -> int:
    """
    CLI entry point for batch config updater.

    Args:
        argv: Optional command-line arguments (for testing)

    Returns:
        Exit code (0 for success, non-zero for failure)
    """
    parser = argparse.ArgumentParser(
        description="Update batch.yaml with model configuration from llm_models.yaml"
    )
    parser.add_argument(
        "--batch-config",
        required=True,
        help="Path to batch configuration YAML file"
    )
    parser.add_argument(
        "--model-config",
        default=None,
        help="Path to llm_models.yaml file (optional, defaults to config/llm_models.yaml)"
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Only validate log sources, do not update configuration"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without writing to file"
    )

    args = parser.parse_args(argv)

    # Validate-only mode
    if args.validate_only:
        print(f"Validating log sources in: {args.batch_config}")
        validator = LogSourceValidator()
        results = validator.validate_batch_config(args.batch_config)

        all_valid = True
        for result in results:
            if result.is_valid:
                print(f"✓ {result.source_name}: VALID")
            else:
                print(f"✗ {result.source_name}: INVALID")
                for error in result.errors:
                    print(f"  - {error}")
                all_valid = False

        return 0 if all_valid else 1

    # Update mode
    try:
        updater = BatchConfigUpdater(model_config_path=args.model_config)
        updated_config = updater.update_batch_config(args.batch_config)

        if args.dry_run:
            print("DRY RUN - Changes that would be made:")
            print(yaml.dump(updated_config, default_flow_style=False, sort_keys=False))
            return 0
        else:
            # Write updated config
            updater.update_and_save(args.batch_config, args.batch_config)
            print(f"Successfully updated: {args.batch_config}")
            return 0

    except FileNotFoundError as e:
        print(f"Error: File not found: {e}", file=sys.stderr)
        return 1
    except yaml.YAMLError as e:
        print(f"Error: Failed to parse YAML: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
