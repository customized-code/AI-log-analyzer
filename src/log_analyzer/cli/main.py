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

"""CLI entry point for AI Log Analyzer."""

import sys
import argparse
import os
from typing import Optional
from pathlib import Path
from dotenv import load_dotenv

from ..core.exceptions import (
    LogAnalyzerError,
    ConfigurationError,
    LogSourceError,
    LLMProviderError,
    AnalysisError
)
from ..config.loader import ConfigLoader
from ..config.settings import LLMSettings, AnalysisSettings, OutputSettings
from ..config.prompts import PromptConfig, YAMLPromptLoader
from ..llm.factory import LLMProviderFactory
from ..logs.factory import LogSourceFactory
from ..analysis.hypothesis import HypothesisEngine
from ..output.factory import FormatterFactory
from .batch import BatchProcessor
from .repl import REPLSession
from .spinner import spinner

__version__ = "0.1.0"


def create_parser() -> argparse.ArgumentParser:
    """
    Create argument parser for CLI.

    Returns:
        Configured ArgumentParser instance
    """
    parser = argparse.ArgumentParser(
        prog='log-analyzer',
        description='AI-driven log analysis and root cause hypothesis generation',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to execute')

    # Analyze command
    analyze_parser = subparsers.add_parser(
        'analyze',
        help='Analyze log files and generate root cause hypotheses'
    )
    analyze_parser.add_argument(
        'log_file',
        help='Path to log file to analyze'
    )
    analyze_parser.add_argument(
        '-P', '--provider',
        choices=['openai', 'Author', 'openrouter', 'ollama'],
        default=None,
        help='LLM provider to use (default: from LLM_PROVIDER env var or openai)'
    )
    analyze_parser.add_argument(
        '--api-key',
        help='API key for LLM provider (overrides environment variable)'
    )
    analyze_parser.add_argument(
        '-m', '--model',
        help='Model name to use (e.g., gpt-4, Author-3-5-sonnet-20241022)'
    )
    analyze_parser.add_argument(
        '--hypotheses',
        type=int,
        default=3,
        help='Number of hypotheses to generate (default: 3)'
    )
    analyze_parser.add_argument(
        '-f', '--format',
        choices=['text', 'json', 'csv'],
        default='text',
        help='Output format (default: text)'
    )
    analyze_parser.add_argument(
        '-o', '--output',
        help='Output file path (default: stdout)'
    )
    analyze_parser.add_argument(
        '--max-lines',
        type=int,
        default=1000,
        help='Maximum log lines to analyze (default: 1000)'
    )
    analyze_parser.add_argument(
        '--prompt-config',
        help='Path to custom prompt configuration YAML file (default: config/prompts.yaml)'
    )

    # Batch command
    batch_parser = subparsers.add_parser(
        'batch',
        help='Process multiple log sources using YAML configuration file'
    )
    batch_parser.add_argument(
        'config_file',
        help='Path to YAML configuration file'
    )
    batch_parser.add_argument(
        '--api-key',
        help='API key for LLM provider (overrides YAML and environment)'
    )

    # REPL command
    repl_parser = subparsers.add_parser(
        'repl',
        help='Start interactive REPL session for log analysis'
    )
    repl_parser.add_argument(
        'log_file',
        nargs='?',
        help='Path to log file to analyze (optional)'
    )
    repl_parser.add_argument(
        '-P', '--provider',
        choices=['openai', 'Author', 'openrouter', 'ollama'],
        default=None,
        help='LLM provider to use (default: from LLM_PROVIDER env var or openai)'
    )
    repl_parser.add_argument(
        '--api-key',
        help='API key for LLM provider (overrides environment variable)'
    )
    repl_parser.add_argument(
        '-m', '--model',
        help='Model name to use (e.g., gpt-4, Author-3-5-sonnet-20241022)'
    )
    repl_parser.add_argument(
        '--hypotheses',
        type=int,
        default=3,
        help='Number of hypotheses to generate (default: 3)'
    )
    repl_parser.add_argument(
        '--max-lines',
        type=int,
        default=1000,
        help='Maximum log lines to analyze (default: 1000)'
    )
    repl_parser.add_argument(
        '--prompt-config',
        help='Path to custom prompt configuration YAML file (default: config/prompts.yaml)'
    )

    # Config command
    config_parser = subparsers.add_parser(
        'config',
        help='Show current configuration'
    )

    # Version command
    version_parser = subparsers.add_parser(
        'version',
        help='Show version information'
    )

    return parser


def command_analyze(args: argparse.Namespace) -> int:
    """
    Execute analyze command.

    Args:
        args: Parsed command-line arguments

    Returns:
        Exit code (0 for success, non-zero for error)
    """
    try:
        # Validate log file exists (skip for SSH URIs which are validated by SSHRemoteSource)
        log_file_str = str(args.log_file)
        if not log_file_str.startswith("ssh://"):
            log_file = Path(log_file_str)
            if not log_file.exists():
                print(f"Error: Log file not found: {args.log_file}", file=sys.stderr)
                return 1

        # For SSH URIs, we'll use the string directly
        log_file = args.log_file if log_file_str.startswith("ssh://") else Path(args.log_file)

        # Build configuration from args
        config_loader = ConfigLoader()

        # Load provider from environment if not specified via CLI
        provider = args.provider or os.getenv('LLM_PROVIDER', 'openai')

        # Load model from environment if not specified via CLI
        model_env_key = f"{provider.upper()}_MODEL"
        model = args.model or os.getenv(model_env_key, 'gpt-4')

        # Build CLI overrides
        cli_overrides = {}
        if args.provider:
            cli_overrides['provider'] = args.provider
        if args.api_key:
            cli_overrides['api_key'] = args.api_key
        if args.model:
            cli_overrides['model'] = args.model

        # Get API key from args or environment
        api_key = args.api_key or os.getenv(f"{provider.upper()}_API_KEY")
        if not api_key:
            print(
                f"Error: API key required for provider '{provider}'. "
                f"Set {provider.upper()}_API_KEY environment variable or use --api-key",
                file=sys.stderr
            )
            return 1

        # Create settings
        llm_settings = LLMSettings(
            provider=provider,
            api_key=api_key,
            model=model,
            temperature=0.0,
            max_tokens=4000
        )

        analysis_settings = AnalysisSettings(
            hypothesis_count=args.hypotheses,
            confidence_threshold=0.0,
            max_log_lines=args.max_lines
        )

        output_settings = OutputSettings(
            format=args.format,
            output_file=args.output,
            use_color=True,
            verbose=False
        )

        # Load prompt configuration
        # Validate prompt config file if specified
        if hasattr(args, 'prompt_config') and args.prompt_config:
            prompt_config_path = Path(args.prompt_config)
            if not prompt_config_path.exists():
                print(f"Error: Prompt configuration file not found: {args.prompt_config}", file=sys.stderr)
                return 1
            prompt_loader = YAMLPromptLoader(config_path=args.prompt_config)
        else:
            prompt_loader = YAMLPromptLoader()

        prompt_config = prompt_loader.load()

        # Initialize components
        with spinner("Initializing LLM provider..."):
            llm_provider = LLMProviderFactory.create(llm_settings, prompt_config=prompt_config)

            # Health check
            if not llm_provider.health_check():
                print(f"Error: Unable to connect to {provider} provider", file=sys.stderr)
                return 1

        # Pass SSH configuration from environment for SSH sources
        ssh_kwargs = {}
        if log_file_str.startswith("ssh://"):
            from ..config.settings import SSHSudoSettings
            from urllib.parse import urlparse

            ssh_key_path = os.getenv("SSH_KEY_PATH", "~/.ssh/id_rsa")
            ssh_timeout = int(os.getenv("SSH_TIMEOUT", "30"))

            # Load sudo password configuration
            sudo_settings = SSHSudoSettings.from_env()

            # Extract hostname from URI to get password
            parsed = urlparse(log_file_str)
            hostname = parsed.hostname
            sudo_password = sudo_settings.get_password(hostname) if hostname else None

            ssh_kwargs = {
                "ssh_key_path": ssh_key_path,
                "timeout": ssh_timeout,
                "sudo_password": sudo_password
            }

        try:
            with spinner("Reading log file..."):
                log_source = LogSourceFactory.create(str(log_file), **ssh_kwargs)
                log_entries = log_source.read(max_lines=args.max_lines)
                log_source.close()
        except Exception as e:
            print(f"Error reading log source: {str(e)}", file=sys.stderr)
            return 1

        if not log_entries:
            print("Error: No log entries found in file", file=sys.stderr)
            print("This could mean:", file=sys.stderr)
            print("  - The file is empty", file=sys.stderr)
            print("  - Log entries couldn't be parsed", file=sys.stderr)
            print("  - Command executed but returned no output", file=sys.stderr)
            return 1

        # Get user prompt from configuration
        user_prompt = prompt_config.get_user_prompt("initial_analysis")

        with spinner(f"Analyzing {len(log_entries)} log entries..."):
            analysis = llm_provider.analyze_logs(log_entries, user_prompt)

        with spinner("Generating root cause hypotheses..."):
            hypothesis_engine = HypothesisEngine(llm_provider)
            hypotheses = hypothesis_engine.generate(
                analysis,
                count=args.hypotheses,
                confidence_threshold=0.0
            )

        # Format output
        formatter = FormatterFactory.create(args.format)
        output = formatter.format(analysis, hypotheses, log_entries)

        # Write output
        if args.output:
            output_path = Path(args.output)
            output_path.write_text(output)
            print(f"Analysis written to {args.output}", file=sys.stderr)
        else:
            print(output)

        return 0

    except LogSourceError as e:
        print(f"Error reading log file: {str(e)}", file=sys.stderr)
        return 1
    except LLMProviderError as e:
        print(f"Error with LLM provider: {str(e)}", file=sys.stderr)
        return 1
    except AnalysisError as e:
        print(f"Error during analysis: {str(e)}", file=sys.stderr)
        return 1
    except ConfigurationError as e:
        print(f"Configuration error: {str(e)}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nOperation interrupted by user", file=sys.stderr)
        return 130
    except Exception as e:
        print(f"Unexpected error: {str(e)}", file=sys.stderr)
        return 1


def command_batch(args: argparse.Namespace) -> int:
    """
    Execute batch command.

    Args:
        args: Parsed command-line arguments

    Returns:
        Exit code (0 for success, non-zero for error)
    """
    try:
        print(f"Loading configuration from {args.config_file}...", file=sys.stderr)
        processor = BatchProcessor(args.config_file, cli_api_key=args.api_key)

        print("Processing log sources...", file=sys.stderr)
        exit_code = processor.process_and_output()

        print("Batch processing complete", file=sys.stderr)
        return exit_code

    except ConfigurationError as e:
        print(f"Configuration error: {str(e)}", file=sys.stderr)
        return 1
    except LogSourceError as e:
        print(f"Error reading log source: {str(e)}", file=sys.stderr)
        return 1
    except LLMProviderError as e:
        print(f"Error with LLM provider: {str(e)}", file=sys.stderr)
        return 1
    except AnalysisError as e:
        print(f"Error during analysis: {str(e)}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nOperation interrupted by user", file=sys.stderr)
        return 130
    except Exception as e:
        print(f"Unexpected error: {str(e)}", file=sys.stderr)
        return 1


def command_repl(args: argparse.Namespace) -> int:
    """
    Execute REPL (interactive) command.

    Args:
        args: Parsed command-line arguments

    Returns:
        Exit code (0 for success, non-zero for error)
    """
    try:
        # Load provider from environment if not specified via CLI
        provider = args.provider or os.getenv('LLM_PROVIDER', 'openai')

        # Load model from environment if not specified via CLI
        model_env_key = f"{provider.upper()}_MODEL"
        model = args.model or os.getenv(model_env_key, 'gpt-4')

        # Get API key from args or environment
        api_key = args.api_key or os.getenv(f"{provider.upper()}_API_KEY")
        if not api_key:
            print(
                f"Error: API key required for provider '{provider}'. "
                f"Set {provider.upper()}_API_KEY environment variable or use --api-key",
                file=sys.stderr
            )
            return 1

        # Create settings
        llm_settings = LLMSettings(
            provider=provider,
            api_key=api_key,
            model=model,
            temperature=0.0,
            max_tokens=4000
        )

        analysis_settings = AnalysisSettings(
            hypothesis_count=args.hypotheses,
            confidence_threshold=0.0,
            max_log_lines=args.max_lines
        )

        output_settings = OutputSettings(
            format='text',  # REPL always uses text format
            output_file=None,
            use_color=True,
            verbose=False
        )

        # Load prompt configuration
        # Validate prompt config file if specified
        if hasattr(args, 'prompt_config') and args.prompt_config:
            prompt_config_path = Path(args.prompt_config)
            if not prompt_config_path.exists():
                print(f"Error: Prompt configuration file not found: {args.prompt_config}", file=sys.stderr)
                return 1
            prompt_loader = YAMLPromptLoader(config_path=args.prompt_config)
        else:
            prompt_loader = YAMLPromptLoader()

        prompt_config = prompt_loader.load()

        # Initialize LLM provider
        llm_provider = LLMProviderFactory.create(llm_settings, prompt_config=prompt_config)

        # Health check
        if not llm_provider.health_check():
            print(f"Error: Unable to connect to {provider} provider", file=sys.stderr)
            return 1

        # Load log entries if file provided
        log_entries = []
        loaded_from_stdin = False
        if args.log_file:
            # Validate log file exists (skip for SSH URIs and stdin which are validated by their sources)
            log_file_str = str(args.log_file)
            if not log_file_str.startswith("ssh://") and log_file_str != "-":
                log_file = Path(log_file_str)
                if not log_file.exists():
                    print(f"Error: Log file not found: {args.log_file}", file=sys.stderr)
                    return 1

            # For SSH URIs and stdin, use the string directly; for local files, use Path
            if log_file_str.startswith("ssh://") or log_file_str == "-":
                log_file = args.log_file
                loaded_from_stdin = (log_file_str == "-")
            else:
                log_file = Path(args.log_file)

            log_source = LogSourceFactory.create(str(log_file))
            log_entries = log_source.read(max_lines=args.max_lines)
            log_source.close()

            if not log_entries:
                print("Warning: No log entries found in source", file=sys.stderr)

        # Create input function for REPL
        # If logs were loaded from stdin, read REPL commands from /dev/tty to avoid EOF
        input_func = None
        if loaded_from_stdin:
            try:
                tty = open('/dev/tty', 'r')
                def tty_input(prompt=''):
                    """Read from /dev/tty and display prompt"""
                    if prompt:
                        print(prompt, end='', flush=True)
                    return tty.readline().rstrip('\n')
                input_func = tty_input
            except Exception:
                # Fall back to regular input if /dev/tty is not available
                pass

        # Start REPL session
        session = REPLSession(llm_provider, log_entries, analysis_settings, output_settings, prompt_config, input_func)
        return session.run()

    except LogSourceError as e:
        print(f"Error reading log file: {str(e)}", file=sys.stderr)
        return 1
    except LLMProviderError as e:
        print(f"Error with LLM provider: {str(e)}", file=sys.stderr)
        return 1
    except ConfigurationError as e:
        print(f"Configuration error: {str(e)}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nOperation interrupted by user", file=sys.stderr)
        return 130
    except Exception as e:
        print(f"Unexpected error: {str(e)}", file=sys.stderr)
        return 1


def command_config(args: argparse.Namespace) -> int:
    """
    Execute config command.

    Args:
        args: Parsed command-line arguments

    Returns:
        Exit code (0 for success)
    """
    try:
        config_loader = ConfigLoader()
        settings = config_loader.load()

        print("Current Configuration:")
        print("=" * 80)
        print(f"\nLLM Provider: {settings.llm.provider}")
        print(f"Model: {settings.llm.model}")
        print(f"Temperature: {settings.llm.temperature}")
        print(f"\nHypothesis Count: {settings.analysis.hypothesis_count}")
        print(f"Confidence Threshold: {settings.analysis.confidence_threshold}")
        print(f"Max Log Lines: {settings.analysis.max_log_lines}")
        print(f"\nOutput Format: {settings.output.format}")
        print(f"Use Color: {settings.output.use_color}")
        print("=" * 80)

        return 0

    except Exception as e:
        print(f"Error loading configuration: {str(e)}", file=sys.stderr)
        return 1


def command_version(args: argparse.Namespace) -> int:
    """
    Execute version command.

    Args:
        args: Parsed command-line arguments

    Returns:
        Exit code (0 for success)
    """
    print(f"AI Log Analyzer version {__version__}")
    print("Copyright 2025 Roy Kim - Customized Code")
    print("Licensed under the Apache License, Version 2.0")
    return 0


def main(argv: Optional[list] = None) -> int:
    """
    Main CLI entry point.

    Args:
        argv: Command-line arguments (default: sys.argv)

    Returns:
        Exit code (0 for success, non-zero for error)
    """
    # Load environment variables from .env file
    load_dotenv()

    parser = create_parser()
    args = parser.parse_args(argv)

    # If no command specified, show help
    if not args.command:
        parser.print_help()
        return 0

    # Execute command
    if args.command == 'analyze':
        return command_analyze(args)
    elif args.command == 'batch':
        return command_batch(args)
    elif args.command == 'repl':
        return command_repl(args)
    elif args.command == 'config':
        return command_config(args)
    elif args.command == 'version':
        return command_version(args)
    else:
        parser.print_help()
        return 1


if __name__ == '__main__':
    sys.exit(main())
