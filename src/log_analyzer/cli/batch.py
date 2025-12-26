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

"""Batch processing for multiple log sources."""

import os
import sys
import warnings
import yaml
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from dotenv import load_dotenv

from ..core.types import LogEntry, Hypothesis
from ..core.exceptions import ConfigurationError, LogSourceError, LLMProviderError, AnalysisError
from ..config.settings import LLMSettings, AnalysisSettings, OutputSettings
from .spinner import spinner
from ..config.filter_settings import (
    RegexFilterConfig,
    CommandFilterConfig,
    LineRangeFilterConfig,
    TimestampFilterConfig
)
from ..config.llm_models import YAMLModelLoader
from ..llm.factory import LLMProviderFactory
from ..logs.factory import LogSourceFactory
from ..logs.filters.filter_factory import FilterFactory
from ..analysis.hypothesis import HypothesisEngine
from ..output.factory import FormatterFactory


class BatchProcessor:
    """
    Process multiple log sources using YAML configuration.

    Supports:
    - Multiple log sources in single run
    - Aggregated or individual analysis
    - Combined output reports

    Example:
        >>> processor = BatchProcessor("config.yaml")
        >>> results = processor.process()
    """

    def __init__(self, config_file: str, cli_api_key: Optional[str] = None):
        """
        Initialize batch processor.

        Args:
            config_file: Path to YAML configuration file
            cli_api_key: Optional API key from CLI flag (highest precedence)

        Raises:
            ConfigurationError: If config file is invalid or missing required fields
        """
        self.config_file = config_file
        self.cli_api_key = cli_api_key
        self.config = self._load_config()
        self._validate_config()

    def _load_config(self) -> Dict[str, Any]:
        """
        Load YAML configuration from file.

        Returns:
            Configuration dictionary

        Raises:
            ConfigurationError: If file not found or YAML is invalid
        """
        config_path = Path(self.config_file)
        if not config_path.exists():
            raise ConfigurationError(f"Configuration file not found: {self.config_file}")

        try:
            with spinner("Loading configuration...", enabled=sys.stderr.isatty()):
                with open(config_path, 'r') as f:
                    config = yaml.safe_load(f)
                if not config:
                    raise ConfigurationError("Configuration file is empty")
            return config
        except yaml.YAMLError as e:
            raise ConfigurationError(f"Invalid YAML in configuration file: {str(e)}")
        except Exception as e:
            raise ConfigurationError(f"Failed to load configuration: {str(e)}")

    def _validate_config(self):
        """
        Validate required configuration fields.

        Raises:
            ConfigurationError: If required fields are missing
        """
        if 'llm' not in self.config:
            raise ConfigurationError("Missing required section: llm")

        llm_config = self.config['llm']
        if 'provider' not in llm_config:
            raise ConfigurationError("Missing required field: llm.provider")

        # API key can come from config or environment, so don't require it here
        # Model has defaults, so don't require it

    def _resolve_api_key(self, provider: str, yaml_api_key: str) -> str:
        """
        Resolve API key using three-tier precedence: CLI → YAML → .env.

        Args:
            provider: LLM provider name (e.g., 'openai', 'Author')
            yaml_api_key: API key from YAML configuration (may be empty)

        Returns:
            Resolved API key string

        Raises:
            ConfigurationError: If no valid API key found in any source
        """
        # Precedence 1: CLI flag (highest priority)
        if self.cli_api_key and self.cli_api_key.strip():
            return self.cli_api_key.strip()

        # Precedence 2: YAML (deprecated - warn user)
        if yaml_api_key and yaml_api_key.strip():
            env_var_name = f"{provider.upper()}_API_KEY"
            warnings.warn(
                f"API key in YAML is deprecated. Use {env_var_name} "
                f"environment variable or --api-key CLI flag. "
                f"Run: ./update-batch-model.py --batch-config {self.config_file}",
                DeprecationWarning,
                stacklevel=2
            )
            return yaml_api_key.strip()

        # Precedence 3: Environment variable (recommended)
        env_var_name = f"{provider.upper()}_API_KEY"
        env_api_key = os.getenv(env_var_name)
        if env_api_key and env_api_key.strip():
            return env_api_key.strip()

        # Error: No API key found in any source
        raise ConfigurationError(
            f"API key required for provider '{provider}'. Provide via:\n"
            f"  1. CLI: log-analyzer batch {self.config_file} --api-key <key>\n"
            f"  2. Environment: export {env_var_name}=<key>\n"
            f"  3. .env file: {env_var_name}=<key>"
        )

    def _build_settings(self) -> Tuple[LLMSettings, AnalysisSettings, OutputSettings]:
        """
        Build settings objects from configuration.

        If model is not specified in batch config, uses default model from llm_models.yaml
        based on the provider.

        Returns:
            Tuple of (LLMSettings, AnalysisSettings, OutputSettings)
        """
        # Load .env file for environment variable support (doesn't override existing env vars)
        load_dotenv(override=False)

        llm_config = self.config.get('llm', {})
        analysis_config = self.config.get('analysis', {})
        output_config = self.config.get('output', {})

        # Get provider
        provider = llm_config.get('provider', 'openai')

        # Get model: use explicit model from config, or load default from llm_models.yaml
        model = llm_config.get('model')
        if not model:
            with spinner("Loading model configuration...", enabled=sys.stderr.isatty()):
                # Load model configuration from llm_models.yaml
                model_loader = YAMLModelLoader()
                model_config = model_loader.load()

                # Get default model for the provider
                default_model = model_config.get_default_model(provider)
                if default_model:
                    model = default_model
                else:
                    # Fallback to hardcoded defaults if provider not in model config
                    model = 'gpt-4' if provider == 'openai' else 'Author-3-5-sonnet-20241022'

        # Resolve API key using three-tier precedence: CLI → YAML → .env
        yaml_api_key = llm_config.get('api_key', '')
        api_key = self._resolve_api_key(provider, yaml_api_key)

        llm_settings = LLMSettings(
            provider=provider,
            api_key=api_key,
            model=model,
            temperature=llm_config.get('temperature', 0.0),
            max_tokens=llm_config.get('max_tokens', 4000)
        )

        analysis_settings = AnalysisSettings(
            hypothesis_count=analysis_config.get('hypothesis_count', 3),
            confidence_threshold=analysis_config.get('confidence_threshold', 0.0),
            max_log_lines=analysis_config.get('max_log_lines', 1000)
        )

        output_settings = OutputSettings(
            format=output_config.get('format', 'text'),
            output_file=output_config.get('output_file'),
            use_color=output_config.get('use_color', True),
            verbose=output_config.get('verbose', False)
        )

        return llm_settings, analysis_settings, output_settings

    def _get_log_sources(self) -> List[Dict[str, Any]]:
        """
        Get log source configurations.

        Returns:
            List of log source configurations

        Raises:
            ConfigurationError: If no log sources configured
        """
        logs_config = self.config.get('logs', {})
        sources = logs_config.get('sources', [])

        if not sources:
            raise ConfigurationError("No log sources configured in 'logs.sources'")

        return sources

    def _parse_filter_config(self, filter_dict: Dict[str, Any]):
        """
        Parse filter configuration dictionary to Pydantic config object.

        Args:
            filter_dict: Filter configuration from YAML

        Returns:
            Pydantic filter config object (RegexFilterConfig, etc.)

        Raises:
            ConfigurationError: If filter type is unsupported or config is invalid
        """
        filter_type = filter_dict.get('type')
        if not filter_type:
            raise ConfigurationError("Filter configuration missing 'type' field")

        try:
            if filter_type == 'regex':
                return RegexFilterConfig(
                    include_patterns=filter_dict.get('include_patterns'),
                    exclude_patterns=filter_dict.get('exclude_patterns')
                )
            elif filter_type == 'command':
                return CommandFilterConfig(
                    command=filter_dict.get('command')
                )
            elif filter_type == 'line_range':
                return LineRangeFilterConfig(
                    first_n=filter_dict.get('first_n'),
                    last_n=filter_dict.get('last_n')
                )
            elif filter_type == 'timestamp':
                return TimestampFilterConfig(
                    start_time=filter_dict.get('start_time'),
                    end_time=filter_dict.get('end_time'),
                    format=filter_dict.get('format', '%Y-%m-%d %H:%M:%S')
                )
            else:
                raise ConfigurationError(f"Unsupported filter type: {filter_type}")
        except Exception as e:
            if isinstance(e, ConfigurationError):
                raise
            raise ConfigurationError(f"Invalid filter configuration: {str(e)}")

    def process(self) -> Tuple[str, List[Hypothesis], List[LogEntry], List[Dict[str, str]]]:
        """
        Process all configured log sources.

        Continues processing on errors and collects failures for reporting.

        Returns:
            Tuple of (combined_analysis, all_hypotheses, all_log_entries, failures)
            where failures is a list of dicts with keys: source_name, step, error

        Raises:
            ConfigurationError: If configuration is invalid (LLM provider init failure)
            LLMProviderError: If LLM provider health check fails (critical error)
        """
        llm_settings, analysis_settings, output_settings = self._build_settings()

        # Initialize LLM provider
        with spinner(f"Connecting to {llm_settings.provider} provider...", enabled=sys.stderr.isatty()):
            llm_provider = LLMProviderFactory.create(llm_settings)

            if not llm_provider.health_check():
                raise LLMProviderError(f"Unable to connect to {llm_settings.provider} provider")

        # Initialize hypothesis engine
        hypothesis_engine = HypothesisEngine(llm_provider)

        # Process each log source
        log_sources_config = self._get_log_sources()
        all_log_entries = []
        all_analyses = []
        all_hypotheses = []
        failures = []  # Track failures: {source_name, step, error}

        for idx, source_config in enumerate(log_sources_config):
            source_name = source_config.get('name', f"source-{idx + 1}")
            source_type = source_config.get('type', 'local')
            source_path = source_config.get('path')

            if not source_path:
                raise ConfigurationError(f"Missing 'path' for log source: {source_name}")

            # Parse filters if present
            filter_configs_raw = source_config.get('filters', [])
            filters = []
            if filter_configs_raw:
                for filter_dict in filter_configs_raw:
                    filter_config = self._parse_filter_config(filter_dict)
                    filter_obj = FilterFactory.create_filter(filter_config)
                    filters.append(filter_obj)

            # Read log source with filters
            log_source = None
            try:
                log_source = LogSourceFactory.create(source_path, filters=filters)

                # Step 1: Read logs
                try:
                    with spinner(f"Reading logs from {source_name}...", enabled=sys.stderr.isatty()):
                        entries = log_source.read(max_lines=analysis_settings.max_log_lines)
                        all_log_entries.extend(entries)
                except (LogSourceError, Exception) as e:
                    failures.append({
                        'source_name': source_name,
                        'step': 'reading_logs',
                        'error': str(e)
                    })
                    continue  # Skip to next source

                if not entries:
                    continue  # Empty results - not an error

                # Step 2: Analyze logs
                try:
                    with spinner(f"Analyzing logs from {source_name}...", enabled=sys.stderr.isatty()):
                        analysis = llm_provider.analyze_logs(
                            entries,
                            f"Analyze logs from {source_name}. Identify errors, warnings, and potential root causes."
                        )
                        all_analyses.append(f"## Analysis: {source_name}\n{analysis}")
                except (LLMProviderError, Exception) as e:
                    failures.append({
                        'source_name': source_name,
                        'step': 'analyzing_logs',
                        'error': str(e)
                    })
                    continue  # Skip to next source

                # Step 3: Generate hypotheses
                try:
                    with spinner("Generating hypotheses...", enabled=sys.stderr.isatty()):
                        hypotheses = hypothesis_engine.generate(
                            analysis,
                            count=analysis_settings.hypothesis_count,
                            confidence_threshold=analysis_settings.confidence_threshold
                        )
                        all_hypotheses.extend(hypotheses)
                except (AnalysisError, Exception) as e:
                    failures.append({
                        'source_name': source_name,
                        'step': 'generating_hypotheses',
                        'error': str(e)
                    })
                    # Continue to next source (analysis succeeded, just hypotheses failed)

            finally:
                if log_source:
                    log_source.close()

        # Combine analyses
        combined_analysis = "\n\n".join(all_analyses) if all_analyses else "No analysis generated"

        # Sort all hypotheses by confidence
        all_hypotheses.sort(key=lambda h: h.confidence.value, reverse=True)

        # Limit to top N hypotheses
        all_hypotheses = all_hypotheses[:analysis_settings.hypothesis_count]

        return combined_analysis, all_hypotheses, all_log_entries, failures

    def process_and_output(self) -> int:
        """
        Process log sources and write output.

        Returns:
            Exit code (0 for success, even if some sources failed)
        """
        try:
            llm_settings, analysis_settings, output_settings = self._build_settings()

            # Process all sources (returns failures list)
            combined_analysis, hypotheses, log_entries, failures = self.process()

            # Format output (include failures)
            formatter = FormatterFactory.create(output_settings.format)
            output = formatter.format(combined_analysis, hypotheses, log_entries, failures)

            # Write output
            if output_settings.output_file:
                output_path = Path(output_settings.output_file)
                output_path.write_text(output)
                return 0
            else:
                print(output)
                return 0

        except (ConfigurationError, LLMProviderError) as e:
            # Critical errors only (LLM provider init failure)
            raise
        except Exception as e:
            raise AnalysisError(f"Batch processing failed: {str(e)}")
