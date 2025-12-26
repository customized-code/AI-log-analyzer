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

"""Python 3.8 compatibility tests."""

import pytest
from pathlib import Path


@pytest.mark.unit
class TestPython38Compatibility:
    """Test that codebase uses Python 3.8 compatible syntax"""

    def test_ssh_sudo_uses_typing_tuple(self):
        """Verify ssh_sudo.py uses Tuple from typing, not built-in tuple"""
        file_path = Path("src/log_analyzer/cli/ssh_sudo.py")
        content = file_path.read_text()

        # Should import Tuple from typing
        assert "from typing import" in content
        assert "Tuple" in content or "tuple[" in content  # Will fail if using tuple[

        # Should NOT use lowercase tuple in annotations (PEP 585)
        # This assertion will FAIL until we fix it
        assert "-> tuple[" not in content, "Found PEP 585 syntax (tuple[...]), use Tuple[...] for Python 3.8"

    def test_batch_uses_typing_tuple(self):
        """Verify batch.py uses Tuple from typing, not built-in tuple"""
        file_path = Path("src/log_analyzer/cli/batch.py")
        content = file_path.read_text()

        # Should import Tuple from typing
        assert "from typing import" in content
        assert "Tuple" in content or "tuple[" in content

        # Should NOT use lowercase tuple in annotations
        # This assertion will FAIL until we fix it
        assert "-> tuple[" not in content, "Found PEP 585 syntax (tuple[...]), use Tuple[...] for Python 3.8"
