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

"""Integration tests for CLI --prompt-config flag."""

import pytest
import sys
from io import StringIO
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

from src.log_analyzer.cli.main import main


@pytest.mark.integration
class TestCLIPromptConfig:
    """Test CLI --prompt-config flag for loading custom prompt configurations"""

    @pytest.fixture
    def sample_log_file(self, tmp_path):
        """Create a temporary log file"""
        log_file = tmp_path / "test.log"
        log_file.write_text(
            "2025-01-15 10:30:00 ERROR Connection timeout\n"
            "2025-01-15 10:30:05 ERROR Database connection failed\n"
            "2025-01-15 10:30:10 WARNING Retry attempt 1\n"
        )
        return str(log_file)

    @pytest.fixture
    def custom_prompt_file(self, tmp_path):
        """Create a custom prompt configuration file"""
        prompt_file = tmp_path / "custom_prompts.yaml"
        prompt_file.write_text("""
version: "1.0.0"

prompts:
  system:
    log_analysis:
      content: |
        You are a SECURITY-FOCUSED SRE analyzing logs for security incidents.
        Focus on authentication failures, unauthorized access, and intrusion attempts.
      description: "Security-focused system prompt"
      supports_templating: false

    hypothesis_generation:
      content: |
        You are a security expert generating security-focused hypotheses.
        Generate hypotheses with:
        - description: Security incident description
        - confidence: Score 0.0-1.0
        - supporting_evidence: Security indicators
        - missing_data: Missing security telemetry
        - assumptions: Security assumptions
        - validation_steps: Security validation commands

        Return ONLY valid JSON in this exact format:
        {
          "hypotheses": [
            {
              "description": "...",
              "confidence": 0.85,
              "supporting_evidence": ["...", "..."],
              "missing_data": ["..."],
              "assumptions": ["..."],
              "validation_steps": [
                {"command": "...", "purpose": "...", "expected_output": "..."}
              ]
            }
          ]
        }
      description: "Security-focused hypothesis generation"
      supports_templating: false

  user:
    initial_analysis:
      content: "Analyze these log entries for SECURITY ISSUES and potential intrusions. Flag unauthorized access attempts."
      description: "Security-focused initial analysis"
      supports_templating: false

    followup_query:
      content: "{context}\\n\\nUser question: {question}\\n\\nProvide a security-focused answer."
      description: "Security-focused follow-up query"
      supports_templating: true
      required_variables: ["context", "question"]
""")
        return str(prompt_file)

    @pytest.fixture
    def mock_llm_provider(self):
        """Mock LLM provider for testing"""
        provider = Mock()
        provider.analyze_logs.return_value = "Security Analysis: Potential unauthorized access detected"
        provider.generate_hypotheses.return_value = [
            {
                'description': 'Unauthorized database access attempt',
                'confidence': 0.85,
                'supporting_evidence': ['Multiple failed connection attempts'],
                'validation_steps': []
            }
        ]
        provider.health_check.return_value = True
        return provider

    def test_analyze_with_custom_prompt_config(
        self, sample_log_file, custom_prompt_file, mock_llm_provider, monkeypatch
    ):
        """Test analyze command with --prompt-config flag"""
        # Set up CLI arguments
        test_args = [
            'log-analyzer',
            'analyze',
            sample_log_file,
            '--provider', 'openai',
            '--api-key', 'test-key',
            '--prompt-config', custom_prompt_file
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock LLM provider creation and verify custom prompt is used
        def mock_create(llm_settings, prompt_config=None):
            # Verify prompt_config is not None
            assert prompt_config is not None, "prompt_config should be passed to factory"

            # Verify it loaded our custom prompt
            log_analysis_prompt = prompt_config.get_system_prompt("log_analysis")
            assert "SECURITY-FOCUSED" in log_analysis_prompt, \
                f"Expected custom security prompt, got: {log_analysis_prompt[:100]}"

            return mock_llm_provider

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', side_effect=mock_create):
            captured_output = StringIO()
            with patch('sys.stdout', captured_output):
                exit_code = main()

        # Verify success
        assert exit_code == 0
        output = captured_output.getvalue()

        # Verify analysis ran
        assert mock_llm_provider.analyze_logs.called

    def test_analyze_with_nonexistent_prompt_config_fails(
        self, sample_log_file, mock_llm_provider, monkeypatch
    ):
        """Test analyze command with nonexistent --prompt-config file shows error"""
        # Set up CLI arguments with non-existent file
        test_args = [
            'log-analyzer',
            'analyze',
            sample_log_file,
            '--provider', 'openai',
            '--api-key', 'test-key',
            '--prompt-config', '/nonexistent/prompts.yaml'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', return_value=mock_llm_provider):
            captured_error = StringIO()
            with patch('sys.stderr', captured_error):
                exit_code = main()

        # Should fail with non-zero exit code
        assert exit_code != 0
        error_output = captured_error.getvalue()
        assert 'prompt' in error_output.lower() or 'not found' in error_output.lower()

    def test_analyze_without_prompt_config_uses_default(
        self, sample_log_file, mock_llm_provider, monkeypatch
    ):
        """Test analyze command without --prompt-config uses default prompts"""
        # Set up CLI arguments without --prompt-config
        test_args = [
            'log-analyzer',
            'analyze',
            sample_log_file,
            '--provider', 'openai',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Mock LLM provider creation and verify default prompt is used
        def mock_create(llm_settings, prompt_config=None):
            # Should still have prompt_config (loaded from defaults)
            assert prompt_config is not None

            # Verify it's using default (non-security) prompt
            log_analysis_prompt = prompt_config.get_system_prompt("log_analysis")
            assert "SECURITY-FOCUSED" not in log_analysis_prompt, \
                "Should use default prompt, not security-focused"
            assert "expert SRE" in log_analysis_prompt, \
                f"Expected default SRE prompt, got: {log_analysis_prompt[:100]}"

            return mock_llm_provider

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', side_effect=mock_create):
            exit_code = main()

        assert exit_code == 0

    def test_repl_with_custom_prompt_config(
        self, sample_log_file, custom_prompt_file, mock_llm_provider, monkeypatch
    ):
        """Test REPL command with --prompt-config flag"""
        # Set up CLI arguments
        test_args = [
            'log-analyzer',
            'repl',
            sample_log_file,
            '--provider', 'openai',
            '--api-key', 'test-key',
            '--prompt-config', custom_prompt_file
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Simulate user exiting REPL immediately
        user_inputs = ['exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        # Mock LLM provider creation and verify custom prompt is used
        def mock_create(llm_settings, prompt_config=None):
            # Verify prompt_config is not None
            assert prompt_config is not None

            # Verify it loaded our custom security prompt
            log_analysis_prompt = prompt_config.get_system_prompt("log_analysis")
            assert "SECURITY-FOCUSED" in log_analysis_prompt

            return mock_llm_provider

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', side_effect=mock_create):
            with patch('builtins.input', side_effect=mock_input):
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        # Verify REPL started and exited successfully
        assert exit_code == 0

    def test_repl_without_prompt_config_uses_default(
        self, sample_log_file, mock_llm_provider, monkeypatch
    ):
        """Test REPL command without --prompt-config uses default prompts"""
        # Set up CLI arguments without --prompt-config
        test_args = [
            'log-analyzer',
            'repl',
            sample_log_file,
            '--provider', 'openai',
            '--api-key', 'test-key'
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Simulate user exiting REPL immediately
        user_inputs = ['exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        # Mock LLM provider creation and verify default prompt is used
        def mock_create(llm_settings, prompt_config=None):
            assert prompt_config is not None

            # Verify default prompt
            log_analysis_prompt = prompt_config.get_system_prompt("log_analysis")
            assert "SECURITY-FOCUSED" not in log_analysis_prompt
            assert "expert SRE" in log_analysis_prompt

            return mock_llm_provider

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', side_effect=mock_create):
            with patch('builtins.input', side_effect=mock_input):
                exit_code = main()

        assert exit_code == 0

    def test_custom_prompt_config_persists_through_repl_session(
        self, sample_log_file, custom_prompt_file, mock_llm_provider, monkeypatch
    ):
        """Test custom prompt config is used throughout REPL session"""
        test_args = [
            'log-analyzer',
            'repl',
            sample_log_file,
            '--provider', 'openai',
            '--api-key', 'test-key',
            '--prompt-config', custom_prompt_file
        ]
        monkeypatch.setattr(sys, 'argv', test_args)

        # Simulate REPL interaction: analyze, then ask question, then exit
        user_inputs = ['analyze', 'What security issues were found?', 'exit']
        input_iter = iter(user_inputs)

        def mock_input(prompt=''):
            return next(input_iter)

        prompt_config_passed = []

        def mock_create(llm_settings, prompt_config=None):
            # Track that prompt_config was passed
            prompt_config_passed.append(prompt_config)
            return mock_llm_provider

        with patch('src.log_analyzer.llm.factory.LLMProviderFactory.create', side_effect=mock_create):
            with patch('builtins.input', side_effect=mock_input):
                captured_output = StringIO()
                with patch('sys.stdout', captured_output):
                    exit_code = main()

        # Verify prompt config was loaded and used
        assert exit_code == 0
        assert len(prompt_config_passed) > 0
        assert prompt_config_passed[0] is not None

        # Verify analyze was called (which would use the custom prompt)
        assert mock_llm_provider.analyze_logs.called
