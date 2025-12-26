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

"""Output formatter factory."""

from typing import List
from .contracts import OutputFormatter
from .text import TextFormatter
from .json_formatter import JSONFormatter
from .csv_formatter import CSVFormatter
from ..core.exceptions import ConfigurationError


class FormatterFactory:
    """
    Factory for creating output formatters.

    Supports: text, json, csv

    Example:
        >>> formatter = FormatterFactory.create("json")
        >>> output = formatter.format(analysis, hypotheses, entries)
    """

    _FORMATTERS = {
        "text": TextFormatter,
        "json": JSONFormatter,
        "csv": CSVFormatter,
    }

    @classmethod
    def create(cls, format_name: str) -> OutputFormatter:
        """
        Create output formatter by name.

        Args:
            format_name: Format name ("text", "json", "csv")

        Returns:
            OutputFormatter instance

        Raises:
            ConfigurationError: If format is invalid or unsupported

        Example:
            >>> formatter = FormatterFactory.create("json")
        """
        if not format_name or not format_name.strip():
            raise ConfigurationError("Format name cannot be empty")

        format_lower = format_name.lower()

        if format_lower not in cls._FORMATTERS:
            supported = ", ".join(cls._FORMATTERS.keys())
            raise ConfigurationError(
                f"Unsupported output format '{format_name}'. "
                f"Supported formats: {supported}"
            )

        formatter_class = cls._FORMATTERS[format_lower]
        return formatter_class()

    @classmethod
    def supported_formats(cls) -> List[str]:
        """
        Get list of supported format names.

        Returns:
            List of format names

        Example:
            >>> formats = FormatterFactory.supported_formats()
            >>> print(formats)
            ['text', 'json', 'csv']
        """
        return list(cls._FORMATTERS.keys())
