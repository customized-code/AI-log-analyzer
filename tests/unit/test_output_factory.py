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

"""Unit tests for output formatter factory."""

import pytest
from src.log_analyzer.output.factory import FormatterFactory
from src.log_analyzer.output.contracts import OutputFormatter
from src.log_analyzer.output.text import TextFormatter
from src.log_analyzer.output.json_formatter import JSONFormatter
from src.log_analyzer.output.csv_formatter import CSVFormatter
from src.log_analyzer.core.exceptions import ConfigurationError


@pytest.mark.unit
class TestFormatterFactory:
    """Test output formatter factory"""

    def test_create_text_formatter(self):
        """Test creating text formatter"""
        formatter = FormatterFactory.create("text")

        assert isinstance(formatter, OutputFormatter)
        assert isinstance(formatter, TextFormatter)

    def test_create_json_formatter(self):
        """Test creating JSON formatter"""
        formatter = FormatterFactory.create("json")

        assert isinstance(formatter, OutputFormatter)
        assert isinstance(formatter, JSONFormatter)

    def test_create_csv_formatter(self):
        """Test creating CSV formatter"""
        formatter = FormatterFactory.create("csv")

        assert isinstance(formatter, OutputFormatter)
        assert isinstance(formatter, CSVFormatter)

    def test_create_case_insensitive(self):
        """Test factory is case-insensitive"""
        formatter_upper = FormatterFactory.create("TEXT")
        formatter_mixed = FormatterFactory.create("Text")
        formatter_lower = FormatterFactory.create("text")

        assert isinstance(formatter_upper, TextFormatter)
        assert isinstance(formatter_mixed, TextFormatter)
        assert isinstance(formatter_lower, TextFormatter)

    def test_create_with_invalid_format(self):
        """Test error handling for invalid format"""
        with pytest.raises(ConfigurationError):
            FormatterFactory.create("invalid")

    def test_create_with_empty_format(self):
        """Test error handling for empty format"""
        with pytest.raises(ConfigurationError):
            FormatterFactory.create("")

    def test_supported_formats(self):
        """Test getting list of supported formats"""
        formats = FormatterFactory.supported_formats()

        assert "text" in formats
        assert "json" in formats
        assert "csv" in formats
