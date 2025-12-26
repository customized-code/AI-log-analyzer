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

"""Factory for creating log filters from configuration objects."""

from typing import List, Union

from ...config.filter_settings import (
    RegexFilterConfig,
    CommandFilterConfig,
    LineRangeFilterConfig,
    TimestampFilterConfig
)
from .contracts import LogFilter
from .regex_filter import RegexFilter
from .command_filter import CommandFilter
from .line_range_filter import LineRangeFilter
from .timestamp_filter import TimestampFilter


# Type alias for any filter config
FilterConfigType = Union[
    RegexFilterConfig,
    CommandFilterConfig,
    LineRangeFilterConfig,
    TimestampFilterConfig
]


class FilterFactory:
    """
    Factory for creating LogFilter instances from configuration objects.

    Follows the Factory Pattern to decouple filter creation from filter usage.
    Maps Pydantic config models to concrete filter implementations.

    Example:
        # Create single filter
        config = RegexFilterConfig(include_patterns=["ERROR"])
        filter_obj = FilterFactory.create_filter(config)

        # Create multiple filters
        configs = [
            RegexFilterConfig(include_patterns=["ERROR"]),
            LineRangeFilterConfig(first_n=100)
        ]
        filters = FilterFactory.create_filters(configs)

    Design:
        - Static methods only (no instance state)
        - Validates config type at runtime
        - Raises ValueError for unsupported config types
    """

    @staticmethod
    def create_filter(config: FilterConfigType) -> LogFilter:
        """
        Create a LogFilter instance from a filter configuration.

        Args:
            config: Pydantic filter configuration object

        Returns:
            Concrete LogFilter implementation

        Raises:
            ValueError: If config type is not supported

        Example:
            config = RegexFilterConfig(include_patterns=["ERROR"])
            filter_obj = FilterFactory.create_filter(config)
            assert filter_obj.apply("2025-01-15 ERROR Test") is True
        """
        # RegexFilterConfig -> RegexFilter
        if isinstance(config, RegexFilterConfig):
            return RegexFilter(
                include_patterns=config.include_patterns,
                exclude_patterns=config.exclude_patterns
            )

        # CommandFilterConfig -> CommandFilter
        elif isinstance(config, CommandFilterConfig):
            return CommandFilter(command=config.command)

        # LineRangeFilterConfig -> LineRangeFilter
        elif isinstance(config, LineRangeFilterConfig):
            return LineRangeFilter(
                first_n=config.first_n,
                last_n=config.last_n
            )

        # TimestampFilterConfig -> TimestampFilter
        elif isinstance(config, TimestampFilterConfig):
            return TimestampFilter(
                start_time=config.start_time,
                end_time=config.end_time,
                format=config.format
            )

        # Unsupported config type
        else:
            raise ValueError(
                f"Unsupported filter config type: {type(config).__name__}"
            )

    @staticmethod
    def create_filters(configs: List[FilterConfigType]) -> List[LogFilter]:
        """
        Create multiple LogFilter instances from a list of configurations.

        Args:
            configs: List of Pydantic filter configuration objects

        Returns:
            List of concrete LogFilter implementations

        Raises:
            ValueError: If any config type is not supported

        Example:
            configs = [
                RegexFilterConfig(include_patterns=["ERROR"]),
                LineRangeFilterConfig(first_n=100)
            ]
            filters = FilterFactory.create_filters(configs)
            assert len(filters) == 2
        """
        return [FilterFactory.create_filter(config) for config in configs]
