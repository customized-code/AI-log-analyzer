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

"""Tests for CommandFilter implementation."""

import pytest
from src.log_analyzer.logs.filters.contracts import LogFilter


class TestCommandFilter:
    """Test suite for CommandFilter implementation."""

    def test_command_filter_implements_log_filter_interface(self):
        """CommandFilter must implement LogFilter interface."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        # Should be a subclass of LogFilter
        assert issubclass(CommandFilter, LogFilter)

    def test_command_filter_grep_allowed(self):
        """grep commands should be allowed."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        # Should initialize without error
        filter_obj = CommandFilter(command="grep ERROR")
        assert filter_obj is not None

    def test_command_filter_sed_allowed(self):
        """sed commands should be allowed."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        filter_obj = CommandFilter(command="sed 's/foo/bar/'")
        assert filter_obj is not None

    def test_command_filter_awk_allowed(self):
        """awk commands should be allowed."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        filter_obj = CommandFilter(command="awk '{print $1}'")
        assert filter_obj is not None

    def test_command_filter_tail_allowed(self):
        """tail commands should be allowed."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        filter_obj = CommandFilter(command="tail -n 100")
        assert filter_obj is not None

    def test_command_filter_head_allowed(self):
        """head commands should be allowed."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        filter_obj = CommandFilter(command="head -n 50")
        assert filter_obj is not None

    def test_command_filter_disallowed_rm_raises(self):
        """rm commands should be rejected at initialization."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        with pytest.raises(ValueError, match="not in allowlist"):
            CommandFilter(command="rm -rf /")

    def test_command_filter_disallowed_ls_raises(self):
        """ls commands should be rejected at initialization."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        with pytest.raises(ValueError, match="not in allowlist"):
            CommandFilter(command="ls -la")

    def test_command_filter_disallowed_cat_raises(self):
        """cat commands should be rejected at initialization."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        with pytest.raises(ValueError, match="not in allowlist"):
            CommandFilter(command="cat /etc/passwd")

    def test_command_filter_empty_command_raises(self):
        """Empty command should be rejected."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        with pytest.raises(ValueError, match="empty"):
            CommandFilter(command="")

    def test_command_filter_whitespace_only_raises(self):
        """Whitespace-only command should be rejected."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        with pytest.raises(ValueError, match="empty"):
            CommandFilter(command="   ")

    def test_command_filter_get_command(self):
        """CommandFilter should expose the command for SSH execution."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        filter_obj = CommandFilter(command="grep ERROR")
        # Should have a method to get the command for SSH pipeline
        assert hasattr(filter_obj, 'get_command')
        assert filter_obj.get_command() == "grep ERROR"

    def test_command_filter_apply_not_implemented(self):
        """apply() method should raise NotImplementedError (SSH-only filter)."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        filter_obj = CommandFilter(command="grep ERROR")

        # CommandFilter is SSH-only, apply() should not be used
        with pytest.raises(NotImplementedError):
            filter_obj.apply("2025-01-15 10:00:00 ERROR Connection failed")

    def test_command_filter_name_method(self):
        """name() method should return descriptive filter name."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        filter_obj = CommandFilter(command="grep ERROR")
        assert "CommandFilter" in filter_obj.name()
        assert "grep ERROR" in filter_obj.name()

    def test_command_filter_complex_grep(self):
        """Complex grep commands with flags should be allowed."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        filter_obj = CommandFilter(command="grep -i -E '(ERROR|CRITICAL)'")
        assert filter_obj.get_command() == "grep -i -E '(ERROR|CRITICAL)'"

    def test_command_filter_piped_commands_first_word_validated(self):
        """Piped commands validated by first word only (SSH layer provides additional security)."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        # First word "grep" is in allowlist, so this passes initial validation
        # SSH execution layer will handle pipe security
        filter_obj = CommandFilter(command="grep ERROR | head -n 10")
        assert filter_obj.get_command() == "grep ERROR | head -n 10"

        # First word not in allowlist should still fail
        with pytest.raises(ValueError, match="not in allowlist"):
            CommandFilter(command="cat /var/log/app.log | grep ERROR")

    def test_command_filter_command_injection_attempt(self):
        """Command injection attempts should be caught by allowlist."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        # Semicolon command chaining
        with pytest.raises(ValueError, match="not in allowlist"):
            CommandFilter(command=";rm -rf /")

        # Ampersand background execution
        with pytest.raises(ValueError, match="not in allowlist"):
            CommandFilter(command="&& rm -rf /")

    def test_command_filter_leading_whitespace_handled(self):
        """Commands with leading whitespace should work."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        filter_obj = CommandFilter(command="  grep ERROR")
        # Should strip whitespace and validate first word
        assert filter_obj is not None

    def test_command_filter_case_sensitive_allowlist(self):
        """Allowlist should be case-sensitive (GREP != grep)."""
        from src.log_analyzer.logs.filters.command_filter import CommandFilter

        # Lowercase allowed
        filter_obj = CommandFilter(command="grep ERROR")
        assert filter_obj is not None

        # Uppercase not allowed (not in allowlist)
        with pytest.raises(ValueError, match="not in allowlist"):
            CommandFilter(command="GREP ERROR")
