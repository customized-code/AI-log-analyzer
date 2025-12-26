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

"""Filter configuration settings (Pydantic models)."""

import re
from datetime import datetime
from typing import ClassVar, List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


class RegexFilterConfig(BaseModel):
    """
    Configuration for regex-based filtering.

    Attributes:
        include_patterns: List of regex patterns. Lines must match at least one pattern.
        exclude_patterns: List of regex patterns. Lines must not match any pattern.

    Example:
        config = RegexFilterConfig(
            include_patterns=["ERROR", "CRITICAL"],
            exclude_patterns=["DEBUG"]
        )
    """

    include_patterns: Optional[List[str]] = Field(
        default=None,
        description="Lines must match at least one of these regex patterns"
    )
    exclude_patterns: Optional[List[str]] = Field(
        default=None,
        description="Lines must not match any of these regex patterns"
    )

    @field_validator('include_patterns', 'exclude_patterns')
    @classmethod
    def validate_regex(cls, patterns: Optional[List[str]]) -> Optional[List[str]]:
        """Validate that all patterns compile as valid regex."""
        if patterns:
            for pattern in patterns:
                try:
                    re.compile(pattern)
                except re.error as e:
                    raise ValueError(f"Invalid regex pattern '{pattern}': {e}")
        return patterns


class CommandFilterConfig(BaseModel):
    """
    Configuration for command-based filtering (SSH sources only).

    Security: Only grep, sed, awk, tail, head commands are allowed.

    Attributes:
        command: Shell command for filtering (must start with allowed command)

    Example:
        config = CommandFilterConfig(command="grep -i error")
    """

    command: str = Field(description="Filter command (SSH only)")

    ALLOWED_COMMANDS: ClassVar[List[str]] = ['grep', 'sed', 'awk', 'tail', 'head']

    @field_validator('command')
    @classmethod
    def validate_command_allowlist(cls, cmd: str) -> str:
        """Ensure command starts with allowed prefix."""
        if not cmd or not cmd.strip():
            raise ValueError("Command cannot be empty")

        first_word = cmd.strip().split()[0]
        if first_word not in cls.ALLOWED_COMMANDS:
            raise ValueError(
                f"Command '{first_word}' not in allowlist: {cls.ALLOWED_COMMANDS}"
            )
        return cmd


class LineRangeFilterConfig(BaseModel):
    """
    Configuration for line range filtering.

    Attributes:
        first_n: Get first N lines (mutually exclusive with last_n)
        last_n: Get last N lines (mutually exclusive with first_n)

    Example:
        config = LineRangeFilterConfig(last_n=1000)
    """

    first_n: Optional[int] = Field(
        default=None,
        gt=0,
        description="Get first N lines"
    )
    last_n: Optional[int] = Field(
        default=None,
        gt=0,
        description="Get last N lines"
    )


class TimestampFilterConfig(BaseModel):
    """
    Configuration for timestamp-based filtering.

    Attributes:
        start_time: Start datetime (inclusive)
        end_time: End datetime (inclusive)
        format: Datetime format string (default: "%Y-%m-%d %H:%M:%S")

    Example:
        config = TimestampFilterConfig(
            start_time="2025-01-15 10:00:00",
            end_time="2025-01-15 11:00:00"
        )
    """

    start_time: Optional[str] = Field(
        default=None,
        description="Start datetime (inclusive)"
    )
    end_time: Optional[str] = Field(
        default=None,
        description="End datetime (inclusive)"
    )
    format: str = Field(
        default="%Y-%m-%d %H:%M:%S",
        description="Datetime format string"
    )

    @model_validator(mode='after')
    def validate_datetime_format(self):
        """Validate datetime strings can be parsed with given format."""
        if self.start_time:
            try:
                datetime.strptime(self.start_time, self.format)
            except ValueError as e:
                raise ValueError(
                    f"Invalid datetime '{self.start_time}' for format '{self.format}': {e}"
                )
        if self.end_time:
            try:
                datetime.strptime(self.end_time, self.format)
            except ValueError as e:
                raise ValueError(
                    f"Invalid datetime '{self.end_time}' for format '{self.format}': {e}"
                )
        return self
