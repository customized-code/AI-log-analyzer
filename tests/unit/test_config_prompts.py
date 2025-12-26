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

"""Unit tests for prompt configuration system."""

import pytest
from pathlib import Path
from typing import Dict, Any

from src.log_analyzer.config.prompts import (
    PromptDefinition,
    SystemPrompts,
    UserPrompts,
    PromptConfig,
    PromptLoader,
    YAMLPromptLoader
)


# ==============================================================================
# Phase 1.1: PromptDefinition Model Tests
# ==============================================================================

class TestPromptDefinition:
    """Test PromptDefinition class."""

    def test_create_prompt_definition(self):
        """Should create a PromptDefinition with required fields"""
        prompt = PromptDefinition(
            content="Test prompt content",
            description="Test description",
            supports_templating=False
        )

        assert prompt.content == "Test prompt content"
        assert prompt.description == "Test description"
        assert prompt.supports_templating is False
        assert prompt.required_variables == []

    def test_render_static_prompt(self):
        """Should render static prompt without variables"""
        prompt = PromptDefinition(
            content="This is a static prompt",
            description="Static test",
            supports_templating=False
        )

        result = prompt.render()
        assert result == "This is a static prompt"

    def test_render_templated_prompt(self):
        """Should render templated prompt with variables"""
        prompt = PromptDefinition(
            content="Hello {name}, your order {order_id} is ready",
            description="Templated greeting",
            supports_templating=True,
            required_variables=["name", "order_id"]
        )

        result = prompt.render(name="Alice", order_id="12345")
        assert result == "Hello Alice, your order 12345 is ready"

    def test_render_missing_required_variable_raises_error(self):
        """Should raise ValueError when required variable is missing"""
        prompt = PromptDefinition(
            content="User {username} logged in",
            description="Login notification",
            supports_templating=True,
            required_variables=["username"]
        )

        with pytest.raises(ValueError, match="Missing required variables"):
            prompt.render()  # Missing username

    def test_render_partial_variables_raises_error(self):
        """Should raise error when only some required variables provided"""
        prompt = PromptDefinition(
            content="{greeting} {name}, welcome to {system}",
            description="Welcome message",
            supports_templating=True,
            required_variables=["greeting", "name", "system"]
        )

        with pytest.raises(ValueError, match="Missing required variables"):
            prompt.render(greeting="Hello")  # Missing name and system

    def test_render_extra_variables_ignored(self):
        """Should ignore extra variables not in template"""
        prompt = PromptDefinition(
            content="Message: {msg}",
            description="Simple message",
            supports_templating=True,
            required_variables=["msg"]
        )

        result = prompt.render(msg="test", extra="ignored")
        assert result == "Message: test"


# ==============================================================================
# Phase 1.2: PromptConfig Model Tests
# ==============================================================================

class TestPromptConfig:
    """Test PromptConfig class."""

    def test_create_prompt_config(self):
        """Should create PromptConfig with system and user prompts"""
        system_prompts = SystemPrompts(
            log_analysis=PromptDefinition(
                content="Analyze logs",
                description="Log analysis",
                supports_templating=False
            ),
            hypothesis_generation=PromptDefinition(
                content="Generate hypotheses",
                description="Hypothesis gen",
                supports_templating=False
            )
        )

        user_prompts = UserPrompts(
            initial_analysis=PromptDefinition(
                content="Initial prompt",
                description="Initial",
                supports_templating=False
            ),
            followup_query=PromptDefinition(
                content="Followup: {question}",
                description="Followup",
                supports_templating=True,
                required_variables=["question"]
            )
        )

        config = PromptConfig(
            version="1.0.0",
            system=system_prompts,
            user=user_prompts
        )

        assert config.version == "1.0.0"
        assert config.system.log_analysis.content == "Analyze logs"
        assert config.user.followup_query.supports_templating is True

    def test_get_system_prompt_by_key(self):
        """Should retrieve system prompt by key"""
        system_prompts = SystemPrompts(
            log_analysis=PromptDefinition(
                content="Test analysis prompt",
                description="Test",
                supports_templating=False
            ),
            hypothesis_generation=PromptDefinition(
                content="Test hypothesis prompt",
                description="Test",
                supports_templating=False
            )
        )

        config = PromptConfig(
            version="1.0.0",
            system=system_prompts,
            user=UserPrompts(
                initial_analysis=PromptDefinition(content="", description="", supports_templating=False),
                followup_query=PromptDefinition(content="", description="", supports_templating=False)
            )
        )

        result = config.get_system_prompt("log_analysis")
        assert result == "Test analysis prompt"

        result = config.get_system_prompt("hypothesis_generation")
        assert result == "Test hypothesis prompt"

    def test_get_system_prompt_invalid_key_raises_error(self):
        """Should raise KeyError for invalid system prompt key"""
        config = PromptConfig(
            version="1.0.0",
            system=SystemPrompts(
                log_analysis=PromptDefinition(content="", description="", supports_templating=False),
                hypothesis_generation=PromptDefinition(content="", description="", supports_templating=False)
            ),
            user=UserPrompts(
                initial_analysis=PromptDefinition(content="", description="", supports_templating=False),
                followup_query=PromptDefinition(content="", description="", supports_templating=False)
            )
        )

        with pytest.raises(KeyError):
            config.get_system_prompt("invalid_key")

    def test_get_user_prompt_static(self):
        """Should retrieve static user prompt"""
        user_prompts = UserPrompts(
            initial_analysis=PromptDefinition(
                content="Analyze the logs",
                description="Initial analysis",
                supports_templating=False
            ),
            followup_query=PromptDefinition(content="", description="", supports_templating=False)
        )

        config = PromptConfig(
            version="1.0.0",
            system=SystemPrompts(
                log_analysis=PromptDefinition(content="", description="", supports_templating=False),
                hypothesis_generation=PromptDefinition(content="", description="", supports_templating=False)
            ),
            user=user_prompts
        )

        result = config.get_user_prompt("initial_analysis")
        assert result == "Analyze the logs"

    def test_get_user_prompt_templated(self):
        """Should retrieve and render templated user prompt"""
        user_prompts = UserPrompts(
            initial_analysis=PromptDefinition(content="", description="", supports_templating=False),
            followup_query=PromptDefinition(
                content="Context: {context}\nQuestion: {question}",
                description="Followup",
                supports_templating=True,
                required_variables=["context", "question"]
            )
        )

        config = PromptConfig(
            version="1.0.0",
            system=SystemPrompts(
                log_analysis=PromptDefinition(content="", description="", supports_templating=False),
                hypothesis_generation=PromptDefinition(content="", description="", supports_templating=False)
            ),
            user=user_prompts
        )

        result = config.get_user_prompt(
            "followup_query",
            context="Previous analysis",
            question="What caused the error?"
        )
        assert "Context: Previous analysis" in result
        assert "Question: What caused the error?" in result


# ==============================================================================
# Phase 1.3: YAML Loader Tests
# ==============================================================================

class TestYAMLPromptLoader:
    """Test YAMLPromptLoader class."""

    def test_load_from_yaml_file(self, tmp_path):
        """Should load prompts from YAML file"""
        yaml_content = """
version: "1.0.0"

prompts:
  system:
    log_analysis:
      content: "Analyze these logs"
      description: "Log analysis prompt"
      supports_templating: false
    hypothesis_generation:
      content: "Generate hypotheses"
      description: "Hypothesis prompt"
      supports_templating: false
  user:
    initial_analysis:
      content: "Initial analysis"
      description: "Initial prompt"
      supports_templating: false
    followup_query:
      content: "{context} {question}"
      description: "Followup"
      supports_templating: true
      required_variables: ["context", "question"]
"""
        yaml_file = tmp_path / "prompts.yaml"
        yaml_file.write_text(yaml_content)

        loader = YAMLPromptLoader(config_path=str(yaml_file))
        config = loader.load()

        assert config.version == "1.0.0"
        assert config.system.log_analysis.content == "Analyze these logs"
        assert config.user.followup_query.supports_templating is True

    def test_load_with_missing_file_uses_defaults(self):
        """Should use defaults when YAML file is missing"""
        loader = YAMLPromptLoader(config_path="/nonexistent/prompts.yaml")
        config = loader.load()

        # Should return defaults
        assert config is not None
        assert config.version == "1.0.0"
        assert hasattr(config.system, 'log_analysis')
        assert hasattr(config.system, 'hypothesis_generation')

    def test_load_with_invalid_yaml_uses_defaults(self, tmp_path):
        """Should use defaults when YAML is malformed"""
        yaml_file = tmp_path / "invalid.yaml"
        yaml_file.write_text("invalid: yaml: content: [[[")

        loader = YAMLPromptLoader(config_path=str(yaml_file))
        config = loader.load()

        # Should fallback to defaults
        assert config is not None
        assert config.version == "1.0.0"

    def test_defaults_contain_all_required_prompts(self):
        """Should have all required prompts in defaults"""
        loader = YAMLPromptLoader()
        config = loader.load()

        # Verify all required system prompts exist
        assert hasattr(config.system, 'log_analysis')
        assert hasattr(config.system, 'hypothesis_generation')
        assert config.system.log_analysis.content != ""
        assert config.system.hypothesis_generation.content != ""

        # Verify all required user prompts exist
        assert hasattr(config.user, 'initial_analysis')
        assert hasattr(config.user, 'followup_query')
        assert config.user.initial_analysis.content != ""
        assert config.user.followup_query.content != ""

    def test_load_preserves_multiline_content(self, tmp_path):
        """Should preserve multiline YAML content"""
        yaml_content = """
version: "1.0.0"

prompts:
  system:
    log_analysis:
      content: |
        Line 1
        Line 2
        Line 3
      description: "Multiline test"
      supports_templating: false
    hypothesis_generation:
      content: "Test"
      description: "Test"
      supports_templating: false
  user:
    initial_analysis:
      content: "Test"
      description: "Test"
      supports_templating: false
    followup_query:
      content: "Test"
      description: "Test"
      supports_templating: false
"""
        yaml_file = tmp_path / "prompts.yaml"
        yaml_file.write_text(yaml_content)

        loader = YAMLPromptLoader(config_path=str(yaml_file))
        config = loader.load()

        assert "Line 1" in config.system.log_analysis.content
        assert "Line 2" in config.system.log_analysis.content
        assert "Line 3" in config.system.log_analysis.content
