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

"""Interactive REPL mode for log analyzer."""

import sys
from typing import List, Optional, Dict, Any, Callable
from pathlib import Path

from ..core.types import LogEntry, Hypothesis, LogLevel
from ..core.exceptions import LogAnalyzerError
from ..llm.contracts import LLMProvider
from ..analysis.hypothesis import HypothesisEngine
from ..config.settings import AnalysisSettings, OutputSettings
from ..config.prompts import PromptConfig
from ..output.factory import FormatterFactory
from .spinner import spinner


class REPLSession:
    """
    Interactive REPL session for log analysis.

    Maintains conversation context and allows follow-up questions.

    Features:
    - Session context preservation
    - Follow-up questions
    - Multiple commands (analyze, show, help, exit)
    - Graceful error handling

    Example:
        >>> session = REPLSession(llm_provider, log_entries, analysis_settings, output_settings)
        >>> session.run()
    """

    def __init__(
        self,
        llm_provider: LLMProvider,
        log_entries: List[LogEntry],
        analysis_settings: AnalysisSettings,
        output_settings: OutputSettings,
        prompt_config: Optional[PromptConfig] = None,
        input_func: Optional[Callable[[str], str]] = None
    ):
        """
        Initialize REPL session.

        Args:
            llm_provider: LLM provider for analysis
            log_entries: Log entries to analyze
            analysis_settings: Analysis configuration
            output_settings: Output formatting configuration
            prompt_config: Optional prompt configuration (default: load defaults)
            input_func: Optional input function for reading user commands (default: builtin input())
                       Use this to provide alternative input source (e.g., /dev/tty when stdin is used for logs)
        """
        self.llm_provider = llm_provider
        self.log_entries = log_entries
        self.original_log_entries = log_entries  # Keep original for filter reset
        self.analysis_settings = analysis_settings
        self.output_settings = output_settings
        self.prompt_config = prompt_config
        self.input_func = input_func or input  # Use provided input function or default to builtin

        # Session state
        self.analysis: Optional[str] = None
        self.hypotheses: List[Hypothesis] = []
        self.hypothesis_engine = HypothesisEngine(llm_provider)
        self.conversation_history: List[Dict[str, str]] = []
        self.active_filter: Optional[str] = None  # Track active filter

    def run(self) -> int:
        """
        Run interactive REPL session.

        Returns:
            Exit code (0 for success, non-zero for error)
        """
        self._print_welcome()

        try:
            while True:
                try:
                    command = self.input_func("log-analyzer> ").strip()

                    if not command:
                        continue

                    # Handle exit commands
                    if command.lower() in ['exit', 'quit']:
                        print("Exiting REPL session...")
                        return 0

                    # Process command
                    self._process_command(command)

                except EOFError:
                    # Ctrl+D pressed
                    print("\nExiting REPL session...")
                    return 0

        except KeyboardInterrupt:
            # Ctrl+C pressed
            print("\nOperation interrupted by user", file=sys.stderr)
            return 130
        except Exception as e:
            print(f"Unexpected error: {str(e)}", file=sys.stderr)
            return 1

    def _print_welcome(self):
        """Print welcome message and available commands."""
        print("=" * 80)
        print("AI Log Analyzer - Interactive REPL Mode")
        print("=" * 80)
        print(f"Loaded {len(self.log_entries)} log entries")
        print("\nAvailable commands:")
        print("  analyze              - Analyze loaded log entries")
        print("  filter <levels>      - Filter logs by severity level (e.g., 'filter ERROR CRITICAL')")
        print("  filter reset         - Reset filter to show all logs")
        print("  show                 - Show current analysis and hypotheses")
        print("  show hypotheses      - Show only hypotheses")
        print("  help                 - Show this help message")
        print("  exit, quit           - Exit REPL session")
        print("  <question>           - Ask follow-up question about the analysis")
        print("\nType 'help' for command list or 'exit' to quit")
        print("=" * 80)
        print()
        print("The log-analyzer> prompt indicates you are in an interactive REPL session.")
        print()

    def _process_command(self, command: str):
        """
        Process user command.

        Args:
            command: User input command
        """
        command_lower = command.lower()

        # Handle help command
        if command_lower == 'help':
            self._print_help()
            return

        # Handle filter commands
        if command_lower.startswith('filter'):
            self._handle_filter(command)
            return

        # Handle analyze command
        if command_lower == 'analyze':
            self._run_analysis()
            return

        # Handle show commands
        if command_lower == 'show':
            self._show_results()
            return

        if command_lower == 'show hypotheses':
            self._show_hypotheses()
            return

        # Handle follow-up questions
        if '?' in command or command_lower.startswith(('what', 'why', 'how', 'when', 'where', 'which')):
            self._ask_followup_question(command)
            return

        # Unknown command
        print(f"Unknown command: {command}")
        print("Type 'help' for available commands")

    def _print_help(self):
        """Print help message with available commands."""
        print("\nAvailable commands:")
        print("  analyze              - Analyze loaded log entries and generate hypotheses")
        print("  filter <levels>      - Filter logs by severity level")
        print("  filter reset         - Reset filter to show all logs")
        print("  show                 - Display current analysis results and hypotheses")
        print("  show hypotheses      - Display only the hypotheses")
        print("  help                 - Show this help message")
        print("  exit, quit           - Exit the REPL session")
        print("\nFilter examples:")
        print("  filter ERROR CRITICAL           - Show only ERROR and CRITICAL entries")
        print("  filter WARNING ERROR CRITICAL   - Show only WARNING, ERROR, and CRITICAL")
        print("  filter reset                    - Reset to show all log levels")
        print("\nFollow-up questions:")
        print("  You can ask natural language questions about the analysis")
        print("  Examples:")
        print("    - What caused the timeouts?")
        print("    - Why did the service fail?")
        print("    - How can I fix this issue?")
        print()

    def _run_analysis(self):
        """Run log analysis and generate hypotheses."""
        if not self.log_entries:
            print("Error: No log entries loaded")
            return

        try:
            # Get user prompt from configuration
            if self.prompt_config:
                user_prompt = self.prompt_config.get_user_prompt("initial_analysis")
            else:
                # Fallback to hardcoded prompt if no config
                user_prompt = "Analyze these log entries for errors, warnings, and potential issues. Identify patterns and root causes."

            # Perform analysis with spinner
            with spinner("Analyzing logs..."):
                self.analysis = self.llm_provider.analyze_logs(self.log_entries, user_prompt)

            # Generate hypotheses with spinner
            with spinner("Generating root cause hypotheses..."):
                self.hypotheses = self.hypothesis_engine.generate(
                    self.analysis,
                    count=self.analysis_settings.hypothesis_count,
                    confidence_threshold=self.analysis_settings.confidence_threshold
                )

            # Add to conversation history
            self.conversation_history.append({
                'role': 'user',
                'content': 'analyze'
            })
            self.conversation_history.append({
                'role': 'assistant',
                'content': self.analysis
            })

            # Display results
            print("\n" + "=" * 80)
            print("Analysis Complete")
            print("=" * 80)
            self._show_results()

        except LogAnalyzerError as e:
            print(f"Error during analysis: {str(e)}", file=sys.stderr)
        except Exception as e:
            print(f"Unexpected error: {str(e)}", file=sys.stderr)

    def _show_results(self):
        """Display current analysis results and hypotheses."""
        if not self.analysis:
            print("No analysis results available. Run 'analyze' first.")
            return

        formatter = FormatterFactory.create(self.output_settings.format)
        output = formatter.format(self.analysis, self.hypotheses, self.log_entries)
        print(output)

    def _show_hypotheses(self):
        """Display only hypotheses."""
        if not self.hypotheses:
            print("No hypotheses available. Run 'analyze' first.")
            return

        print("\n" + "=" * 80)
        print("Root Cause Hypotheses")
        print("=" * 80)

        for idx, hypothesis in enumerate(self.hypotheses, 1):
            print(f"\n{idx}. {hypothesis.description}")
            print(f"   Confidence: {hypothesis.confidence.value:.2f}")
            if hypothesis.supporting_evidence:
                print(f"   Evidence: {', '.join(hypothesis.supporting_evidence[:3])}")

        print()

    def _ask_followup_question(self, question: str):
        """
        Ask follow-up question about the analysis.

        Args:
            question: User question
        """
        if not self.analysis:
            print("No analysis available. Run 'analyze' first before asking questions.")
            return

        try:
            print("Thinking...")

            # Build context from conversation history
            context = self._build_context()

            # Ask LLM the question with context
            prompt = f"{context}\n\nUser question: {question}\n\nProvide a clear, concise answer based on the log analysis."

            response = self.llm_provider.analyze_logs(
                self.log_entries[:10],  # Limit to first 10 entries for context
                prompt
            )

            # Add to conversation history
            self.conversation_history.append({
                'role': 'user',
                'content': question
            })
            self.conversation_history.append({
                'role': 'assistant',
                'content': response
            })

            print("\n" + "=" * 80)
            print("Response")
            print("=" * 80)
            print(response)
            print()

        except LogAnalyzerError as e:
            print(f"Error processing question: {str(e)}", file=sys.stderr)
        except Exception as e:
            print(f"Unexpected error: {str(e)}", file=sys.stderr)

    def _handle_filter(self, command: str):
        """
        Handle filter command to filter logs by severity level.

        Args:
            command: Filter command (e.g., 'filter ERROR CRITICAL' or 'filter reset')
        """
        parts = command.split()

        # Handle 'filter reset'
        if len(parts) >= 2 and parts[1].lower() == 'reset':
            self.log_entries = self.original_log_entries
            self.active_filter = None
            print(f"Filter reset. Showing all {len(self.log_entries)} log entries.")
            # Clear analysis since logs changed
            self.analysis = None
            self.hypotheses = []
            return

        # Handle 'filter <levels>'
        if len(parts) < 2:
            print("Error: Please specify log levels to filter")
            print("Usage: filter <level1> [level2 ...] (e.g., 'filter ERROR CRITICAL')")
            print("       filter reset (to reset filter)")
            return

        # Parse log levels
        requested_levels = [level.upper() for level in parts[1:]]
        valid_levels = {level.value for level in LogLevel}

        # Validate levels
        invalid_levels = [level for level in requested_levels if level not in valid_levels]
        if invalid_levels:
            print(f"Error: Invalid log levels: {', '.join(invalid_levels)}")
            print(f"Valid levels: {', '.join(valid_levels)}")
            return

        # Filter log entries
        filtered_entries = [
            entry for entry in self.original_log_entries
            if entry.level.value in requested_levels
        ]

        if not filtered_entries:
            print(f"Warning: No log entries match the filter: {', '.join(requested_levels)}")
            print("Filter not applied.")
            return

        # Apply filter
        self.log_entries = filtered_entries
        self.active_filter = ', '.join(requested_levels)

        print(f"Filter applied: {self.active_filter}")
        print(f"Showing {len(self.log_entries)} of {len(self.original_log_entries)} log entries")

        # Clear analysis since logs changed
        self.analysis = None
        self.hypotheses = []

    def _build_context(self) -> str:
        """
        Build context string from conversation history.

        Returns:
            Context string for LLM
        """
        if not self.conversation_history:
            return "No previous conversation."

        context_parts = ["Previous conversation:"]
        for entry in self.conversation_history[-4:]:  # Last 4 exchanges
            role = entry['role'].capitalize()
            content = entry['content'][:200]  # Limit length
            context_parts.append(f"{role}: {content}")

        return "\n".join(context_parts)
