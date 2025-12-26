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

"""Spinner utility for showing progress during long-running operations."""

import sys
from contextlib import contextmanager
from typing import Optional
from rich.console import Console
from rich.spinner import Spinner
from rich.live import Live


@contextmanager
def spinner(
    message: str,
    enabled: bool = True,
    spinner_type: str = "dots",
    success_message: Optional[str] = None
):
    """
    Display a spinner during long-running operations.

    Args:
        message: Message to display with the spinner
        enabled: Whether to show the spinner (default: True)
        spinner_type: Type of spinner animation (default: "dots")
        success_message: Optional message to show on successful completion

    Example:
        >>> with spinner("Analyzing logs..."):
        ...     analyze_logs()
        ... # Spinner shown while analyzing

        >>> with spinner("Processing", enabled=False):
        ...     # No spinner shown
        ...     process_data()

    Usage:
        # In CLI commands:
        with spinner("Initializing LLM provider..."):
            provider = LLMProviderFactory.create(settings)

        with spinner("Reading log file...", success_message="✓ Loaded 1000 entries"):
            entries = source.read(max_lines=1000)
    """
    if not enabled:
        # Spinner disabled - just run the code
        yield
        return

    console = Console(file=sys.stderr)

    # Create spinner with message
    spinner_obj = Spinner(spinner_type, text=message)

    try:
        with Live(spinner_obj, console=console, transient=False):
            yield

        # Show success message if provided
        if success_message:
            console.print(f"[green]{success_message}[/green]")

    except Exception:
        # Let the exception propagate, but ensure spinner stops
        raise
