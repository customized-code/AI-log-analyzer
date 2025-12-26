# Batch Configuration Updater

**Script**: [`update-batch-model.py`](update-batch-model.py)

A TDD-developed utility script that updates `batch.yaml` configuration files with model settings from `llm_models.yaml` and validates log source syntax.

## Features

### 1. Model Configuration Updates
- Reads model configuration from `config/llm_models.yaml`
- Updates `batch.yaml` with:
- **Default model** for specified provider (OpenAI or Author)
- **max_tokens** from model definition
- **timeout** (default: 60 seconds)
- **Preserves**:
- Explicit model overrides
- All other configuration settings
- **Security**:
- **Automatically removes** `api_key` field from YAML (migrated to `.env`)

### 2. Log Source Validation
Validates log sources for proper syntax:
- **Local files**: Validates path format
- **SSH URIs**: Validates format `ssh://user@host/path` with optional:
- Custom port (`:2222`)
- Sudo parameter (`?sudo=true`)
- **Filters**: Validates filter types and configuration
- Supported types: `regex`, `command`, `timestamp`, `line_range`

### 3. Operating Modes
- **Update mode** (default): Updates configuration and writes to file
- **Dry-run mode** (`--dry-run`): Previews changes without writing
- **Validate-only mode** (`--validate-only`): Only validates log sources

---

## API Key Migration to .env

### Security Improvement (v0.1.0+)

Starting in v0.1.0, API keys are **no longer stored in batch YAML files** for security reasons. Instead, API keys should be stored in environment variables via `.env` file.

**Why This Matters**:

- **Old approach**: API keys in YAML files risk accidental commits to version control
- **New approach**: API keys in `.env` file (git-ignored) prevents exposure

### Three-Tier Precedence

API keys are resolved in this order (highest to lowest priority):

1. **CLI flag** (highest): `log-analyzer batch config.yaml --api-key <key>`
2. **YAML config** (deprecated): `llm.api_key` field in batch.yaml
3. **Environment variable** (recommended): `OPENAI_API_KEY` or `Author_API_KEY`

### Migration Steps

#### Option 1: Use .env File (Recommended)

1. Create or edit `.env` file in project root:

```bash
# OpenAI
OPENAI_API_KEY=sk-proj-your-key-here

# Author
Author_API_KEY=sk-ant-your-key-here
```

2. Run update script to remove API key from YAML:

```bash
./update-batch-model.py --batch-config config/batch.yaml
```

3. Verify `.env` is in `.gitignore`:

```bash
echo ".env" >> .gitignore
```

#### Option 2: Use CLI Flag

Pass API key directly via command line:
```bash
log-analyzer batch config/batch.yaml --api-key sk-proj-your-key
```

**Use cases**:
- CI/CD pipelines with secret management
- Temporary overrides for testing
- Different API keys per environment

#### Option 3: Environment Variables

Export environment variables in your shell:
```bash
export OPENAI_API_KEY=sk-proj-your-key
log-analyzer batch config/batch.yaml
```

### Backward Compatibility

**Old YAML configs still work** but show a deprecation warning:

```yaml
llm:
provider: openai
api_key: sk-proj-old-key # DEPRECATED
```

**Warning message**:
```
DeprecationWarning: API key in YAML is deprecated. Use OPENAI_API_KEY
environment variable or --api-key CLI flag.
Run: ./update-batch-model.py --batch-config config/batch.yaml
```

### Example Migration

**Before** (`config/batch.yaml`):
```yaml
llm:
provider: openai
api_key: sk-proj-abc123xyz # Security risk!
model: gpt-4o
```

**After** (`config/batch.yaml`):
```yaml
llm:
provider: openai
# api_key removed - use .env file
model: gpt-4o
```

**`.env` file** (git-ignored):
```bash
OPENAI_API_KEY=sk-proj-abc123xyz
```

---

## Installation

The script is included in the AI Log Analyzer repository. No additional installation required beyond the standard setup:

```bash
# Activate virtual environment
source venv/bin/activate

# Install dependencies (if not already done)
pip install -e .
```

## Usage

### Basic Update
Update batch configuration with model defaults:

```bash
./update-batch-model.py --batch-config config/batch.yaml
```

**Output**:
```
Successfully updated: config/batch.yaml
```

### Dry-Run Mode
Preview changes without modifying the file:

```bash
./update-batch-model.py --batch-config config/batch.yaml --dry-run
```

**Output**:
```yaml
DRY RUN - Changes that would be made:
llm:
provider: openai
model: gpt-4o
temperature: 0.0
max_tokens: 4096
timeout: 60
logs:
sources:
- name: app-logs
path: /var/log/app.log
# ... rest of config
```

### Validate-Only Mode
Validate log source syntax without updating:

```bash
./update-batch-model.py --batch-config config/batch.yaml --validate-only
```

**Output**:
```
Validating log sources in: config/batch.yaml
application-logs: VALID
web-server-logs: VALID
bad-ssh-logs: INVALID
- SSH URI missing username (expected format: ssh://user@host/path)
```

### Custom Model Config
Use a custom `llm_models.yaml` file:

```bash
./update-batch-model.py \
--batch-config config/batch.yaml \
--model-config config/llm_models.custom.yaml
```

## Command-Line Options

```
usage: update-batch-model.py [-h] --batch-config BATCH_CONFIG
[--model-config MODEL_CONFIG]
[--validate-only] [--dry-run]

Update batch.yaml with model configuration from llm_models.yaml

options:
-h, --help show this help message and exit
--batch-config BATCH_CONFIG
Path to batch configuration YAML file
--model-config MODEL_CONFIG
Path to llm_models.yaml file (optional, defaults to
config/llm_models.yaml)
--validate-only Only validate log sources, do not update configuration
--dry-run Preview changes without writing to file
```

## How It Works

### Update Process

1. **Load Model Configuration**
- Reads `config/llm_models.yaml` (or custom path)
- Parses provider models and defaults using `YAMLModelLoader`

2. **Load Batch Configuration**
- Reads existing `batch.yaml` file
- Parses YAML structure

3. **Determine Model**
- If model explicitly specified in `batch.yaml`: **preserve it**
- If model not specified: **use default from llm_models.yaml**

4. **Apply Updates**
- Set `model` field
- Set `max_tokens` from model definition
- Set `timeout` if not specified (default: 60)
- Preserve all other settings

5. **Write Output**
- Write updated configuration to file (unless `--dry-run`)

### Validation Process

1. **Load Batch Configuration**
- Reads `batch.yaml`
- Extracts `logs.sources` section

2. **Validate Each Source**
- Check required fields (`name`, `path`)
- Validate local file paths
- Validate SSH URI format
- Validate filter configurations

3. **Report Results**
- Print validation status for each source
- List specific errors for invalid sources
- Exit with code 0 (all valid) or 1 (errors found)

## Examples

### Example 1: Update OpenAI Batch Config

**Before** (`config/batch.yaml`):
```yaml
llm:
provider: openai
# No model specified

logs:
sources:
- name: app-logs
path: /var/log/app.log
```

**Run**:
```bash
./update-batch-model.py --batch-config config/batch.yaml
```

**After**:
```yaml
llm:
provider: openai
model: gpt-4o # Default from llm_models.yaml
max_tokens: 4096 # From model definition
timeout: 60 # Default

logs:
sources:
- name: app-logs
path: /var/log/app.log
```

### Example 2: Preserve Explicit Model

**Before** (`config/batch.yaml`):
```yaml
llm:
provider: openai
model: gpt-4-turbo # Explicit override
```

**Run**:
```bash
./update-batch-model.py --batch-config config/batch.yaml
```

**After**:
```yaml
llm:
provider: openai
model: gpt-4-turbo # Preserved
max_tokens: 4096 # From gpt-4-turbo definition
timeout: 60
```

### Example 3: Author Provider

**Before** (`config/batch.yaml`):
```yaml
llm:
provider: Author
```

**Run**:
```bash
./update-batch-model.py --batch-config config/batch.yaml
```

**After**:
```yaml
llm:
provider: Author
model: Author-3-5-sonnet-20241022 # Default
max_tokens: 8192 # From model definition
timeout: 60
```

### Example 4: Detect Invalid SSH URI

**Create test config** (`config/bad-batch.yaml`):
```yaml
llm:
provider: openai

logs:
sources:
- name: bad-ssh
path: ssh://web01/var/log/syslog # Missing user@
```

**Run**:
```bash
./update-batch-model.py --batch-config config/bad-batch.yaml --validate-only
```

**Output**:
```
Validating log sources in: config/bad-batch.yaml
bad-ssh: INVALID
- SSH URI missing username (expected format: ssh://user@host/path)
```

### Example 5: Detect Invalid Filter Type

**Create test config** (`config/bad-filters.yaml`):
```yaml
llm:
provider: openai

logs:
sources:
- name: bad-filter
path: /var/log/app.log
filters:
- type: invalid_type # Not supported
```

**Run**:
```bash
./update-batch-model.py --batch-config config/bad-filters.yaml --validate-only
```

**Output**:
```
Validating log sources in: config/bad-filters.yaml
bad-filter: INVALID
- Filter 0: invalid filter type 'invalid_type' (valid types: command, line_range, regex, timestamp)
```

## Architecture

The script follows the AI Log Analyzer's architecture principles:

### TDD Implementation
- **16 comprehensive unit tests** covering all functionality
- **RED-GREEN-REFACTOR** cycle strictly followed
- All tests pass before implementation

### Modularity
- **`BatchConfigUpdater`**: Handles model config loading and batch config updates
- **`LogSourceValidator`**: Validates log source syntax
- **`main()`**: CLI interface with argument parsing

### Reuse
- Uses existing `YAMLModelLoader` from `src.log_analyzer.config.llm_models`
- Follows same configuration precedence as main application
- Compatible with existing `config/llm_models.yaml` format

### Error Handling
- Clear error messages for file not found
- YAML parsing errors
- Validation errors with specific guidance
- Proper exit codes (0 = success, 1 = error)

## Testing

### Run Tests

```bash
# Activate virtual environment
source venv/bin/activate

# Run all tests for the script
python -m pytest tests/unit/test_update_batch_config.py -v

# Run with coverage
python -m pytest tests/unit/test_update_batch_config.py --cov=scripts
```

### Test Coverage

The script has **16 unit tests** covering:
- **BatchConfigUpdater** (5 tests)
- Loading model config
- OpenAI defaults
- Author defaults
- Preserving explicit models
- Writing updated config
- **LogSourceValidator** (8 tests)
- Local file validation
- SSH URI validation (basic, with port, with sudo)
- Invalid SSH URI detection
- Missing required fields
- Filter syntax validation
- Invalid filter type detection
- Batch config validation
- **CLI Interface** (3 tests)
- Update mode
- Validate-only mode
- Dry-run mode

### Example Test Run

```bash
$ python -m pytest tests/unit/test_update_batch_config.py -v

tests/unit/test_update_batch_config.py::TestBatchConfigUpdater::test_load_model_config_from_llm_models_yaml PASSED [ 6%]
tests/unit/test_update_batch_config.py::TestBatchConfigUpdater::test_update_batch_config_with_openai_defaults PASSED [ 12%]
tests/unit/test_update_batch_config.py::TestBatchConfigUpdater::test_update_batch_config_with_Author_defaults PASSED [ 18%]
tests/unit/test_update_batch_config.py::TestBatchConfigUpdater::test_preserve_existing_model_if_specified PASSED [ 25%]
tests/unit/test_update_batch_config.py::TestBatchConfigUpdater::test_write_updated_config_to_file PASSED [ 31%]
tests/unit/test_update_batch_config.py::TestLogSourceValidator::test_validate_local_file_source PASSED [ 37%]
tests/unit/test_update_batch_config.py::TestLogSourceValidator::test_validate_ssh_source_with_valid_uri PASSED [ 43%]
tests/unit/test_update_batch_config.py::TestLogSourceValidator::test_validate_ssh_source_with_sudo_and_port PASSED [ 50%]
tests/unit/test_update_batch_config.py::TestLogSourceValidator::test_detect_invalid_ssh_uri_missing_user PASSED [ 56%]
tests/unit/test_update_batch_config.py::TestLogSourceValidator::test_detect_missing_required_fields PASSED [ 62%]
tests/unit/test_update_batch_config.py::TestLogSourceValidator::test_validate_filters_syntax PASSED [ 68%]
tests/unit/test_update_batch_config.py::TestLogSourceValidator::test_detect_invalid_filter_type PASSED [ 75%]
tests/unit/test_update_batch_config.py::TestLogSourceValidator::test_validate_all_sources_in_batch_config PASSED [ 81%]
tests/unit/test_update_batch_config.py::TestCLIInterface::test_cli_update_batch_config PASSED [ 87%]
tests/unit/test_update_batch_config.py::TestCLIInterface::test_cli_validate_only_mode PASSED [ 93%]
tests/unit/test_update_batch_config.py::TestCLIInterface::test_cli_dry_run_mode PASSED [100%]

====================== 16 passed in 0.23s ======================
```

## License

Copyright 2025 Roy Kim - Customized Code

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

## Contributing

This script follows the AI Log Analyzer's development workflow:

1. **TDD**: Write tests before implementation
2. **Virtual Environment**: Always develop in venv
3. **Apache License**: Include license headers in all files
4. **Interface-Based Design**: Follow ABC patterns
5. **Documentation**: Comprehensive docstrings and examples

For more information, see:
- [AGENT.md](AGENT.md) - Architecture and development guide
- [Author.md](Author.md) - Engineering rules and constraints
- [BATCH_CONFIG.md](BATCH_CONFIG.md) - Batch configuration reference

## Troubleshooting

### Script Not Executable

```bash
chmod +x update-batch-model.py
```

### Module Import Errors

Make sure you've installed the package in editable mode:

```bash
source venv/bin/activate
pip install -e .
```

### YAML Parsing Errors

Ensure your YAML is valid:
- Use spaces (not tabs) for indentation
- Quote strings with special characters
- Check for proper nesting

### Validation Failures

Review error messages for specific issues:
- SSH URIs must include `user@host`
- Filter types must be: `regex`, `command`, `timestamp`, or `line_range`
- Required fields: `name` and `path` for each source

## See Also

- [config/llm_models.yaml](config/llm_models.yaml) - Model configuration reference
- [config/batch.example.yaml](config/batch.example.yaml) - Batch configuration template
- [BATCH_CONFIG.md](BATCH_CONFIG.md) - Complete batch configuration documentation
- [tests/unit/test_update_batch_config.py](tests/unit/test_update_batch_config.py) - Test suite
