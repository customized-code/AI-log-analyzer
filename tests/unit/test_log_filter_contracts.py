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

"""Contract tests for LogFilter interface."""

import pytest
from abc import ABC


class TestLogFilterContract:
    """Test suite for LogFilter interface contract compliance."""

    def test_log_filter_has_apply_method(self):
        """Contract: LogFilter must have apply() method."""
        from src.log_analyzer.logs.filters.contracts import LogFilter

        assert hasattr(LogFilter, 'apply'), "LogFilter must have apply() method"
        # Verify it's abstract
        assert getattr(LogFilter.apply, '__isabstractmethod__', False), \
            "apply() must be an abstract method"

    def test_log_filter_has_name_method(self):
        """Contract: LogFilter must have name() method for debugging."""
        from src.log_analyzer.logs.filters.contracts import LogFilter

        assert hasattr(LogFilter, 'name'), "LogFilter must have name() method"
        # Verify it's abstract
        assert getattr(LogFilter.name, '__isabstractmethod__', False), \
            "name() must be an abstract method"

    def test_log_filter_is_abstract(self):
        """Contract: Cannot instantiate LogFilter directly."""
        from src.log_analyzer.logs.filters.contracts import LogFilter

        # LogFilter should be abstract
        assert issubclass(LogFilter, ABC), "LogFilter must inherit from ABC"

        # Should raise TypeError when trying to instantiate
        with pytest.raises(TypeError, match="Can't instantiate abstract class"):
            LogFilter()

    def test_log_filter_apply_signature(self):
        """Contract: apply() must accept line parameter and return bool."""
        from src.log_analyzer.logs.filters.contracts import LogFilter
        import inspect

        # Get apply method signature
        sig = inspect.signature(LogFilter.apply)
        params = list(sig.parameters.keys())

        # Should have 'self' and 'line' parameters
        assert 'line' in params, "apply() must have 'line' parameter"

        # Check annotation if present
        if 'line' in sig.parameters:
            param = sig.parameters['line']
            if param.annotation != inspect.Parameter.empty:
                assert param.annotation == str, "line parameter should be annotated as str"

        # Check return annotation if present
        if sig.return_annotation != inspect.Signature.empty:
            assert sig.return_annotation == bool, "apply() should return bool"

    def test_log_filter_name_signature(self):
        """Contract: name() must return str."""
        from src.log_analyzer.logs.filters.contracts import LogFilter
        import inspect

        # Get name method signature
        sig = inspect.signature(LogFilter.name)

        # Should only have 'self' parameter
        params = list(sig.parameters.keys())
        assert len(params) == 1 and params[0] == 'self', \
            "name() should only have 'self' parameter"

        # Check return annotation if present
        if sig.return_annotation != inspect.Signature.empty:
            assert sig.return_annotation == str, "name() should return str"

    def test_concrete_filter_must_implement_both_methods(self):
        """Contract: Concrete filters must implement apply() and name()."""
        from src.log_analyzer.logs.filters.contracts import LogFilter

        # Create a filter that only implements apply()
        class IncompleteFilter(LogFilter):
            def apply(self, line: str) -> bool:
                return True
            # Missing name() method

        # Should raise TypeError when trying to instantiate
        with pytest.raises(TypeError, match="Can't instantiate abstract class"):
            IncompleteFilter()

        # Create a complete filter
        class CompleteFilter(LogFilter):
            def apply(self, line: str) -> bool:
                return True

            def name(self) -> str:
                return "CompleteFilter"

        # Should instantiate successfully
        filter_instance = CompleteFilter()
        assert filter_instance.apply("test line") is True
        assert filter_instance.name() == "CompleteFilter"

    def test_log_filter_supports_context_manager(self):
        """Contract: LogFilter should support context manager protocol (optional)."""
        from src.log_analyzer.logs.filters.contracts import LogFilter

        # Check if __enter__ and __exit__ methods exist
        # This is optional but recommended
        has_enter = hasattr(LogFilter, '__enter__')
        has_exit = hasattr(LogFilter, '__exit__')

        # If one exists, both should exist
        if has_enter or has_exit:
            assert has_enter and has_exit, \
                "If context manager is supported, both __enter__ and __exit__ must be present"
