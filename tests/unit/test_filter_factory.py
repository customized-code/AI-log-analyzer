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

"""Tests for FilterFactory implementation."""

import pytest


class TestFilterFactory:
    """Test suite for FilterFactory."""

    def test_filter_factory_create_regex_filter(self):
        """FilterFactory should create RegexFilter from RegexFilterConfig."""
        from src.log_analyzer.logs.filters.filter_factory import FilterFactory
        from src.log_analyzer.config.filter_settings import RegexFilterConfig
        from src.log_analyzer.logs.filters.regex_filter import RegexFilter

        config = RegexFilterConfig(include_patterns=["ERROR"])
        filter_obj = FilterFactory.create_filter(config)

        assert isinstance(filter_obj, RegexFilter)
        assert filter_obj.apply("2025-01-15 ERROR Connection failed") is True

    def test_filter_factory_create_command_filter(self):
        """FilterFactory should create CommandFilter from CommandFilterConfig."""
        from src.log_analyzer.logs.filters.filter_factory import FilterFactory
        from src.log_analyzer.config.filter_settings import CommandFilterConfig
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        config = CommandFilterConfig(command="grep ERROR")
        filter_obj = FilterFactory.create_filter(config)

        assert isinstance(filter_obj, CommandFilter)
        assert filter_obj.get_command() == "grep ERROR"

    def test_filter_factory_create_line_range_filter_first_n(self):
        """FilterFactory should create LineRangeFilter with first_n."""
        from src.log_analyzer.logs.filters.filter_factory import FilterFactory
        from src.log_analyzer.config.filter_settings import LineRangeFilterConfig
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        config = LineRangeFilterConfig(first_n=100)
        filter_obj = FilterFactory.create_filter(config)

        assert isinstance(filter_obj, LineRangeFilter)
        assert "first_n=100" in filter_obj.name()

    def test_filter_factory_create_line_range_filter_last_n(self):
        """FilterFactory should create LineRangeFilter with last_n."""
        from src.log_analyzer.logs.filters.filter_factory import FilterFactory
        from src.log_analyzer.config.filter_settings import LineRangeFilterConfig
        from src.log_analyzer.logs.filters.line_range_filter import LineRangeFilter

        config = LineRangeFilterConfig(last_n=50)
        filter_obj = FilterFactory.create_filter(config)

        assert isinstance(filter_obj, LineRangeFilter)
        assert "last_n=50" in filter_obj.name()

    def test_filter_factory_create_timestamp_filter(self):
        """FilterFactory should create TimestampFilter from TimestampFilterConfig."""
        from src.log_analyzer.logs.filters.filter_factory import FilterFactory
        from src.log_analyzer.config.filter_settings import TimestampFilterConfig
        from src.log_analyzer.logs.filters.timestamp_filter import TimestampFilter

        config = TimestampFilterConfig(
            start_time="2025-01-15 10:00:00",
            format="%Y-%m-%d %H:%M:%S"
        )
        filter_obj = FilterFactory.create_filter(config)

        assert isinstance(filter_obj, TimestampFilter)
        assert filter_obj.apply("2025-01-15 10:00:00 INFO Log line") is True

    def test_filter_factory_unsupported_config_raises(self):
        """FilterFactory should raise ValueError for unsupported config type."""
        from src.log_analyzer.logs.filters.filter_factory import FilterFactory

        class UnsupportedConfig:
            pass

        with pytest.raises(ValueError, match="Unsupported filter config"):
            FilterFactory.create_filter(UnsupportedConfig())

    def test_filter_factory_create_filters_from_list(self):
        """FilterFactory should create multiple filters from config list."""
        from src.log_analyzer.logs.filters.filter_factory import FilterFactory
        from src.log_analyzer.config.filter_settings import (
            RegexFilterConfig,
            LineRangeFilterConfig
        )

        configs = [
            RegexFilterConfig(include_patterns=["ERROR"]),
            LineRangeFilterConfig(first_n=100)
        ]

        filters = FilterFactory.create_filters(configs)

        assert len(filters) == 2
        assert filters[0].apply("2025-01-15 ERROR Test") is True
        assert "first_n=100" in filters[1].name()

    def test_filter_factory_create_filters_empty_list(self):
        """FilterFactory should return empty list for empty config list."""
        from src.log_analyzer.logs.filters.filter_factory import FilterFactory

        filters = FilterFactory.create_filters([])
        assert filters == []

    def test_filter_factory_regex_filter_preserves_config(self):
        """RegexFilter created by factory should preserve config values."""
        from src.log_analyzer.logs.filters.filter_factory import FilterFactory
        from src.log_analyzer.config.filter_settings import RegexFilterConfig

        config = RegexFilterConfig(
            include_patterns=["ERROR", "CRITICAL"],
            exclude_patterns=["DEBUG"]
        )
        filter_obj = FilterFactory.create_filter(config)

        # Test include patterns
        assert filter_obj.apply("2025-01-15 ERROR Test") is True
        assert filter_obj.apply("2025-01-15 CRITICAL Test") is True

        # Test exclude patterns
        assert filter_obj.apply("2025-01-15 ERROR DEBUG Test") is False

    def test_filter_factory_timestamp_filter_preserves_format(self):
        """TimestampFilter created by factory should preserve custom format."""
        from src.log_analyzer.logs.filters.filter_factory import FilterFactory
        from src.log_analyzer.config.filter_settings import TimestampFilterConfig

        config = TimestampFilterConfig(
            start_time="2025-01-15",
            format="%Y-%m-%d"
        )
        filter_obj = FilterFactory.create_filter(config)

        # Should work with date-only format
        assert filter_obj.apply("2025-01-15 Log line") is True
        assert filter_obj.apply("2025-01-14 Log line") is False
