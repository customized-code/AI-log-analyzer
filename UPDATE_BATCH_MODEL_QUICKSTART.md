# Update Batch Model - Quick Reference

## Security Note

**API keys are no longer stored in batch YAML files**. Use `.env` file instead:

```bash
# Create .env file (git-ignored)
OPENAI_API_KEY=sk-proj-your-key
Author_API_KEY=sk-ant-your-key
```

This script **automatically removes** `api_key` fields from YAML for security.

---

## Quick Start

```bash
# Activate virtual environment
source venv/bin/activate

# Update batch config with model defaults (removes api_key)
./update-batch-model.py --batch-config config/batch.yaml

# Preview changes (dry-run)
./update-batch-model.py --batch-config config/batch.yaml --dry-run

# Validate log sources only
./update-batch-model.py --batch-config config/batch.yaml --validate-only
```

## What It Does

### Updates `batch.yaml` with:
- **Default model** from `llm_models.yaml` (e.g., `gpt-4o` for OpenAI)
- **max_tokens** from model definition
- **timeout** (default: 60 seconds)
- **Preserves** explicit model overrides
- **Removes** `api_key` field (security migration to `.env`)

### Validates log sources:
- Local file paths
- SSH URI syntax (`ssh://user@host/path`)
- Filter configurations

## Common Workflows

### 1. Update Batch Config for First Time
```bash
# Check what will change
./update-batch-model.py --batch-config config/batch.yaml --dry-run

# Apply changes
./update-batch-model.py --batch-config config/batch.yaml
```

### 2. Switch Provider (OpenAI → Author)
```bash
# Edit config/batch.yaml manually:
# Change: provider: openai → provider: Author

# Update model defaults
./update-batch-model.py --batch-config config/batch.yaml

# Result: model now set to Author-3-5-sonnet-20241022
```

### 3. Validate Configuration Before Running
```bash
# Check for syntax errors
./update-batch-model.py --batch-config config/batch.yaml --validate-only

# Expected output if valid:
# application-logs: VALID
# web-server-logs: VALID
# system-logs: VALID
```

### 4. Use Custom Model Config
```bash
# Copy and customize
cp config/llm_models.yaml config/llm_models.custom.yaml
# Edit: change default_model to your preference

# Use custom config
./update-batch-model.py \
--batch-config config/batch.yaml \
--model-config config/llm_models.custom.yaml
```

## Examples

### Before
```yaml
llm:
provider: openai
api_key: sk-xxx # Will be removed
# No model specified
```

### After
```yaml
llm:
provider: openai
# api_key removed - use .env file
model: gpt-4o # Added: default from llm_models.yaml
max_tokens: 4096 # Added: from model definition
timeout: 60 # Added: default
```

**.env file** (create this separately):
```bash
OPENAI_API_KEY=sk-xxx
```

## Validation Examples

### Valid SSH URI
```yaml
path: ssh://ansible@web01.example.com/var/log/nginx/access.log
path: ssh://user@host:2222/var/log/syslog?sudo=true
```

### Invalid SSH URI
```yaml
path: ssh://web01/var/log/syslog
# Error: SSH URI missing username
```

### Valid Filters
```yaml
filters:
- type: regex
include_patterns: [ERROR, CRITICAL]
- type: line_range
first_n: 1000
```

### Invalid Filter
```yaml
filters:
- type: invalid_type
# Error: invalid filter type 'invalid_type' (valid: regex, command, timestamp, line_range)
```

## Exit Codes

- `0` - Success
- `1` - Error (validation failed, file not found, YAML parse error)

## Options

| Option | Description |
|--------|-------------|
| `--batch-config` | **Required**. Path to batch.yaml file |
| `--model-config` | Optional. Path to custom llm_models.yaml |
| `--dry-run` | Preview changes without writing |
| `--validate-only` | Only validate, don't update |

## Get Help

```bash
./update-batch-model.py --help
```

## Full Documentation

See [UPDATE_BATCH_MODEL.md](UPDATE_BATCH_MODEL.md) for complete documentation including:
- Detailed usage examples
- Architecture explanation
- Testing guide
- Troubleshooting

## TDD Implementation

This script was developed using Test-Driven Development:
- **16 comprehensive unit tests**
- **RED-GREEN-REFACTOR** cycle
- **100% test pass rate**

Run tests:
```bash
python -m pytest tests/unit/test_update_batch_config.py -v
```

## License

Apache License 2.0 - Copyright 2025 Roy Kim
