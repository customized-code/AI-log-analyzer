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

"""Tests for filter configuration settings (Pydantic models)."""

import pytest
from pydantic import ValidationError


class TestRegexFilterConfig:
    """Tests for RegexFilterConfig Pydantic model."""

    def test_regex_filter_config_valid_patterns(self):
        """Valid regex patterns should be accepted."""
        from src.log_analyzer.config.filter_settings import RegexFilterConfig

        # Single include pattern
        config = RegexFilterConfig(include_patterns=["ERROR"])
        assert config.include_patterns == ["ERROR"]
        assert config.exclude_patterns is None

        # Multiple patterns
        config = RegexFilterConfig(
            include_patterns=["ERROR", "CRITICAL"],
            exclude_patterns=["DEBUG"]
        )
        assert len(config.include_patterns) == 2
        assert len(config.exclude_patterns) == 1

    def test_regex_filter_config_validates_patterns(self):
        """Invalid regex patterns should raise ValidationError."""
        from src.log_analyzer.config.filter_settings import RegexFilterConfig

        # Invalid regex pattern (unclosed bracket)
        with pytest.raises(ValidationError, match="regex"):
            RegexFilterConfig(include_patterns=["ERROR["])

        # Invalid regex pattern (unclosed group)
        with pytest.raises(ValidationError, match="regex"):
            RegexFilterConfig(exclude_patterns=["(ERROR"])

    def test_regex_filter_config_empty_patterns(self):
        """Empty pattern lists should be valid."""
        from src.log_analyzer.config.filter_settings import RegexFilterConfig

        config = RegexFilterConfig(include_patterns=[])
        assert config.include_patterns == []

        config = RegexFilterConfig()
        assert config.include_patterns is None
        assert config.exclude_patterns is None


class TestCommandFilterConfig:
    """Tests for CommandFilterConfig Pydantic model."""

    def test_command_filter_config_allowed_grep(self):
        """grep commands should be allowed."""
        from src.log_analyzer.config.filter_settings import CommandFilterConfig

        config = CommandFilterConfig(command="grep ERROR")
        assert config.command == "grep ERROR"

    def test_command_filter_config_allowed_sed(self):
        """sed commands should be allowed."""
        from src.log_analyzer.config.filter_settings import CommandFilterConfig

        config = CommandFilterConfig(command="sed 's/foo/bar/'")
        assert config.command == "sed 's/foo/bar/'"

    def test_command_filter_config_allowed_awk(self):
        """awk commands should be allowed."""
        from src.log_analyzer.config.filter_settings import CommandFilterConfig

        config = CommandFilterConfig(command="awk '{print $1}'")
        assert config.command == "awk '{print $1}'"

    def test_command_filter_config_allowed_tail(self):
        """tail commands should be allowed."""
        from src.log_analyzer.config.filter_settings import CommandFilterConfig

        config = CommandFilterConfig(command="tail -n 100")
        assert config.command == "tail -n 100"

    def test_command_filter_config_allowed_head(self):
        """head commands should be allowed."""
        from src.log_analyzer.config.filter_settings import CommandFilterConfig

        config = CommandFilterConfig(command="head -n 50")
        assert config.command == "head -n 50"

    def test_command_filter_config_disallowed_rm(self):
        """rm commands should be rejected (not in allowlist)."""
        from src.log_analyzer.config.filter_settings import CommandFilterConfig

        with pytest.raises(ValidationError, match="not in allowlist"):
            CommandFilterConfig(command="rm -rf /")

    def test_command_filter_config_disallowed_ls(self):
        """ls commands should be rejected (not in allowlist)."""
        from src.log_analyzer.config.filter_settings import CommandFilterConfig

        with pytest.raises(ValidationError, match="not in allowlist"):
            CommandFilterConfig(command="ls -la")

    def test_command_filter_config_empty_command(self):
        """Empty command should be rejected."""
        from src.log_analyzer.config.filter_settings import CommandFilterConfig

        with pytest.raises(ValidationError):
            CommandFilterConfig(command="")


class TestLineRangeFilterConfig:
    """Tests for LineRangeFilterConfig Pydantic model."""

    def test_line_range_filter_config_first_n_positive(self):
        """first_n with positive value should be valid."""
        from src.log_analyzer.config.filter_settings import LineRangeFilterConfig

        config = LineRangeFilterConfig(first_n=100)
        assert config.first_n == 100
        assert config.last_n is None

    def test_line_range_filter_config_last_n_positive(self):
        """last_n with positive value should be valid."""
        from src.log_analyzer.config.filter_settings import LineRangeFilterConfig

        config = LineRangeFilterConfig(last_n=500)
        assert config.last_n == 500
        assert config.first_n is None

    def test_line_range_filter_config_first_n_zero_invalid(self):
        """first_n with zero should be invalid (must be > 0)."""
        from src.log_analyzer.config.filter_settings import LineRangeFilterConfig

        with pytest.raises(ValidationError, match="greater than 0"):
            LineRangeFilterConfig(first_n=0)

    def test_line_range_filter_config_last_n_negative_invalid(self):
        """last_n with negative value should be invalid."""
        from src.log_analyzer.config.filter_settings import LineRangeFilterConfig

        with pytest.raises(ValidationError, match="greater than 0"):
            LineRangeFilterConfig(last_n=-10)

    def test_line_range_filter_config_both_none(self):
        """Both first_n and last_n as None should be valid."""
        from src.log_analyzer.config.filter_settings import LineRangeFilterConfig

        config = LineRangeFilterConfig()
        assert config.first_n is None
        assert config.last_n is None


class TestTimestampFilterConfig:
    """Tests for TimestampFilterConfig Pydantic model."""

    def test_timestamp_filter_config_valid_datetime(self):
        """Valid datetime strings should be accepted."""
        from src.log_analyzer.config.filter_settings import TimestampFilterConfig

        config = TimestampFilterConfig(
            start_time="2025-01-15 10:00:00",
            end_time="2025-01-15 11:00:00"
        )
        assert config.start_time == "2025-01-15 10:00:00"
        assert config.end_time == "2025-01-15 11:00:00"
        assert config.format == "%Y-%m-%d %H:%M:%S"

    def test_timestamp_filter_config_custom_format(self):
        """Custom datetime format should be supported."""
        from src.log_analyzer.config.filter_settings import TimestampFilterConfig

        config = TimestampFilterConfig(
            start_time="2025-01-15",
            format="%Y-%m-%d"
        )
        assert config.start_time == "2025-01-15"
        assert config.format == "%Y-%m-%d"

    def test_timestamp_filter_config_invalid_datetime_format(self):
        """Datetime string not matching format should raise ValidationError."""
        from src.log_analyzer.config.filter_settings import TimestampFilterConfig

        # Date doesn't match default format
        with pytest.raises(ValidationError, match="time data"):
            TimestampFilterConfig(start_time="2025-01-15")  # Missing time

        # Invalid datetime
        with pytest.raises(ValidationError):
            TimestampFilterConfig(start_time="not-a-date")

    def test_timestamp_filter_config_only_start_time(self):
        """Only start_time should be valid (no end_time)."""
        from src.log_analyzer.config.filter_settings import TimestampFilterConfig

        config = TimestampFilterConfig(start_time="2025-01-15 10:00:00")
        assert config.start_time == "2025-01-15 10:00:00"
        assert config.end_time is None

    def test_timestamp_filter_config_only_end_time(self):
        """Only end_time should be valid (no start_time)."""
        from src.log_analyzer.config.filter_settings import TimestampFilterConfig

        config = TimestampFilterConfig(end_time="2025-01-15 11:00:00")
        assert config.start_time is None
        assert config.end_time == "2025-01-15 11:00:00"

    def test_timestamp_filter_config_no_times(self):
        """No start_time or end_time should be valid."""
        from src.log_analyzer.config.filter_settings import TimestampFilterConfig

        config = TimestampFilterConfig()
        assert config.start_time is None
        assert config.end_time is None
        assert config.format == "%Y-%m-%d %H:%M:%S"  # Default format
