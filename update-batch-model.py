#!/usr/bin/env python3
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

"""
Batch Configuration Updater for AI Log Analyzer

This script updates batch.yaml configuration files with model settings from llm_models.yaml.
It also validates log source syntax and migrates API keys to .env for security.

Features:
- Reads model configuration from config/llm_models.yaml
- Updates batch.yaml with:
  - Default model for specified provider
  - max_tokens from model definition
  - timeout (default: 60 seconds)
  - **REMOVES api_key field (migrated to .env for security)**
- Supports .env fallback for provider and model selection
- Validates log sources:
  - Local file paths
  - SSH URI syntax (user@host:/path, optional port and sudo)
  - Filter configuration
- Supports dry-run and validate-only modes

Security Migration:
  API keys are automatically removed from YAML and should be stored in .env:
    export OPENAI_API_KEY=sk-proj-...
    export Author_API_KEY=sk-ant-...

Usage Examples:

    # Update batch config and remove api_key
    ./update-batch-model.py --batch-config config/batch.yaml

    # Preview changes without writing (dry-run)
    ./update-batch-model.py --batch-config config/batch.yaml --dry-run

    # Validate log sources without updating
    ./update-batch-model.py --batch-config config/batch.yaml --validate-only

    # Use custom model config file
    ./update-batch-model.py --batch-config config/batch.yaml --model-config config/llm_models.custom.yaml

    # CLI API key override (recommended for CI/CD)
    log-analyzer batch config/batch.yaml --api-key sk-proj-...

Requirements:
    - Python 3.9+
    - PyYAML
    - python-dotenv
    - src.log_analyzer module (installed via pip install -e .)

Author: Roy Kim
License: Apache License 2.0
"""

import sys
from scripts.update_batch_config import main

if __name__ == "__main__":
    sys.exit(main())
