# Batch Configuration Guide

This guide explains how to use batch mode for processing multiple log sources with YAML configuration files.

## Table of Contents

- [Overview](#overview)
- [Quick Start](#quick-start)
- [Configuration Schema](#configuration-schema)
- [SSH Log Sources](#ssh-log-sources)
- [Example Configurations](#example-configurations)
- [Validation Rules](#validation-rules)
- [Error Handling](#error-handling)
- [Best Practices](#best-practices)

---

## Overview

Batch mode allows you to analyze multiple log sources (local and remote) in a single execution using a YAML configuration file. This is ideal for:

- Processing logs from multiple servers simultaneously
- Creating reusable analysis configurations
- Automating log analysis workflows
- Standardizing analysis parameters across teams

**Key Features**:
- Multiple log sources (local files and remote SSH)
- Aggregated results from all sources
- Configurable LLM providers and models
- Multiple output formats (text, JSON, CSV)
- SSH with sudo support for privileged logs

---

## Quick Start

1. **Set up API key** (one-time setup):

Create `.env` file in project root:

```bash
# .env (git-ignored)
OPENAI_API_KEY=sk-proj-your-key-here
```

2. **Create a configuration file** (e.g., `config.yaml`):

```yaml
llm:
provider: openai
model: gpt-4o

logs:
sources:
- name: app-logs
path: /var/log/app/application.log
- name: web-logs
path: ssh://ansible@web01/var/log/nginx/error.log

output:
format: json
output_file: results.json
```

3. **Run batch analysis**:

```bash
log-analyzer batch config.yaml
```

Or with CLI API key override:

```bash
log-analyzer batch config.yaml --api-key sk-proj-your-key
```

4. **View results** in `results.json` or stdout if no output file specified.

---

## Configuration Schema

### Complete YAML Structure

```yaml
llm: # REQUIRED
provider: string # REQUIRED: 'openai' | 'Author'
api_key: string # API key (or use environment variable)
model: string # Model identifier
temperature: float # 0.0-2.0 (default: 0.0)
max_tokens: integer # Default: 4000
timeout: integer # Seconds (default: 60)

logs: # REQUIRED
sources: # REQUIRED: List of log sources
- name: string # Optional source identifier
type: string # Optional: 'local' (auto-detected)
path: string # REQUIRED: File path or SSH URI

analysis: # Optional
hypothesis_count: integer # 1-10 (default: 3)
confidence_threshold: float # 0.0-1.0 (default: 0.5)
max_log_lines: integer # Default: 10000
include_timestamps: boolean # Default: true

output: # Optional
format: string # 'text' | 'json' | 'csv' (default: 'text')
output_file: string # File path (default: stdout)
use_color: boolean # Default: true
verbose: boolean # Default: false
```

### Field Descriptions

#### `llm` Section (REQUIRED)

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `provider` | string | Yes | - | LLM provider: `'openai'` or `'Author'` |
| `api_key` | string | **Deprecated** | - | ** DEPRECATED**: Use `.env` file or `--api-key` CLI flag instead |
| `model` | string | No | `'gpt-4'` | Model identifier (see [Models](#supported-models)) |
| `temperature` | float | No | `0.0` | Randomness (0.0-2.0, 0.0=deterministic) |
| `max_tokens` | integer | No | `4000` | Maximum response tokens |
| `timeout` | integer | No | `60` | API request timeout (seconds) |

**API Key Configuration**:

API keys should **NOT** be stored in YAML files. Use one of these methods instead:

1. **Environment variable** (recommended):
- Create `.env` file: `OPENAI_API_KEY=sk-proj-...`
- Or export: `export OPENAI_API_KEY=sk-proj-...`

2. **CLI flag** (for overrides):
- `log-analyzer batch config.yaml --api-key sk-proj-...`

3. **YAML** (deprecated, shows warning):
- `api_key: sk-proj-...` ← Works but triggers deprecation warning

**Precedence**: CLI flag > YAML config > Environment variable

#### `logs.sources` Section (REQUIRED)

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `name` | string | No | `"source-N"` | Human-readable source identifier |
| `type` | string | No | Auto-detected | Source type (always `'local'` currently) |
| `path` | string | Yes | - | Local path or SSH URI |

#### `analysis` Section (Optional)

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `hypothesis_count` | integer | No | `3` | Number of hypotheses to generate (1-10) |
| `confidence_threshold` | float | No | `0.5` | Minimum confidence (0.0-1.0) |
| `max_log_lines` | integer | No | `10000` | Max lines to read per source |
| `include_timestamps` | boolean | No | `true` | Include timestamps in analysis |

#### `output` Section (Optional)

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `format` | string | No | `'text'` | Output format: `'text'`, `'json'`, or `'csv'` |
| `output_file` | string | No | stdout | Output file path |
| `use_color` | boolean | No | `true` | Use ANSI colors (text format only) |
| `verbose` | boolean | No | `false` | Verbose output |

---

## SSH Log Sources

Batch mode fully supports accessing remote log files via SSH.

### SSH URI Format

```
ssh://[user@]host[:port]/path/to/log[?sudo=true]
```

**Components**:
- `user`: SSH username (optional if using `SSH_USERNAME` env var)
- `host`: Hostname or IP address
- `port`: SSH port (optional, default: 22)
- `path`: Absolute path to log file on remote system
- `?sudo=true`: Optional query parameter to use sudo

### Examples

```yaml
logs:
sources:
# Basic SSH access
- path: ssh://ansible@web01/var/log/nginx/access.log

# With custom port
- path: ssh://admin@db01:2222/var/log/postgresql/postgresql.log

# With sudo privilege escalation
- path: ssh://ansible@web01/var/log/syslog?sudo=true

# Custom port + sudo
- path: ssh://admin@app01:2222/var/log/secure?sudo=true
```

### Environment Variables for SSH

Configure these environment variables before running batch analysis:

```bash
# SSH Key Path (default: ~/.ssh/id_rsa)
export SSH_KEY_PATH=/path/to/your/ssh/key

# Default SSH Username (default: ubuntu)
export SSH_USERNAME=ansible

# SSH Timeout in seconds (default: 30)
export SSH_TIMEOUT=60

# Sudo password for specific host
# Hostname is normalized: web-server-01.example.com -> WEB_SERVER_01
export SSH_SUDO_PASSWORD_WEB01=your-password
export SSH_SUDO_PASSWORD_DB01=your-password

# Default sudo password fallback
export SSH_SUDO_PASSWORD_DEFAULT=your-default-password
```

### Hostname Normalization for Sudo Passwords

When setting host-specific sudo passwords, hostnames are normalized:

| Original Hostname | Normalized Variable |
|-------------------|---------------------|
| `web-server-01.example.com` | `SSH_SUDO_PASSWORD_WEB_SERVER_01` |
| `provisioner.customized.local` | `SSH_SUDO_PASSWORD_PROVISIONER` |
| `app01` | `SSH_SUDO_PASSWORD_APP01` |

**Normalization Rules**:
1. Remove domain suffix (everything after first `.`)
2. Convert to uppercase
3. Replace dashes (`-`) with underscores (`_`)

---

## Log Filtering

Batch mode supports powerful filtering capabilities to pre-process logs before analysis. Filters reduce noise, focus on relevant entries, and improve analysis quality.

### Overview

**Key Features**:
- Filter logs by patterns, timestamps, or line ranges
- Chain multiple filters for precise control
- Apply filters to any log source (local or SSH)
- Reduce LLM token usage by filtering irrelevant logs

**Use Cases**:
- Extract only ERROR or CRITICAL level logs
- Analyze logs from specific time windows
- Limit analysis to first/last N lines
- Pre-filter logs on remote systems (SSH)

### Filter Types

#### 1. Regex Filter

Filter log lines based on regular expression patterns.

**Configuration**:
```yaml
filters:
- type: regex
include_patterns:
- "ERROR"
- "CRITICAL"
- "Exception.*occurred"
exclude_patterns:
- "DEBUG"
- "test.*debug"
```

**Parameters**:
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `include_patterns` | list[string] | No* | Only include lines matching any of these regex patterns |
| `exclude_patterns` | list[string] | No* | Exclude lines matching any of these regex patterns |

*At least one of `include_patterns` or `exclude_patterns` should be specified. If both are omitted, all lines pass through (no-op filter).

**Behavior**:
- If `include_patterns` is specified: Line must match at least one include pattern
- If `exclude_patterns` is specified: Line must NOT match any exclude pattern
- If both specified: Line must match include AND not match exclude

**Example**:
```yaml
logs:
sources:
- name: app-errors
path: /var/log/app/application.log
filters:
- type: regex
include_patterns:
- "ERROR"
- "CRITICAL"
exclude_patterns:
- "test" # Exclude test errors
```

#### 2. Command Filter (SSH Only)

Execute shell commands to filter logs on the remote server before transferring data. This is highly efficient for large remote log files.

**Configuration**:
```yaml
filters:
- type: command
command: "grep 'ERROR\\|CRITICAL'"
```

**Parameters**:
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `command` | string | Yes | Shell command to filter logs (e.g., `grep`, `awk`, `sed`) |

**Behavior**:
- **SSH sources only**: Command filter is injected into the SSH command pipeline
- Command receives log data via stdin, outputs filtered data to stdout
- Applied BEFORE data is transferred from remote system (bandwidth efficient)
- Can use any shell command available on remote system

**Important Notes**:
- Only works with SSH log sources (`ssh://...`)
- Command runs on remote system, not locally
- Use shell escaping for special characters: `grep 'pattern1\\|pattern2'`
- Combine with other filters for additional local filtering

**Example**:
```yaml
logs:
sources:
- name: web-errors
path: ssh://user@web01/var/log/nginx/error.log
filters:
- type: command
command: grep "50[0-9]" # HTTP 500-level errors
```

**Common Commands**:
```bash
# Grep patterns
grep "ERROR\\|CRITICAL"

# Awk filtering
awk '/ERROR/ {print}'

# Sed patterns
sed -n '/ERROR/p'

# Multiple pipes
grep ERROR | head -n 1000
```

#### 3. Timestamp Filter

Filter logs within a specific time range.

**Configuration**:
```yaml
filters:
- type: timestamp
start_time: "2025-01-15 10:00:00"
end_time: "2025-01-15 12:00:00"
format: "%Y-%m-%d %H:%M:%S"
```

**Parameters**:
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `start_time` | string | No | Start of time range (inclusive) |
| `end_time` | string | No | End of time range (inclusive) |
| `format` | string | No | strptime format (default: `%Y-%m-%d %H:%M:%S`) |

**Behavior**:
- Parses timestamp from each log line using specified format
- Includes lines where timestamp is within `[start_time, end_time]`
- If `start_time` omitted: No lower bound (all logs before `end_time`)
- If `end_time` omitted: No upper bound (all logs after `start_time`)
- Lines without parseable timestamps are excluded

**Common Timestamp Formats**:
```python
"%Y-%m-%d %H:%M:%S" # 2025-01-15 14:30:00
"%Y-%m-%dT%H:%M:%S" # 2025-01-15T14:30:00 (ISO 8601)
"%b %d %H:%M:%S" # Jan 15 14:30:00 (syslog)
"%Y/%m/%d %H:%M:%S" # 2025/01/15 14:30:00
"%d/%b/%Y:%H:%M:%S" # 15/Jan/2025:14:30:00 (Apache)
```

**Example**:
```yaml
logs:
sources:
- name: incident-logs
path: /var/log/app/application.log
filters:
- type: timestamp
start_time: "2025-01-15 09:00:00"
end_time: "2025-01-15 11:00:00"
format: "%Y-%m-%d %H:%M:%S"
```

#### 4. Line Range Filter

Limit logs to first N or last N lines.

**Configuration**:
```yaml
# First 1000 lines
filters:
- type: line_range
first_n: 1000

# OR last 500 lines
filters:
- type: line_range
last_n: 500
```

**Parameters**:
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `first_n` | integer | No* | Take first N lines |
| `last_n` | integer | No* | Take last N lines |

*Exactly one of `first_n` or `last_n` must be specified (mutually exclusive).

**Behavior**:
- `first_n`: Returns first N lines after all previous filters
- `last_n`: Returns last N lines after all previous filters
- Lines are counted after other filters in the chain

**Example**:
```yaml
logs:
sources:
- name: recent-errors
path: /var/log/app/application.log
filters:
- type: regex
include_patterns:
- ERROR
- type: line_range
last_n: 100 # Last 100 ERROR lines
```

### Filter Chaining

Multiple filters can be chained together. Filters are applied in the order specified.

**Example: Multi-Filter Chain**:
```yaml
logs:
sources:
- name: critical-recent
path: /var/log/app/application.log
filters:
# Step 1: Include only ERROR/CRITICAL
- type: regex
include_patterns:
- "ERROR"
- "CRITICAL"

# Step 2: Within last 2 hours
- type: timestamp
start_time: "2025-01-15 12:00:00"

# Step 3: Limit to last 500 matching lines
- type: line_range
last_n: 500
```

**Filter Order Matters**:
```yaml
# Order 1: Filter by regex first, then take first 100
filters:
- type: regex
include_patterns: ["ERROR"]
- type: line_range
first_n: 100
# Result: First 100 ERROR lines

# Order 2: Take first 100 lines, then filter by regex
filters:
- type: line_range
first_n: 100
- type: regex
include_patterns: ["ERROR"]
# Result: ERROR lines within first 100 lines (may be less than 100)
```

### Filter Application Strategy

Filters are applied differently depending on log source type:

#### Local File Sources

All filters applied locally to raw lines BEFORE parsing:

```
Read file → Apply filters → Parse LogEntry → Return results
```

**Example**:
```yaml
- name: local-errors
path: /var/log/app.log
filters:
- type: regex
include_patterns: ["ERROR"]
```

#### SSH Remote Sources

Dual-phase filter application for efficiency:

1. **CommandFilters**: Injected into SSH command pipeline (remote filtering)
2. **Other filters**: Applied to output after SSH (local filtering)

```
SSH Command + CommandFilters → Transfer data → Apply other filters → Parse → Return results
```

**Example**:
```yaml
- name: remote-errors
path: ssh://user@host/var/log/app.log
filters:
- type: command
command: grep ERROR # Runs on remote server
- type: line_range
first_n: 1000 # Applied locally after transfer
```

**Benefits**:
- Reduces network bandwidth (filter on remote before transfer)
- Allows combining remote and local filters
- Maintains filter chain semantics

### Complete Examples

#### Example 1: Production Error Analysis

Analyze only ERROR-level logs from last hour across multiple servers:

```yaml
llm:
provider: openai
model: gpt-4o

logs:
sources:
- name: web01-errors
path: ssh://ansible@web01/var/log/nginx/error.log
filters:
- type: command
command: grep "error"
- type: timestamp
start_time: "2025-01-15 13:00:00"
end_time: "2025-01-15 14:00:00"
format: "%Y-%m-%d %H:%M:%S"

- name: app01-errors
path: ssh://ansible@app01/var/log/app/application.log?sudo=true
filters:
- type: regex
include_patterns: ["ERROR", "CRITICAL"]
- type: timestamp
start_time: "2025-01-15 13:00:00"
end_time: "2025-01-15 14:00:00"

analysis:
hypothesis_count: 5

output:
format: json
output_file: incident-analysis.json
```

#### Example 2: Database Performance Investigation

Analyze slow query logs with filters:

```yaml
llm:
provider: Author
model: Author-3-5-sonnet-20241022

logs:
sources:
- name: db-slow-queries
path: ssh://postgres@db01/var/log/postgresql/postgresql-slow.log?sudo=true
filters:
- type: command
command: grep "duration:"
- type: regex
include_patterns:
- "duration: [0-9]{4,}" # 1000ms+
- type: line_range
last_n: 1000

analysis:
hypothesis_count: 3
max_log_lines: 2000

output:
format: text
```

#### Example 3: Security Audit

Extract authentication failures across multiple systems:

```yaml
llm:
provider: openai
model: gpt-4o

logs:
sources:
- name: web01-auth
path: ssh://ansible@web01/var/log/auth.log?sudo=true
filters:
- type: command
command: grep "Failed password\\|authentication failure"
- type: timestamp
start_time: "2025-01-14 00:00:00"
format: "%Y-%m-%d %H:%M:%S"

- name: web02-auth
path: ssh://ansible@web02/var/log/auth.log?sudo=true
filters:
- type: command
command: grep "Failed password\\|authentication failure"
- type: timestamp
start_time: "2025-01-14 00:00:00"
format: "%Y-%m-%d %H:%M:%S"

analysis:
hypothesis_count: 5

output:
format: json
output_file: security-audit.json
```

### Filter Validation

Filters are validated at configuration load time. Invalid configurations will raise `ConfigurationError`.

**Common Validation Errors**:

```yaml
# ERROR: Invalid regex pattern
filters:
- type: regex
include_patterns:
- "[" # Missing closing bracket
# Error: Invalid regex pattern '[': missing closing bracket

# ERROR: Missing required field
filters:
- type: command
# Missing 'command' field
# Error: CommandFilter requires 'command' parameter

# ERROR: Mutually exclusive fields
filters:
- type: line_range
first_n: 100
last_n: 200 # Cannot specify both
# Error: Specify either first_n or last_n, not both

# ERROR: Unsupported filter type
filters:
- type: unsupported_filter
# Error: Unsupported filter type: unsupported_filter
```

### Best Practices

1. **Use CommandFilter for Large Remote Logs**
- Filter on remote server to reduce network bandwidth
- Example: `grep ERROR` before transferring gigabytes

2. **Order Filters for Efficiency**
- Put most restrictive filters first
- Example: Regex filter before timestamp filter

3. **Test Filters Incrementally**
- Start with one filter, verify results
- Add additional filters one at a time

4. **Use Regex for Complex Patterns**
- Combine multiple patterns with OR: `"ERROR|CRITICAL|FATAL"`
- Use negative lookahead for exclusions

5. **Validate Timestamp Formats**
- Test timestamp parsing with sample logs
- Ensure format matches actual log format

---

## Example Configurations

### Example 1: Simple Local Analysis

```yaml
llm:
provider: openai
model: gpt-4o

logs:
sources:
- path: /var/log/application.log

output:
format: text
```

**Run with**:

```bash
# Using .env file
log-analyzer batch config.yaml

# Or with CLI flag
log-analyzer batch config.yaml --api-key sk-proj-your-key
```

### Example 2: Multiple Sources with JSON Output

```yaml
llm:
provider: openai
model: gpt-4o

logs:
sources:
- name: app-logs
path: /var/log/app/application.log
- name: db-logs
path: /var/log/postgresql/postgresql.log
- name: web-logs
path: /var/log/nginx/error.log

analysis:
hypothesis_count: 5
confidence_threshold: 0.7

output:
format: json
output_file: analysis-results.json
```

### Example 3: Remote SSH Sources Only

```yaml
llm:
provider: Author
model: Author-3-5-sonnet-20241022

logs:
sources:
- name: web01-nginx
path: ssh://ansible@web01.example.com/var/log/nginx/error.log

- name: web01-syslog
path: ssh://ansible@web01.example.com/var/log/syslog?sudo=true

- name: db01-postgres
path: ssh://postgres@db01.example.com:5432/var/log/postgresql/postgresql.log?sudo=true

analysis:
hypothesis_count: 10
max_log_lines: 20000

output:
format: json
output_file: remote-analysis.json
```

### Example 4: Mixed Local and Remote

```yaml
llm:
provider: openai
model: gpt-4o-mini
temperature: 0.0

logs:
sources:
# Local logs
- name: local-app
path: /var/log/app/application.log

# Remote logs
- name: remote-web
path: ssh://ansible@web01/var/log/nginx/access.log

- name: remote-system
path: ssh://ansible@web01/var/log/syslog?sudo=true

output:
format: csv
output_file: mixed-analysis.csv
```

### Example 5: Using Environment Variables for API Key (Recommended)

```yaml
llm:
provider: openai
# No api_key field - uses OPENAI_API_KEY from .env
model: gpt-4o

logs:
sources:
- path: /var/log/app/application.log

output:
format: text
```

Create `.env` file:

```bash
# .env (add to .gitignore)
OPENAI_API_KEY=sk-your-api-key
```

Run:

```bash
log-analyzer batch config.yaml
```

---

## Supported Models

### OpenAI Models

| Model ID | Description | Context Window |
|----------|-------------|----------------|
| `gpt-4o` | Latest GPT-4 Omni (recommended) | 128K tokens |
| `gpt-4o-mini` | Faster, cost-effective variant | 128K tokens |
| `gpt-4-turbo` | GPT-4 Turbo | 128K tokens |
| `gpt-4` | Original GPT-4 | 8K tokens |

### Author Models

| Model ID | Description | Context Window |
|----------|-------------|----------------|
| `Author-3-5-sonnet-20241022` | Author 3.5 Sonnet (recommended) | 200K tokens |
| `Author-3-opus-20240229` | Author 3 Opus (highest capability) | 200K tokens |

---

## Validation Rules

### Required Fields

The following fields **must** be present in the configuration:

- `llm.provider`
- `logs.sources` (non-empty list)
- `logs.sources[].path` (for each source)

### Value Constraints

| Field | Constraint |
|-------|-----------|
| `llm.provider` | Must be `'openai'` or `'Author'` |
| `llm.temperature` | 0.0 ≤ value ≤ 2.0 |
| `llm.max_tokens` | value > 0 |
| `logs.sources` | List must not be empty |
| `logs.sources[].path` | Must be valid local path or SSH URI |
| `analysis.hypothesis_count` | 1 ≤ value ≤ 10 |
| `analysis.confidence_threshold` | 0.0 ≤ value ≤ 1.0 |
| `analysis.max_log_lines` | value > 0 |
| `output.format` | Must be `'text'`, `'json'`, or `'csv'` |

### Configuration Errors

The batch processor will raise `ConfigurationError` for:
- Missing required fields
- Invalid YAML syntax
- Invalid field values (out of range, wrong type)
- Empty log sources list
- Missing log file paths

---

## Error Handling

### Error Types

| Error Type | Cause | Resolution |
|------------|-------|------------|
| `ConfigurationError` | Invalid/missing config file or fields | Fix config file syntax and required fields |
| `LogSourceError` | Failed to read from log source | Check file permissions, SSH connectivity |
| `LLMProviderError` | LLM provider unavailable or API error | Verify API key, network, provider status |
| `AnalysisError` | General analysis failure | Check logs for details, retry |

### Example Error Messages

**Missing Required Field**:
```
ConfigurationError: Missing required field: llm.provider
```

**Invalid YAML Syntax**:
```
ConfigurationError: Invalid YAML syntax in config file
```

**Log File Not Found**:
```
LogSourceError: Log file not found: /var/log/missing.log
```

**SSH Connection Failed**:
```
LogSourceError: SSH connection failed: Connection timeout
```

**Invalid API Key**:
```
LLMProviderError: Invalid API key for OpenAI provider
```

---

## Processing Behavior

### Analysis Flow

1. **Load Configuration**: Parse YAML and validate required fields
2. **Initialize LLM Provider**: Create provider instance with config settings
3. **Health Check**: Verify LLM provider connectivity
4. **Process Each Source**:
- Read log entries (up to `max_log_lines`)
- Send to LLM for analysis
- Generate hypotheses for each source
5. **Aggregate Results**: Combine analyses from all sources
6. **Rank Hypotheses**: Sort by confidence score (highest first)
7. **Filter and Limit**: Apply confidence threshold and limit to top N
8. **Format Output**: Generate output in specified format
9. **Write Results**: Save to file or print to stdout

### Important Notes

- **Sequential Processing**: Log sources are processed one at a time
- **Hypothesis Aggregation**: Hypotheses from all sources are combined and ranked
- **Result Limiting**: Only top `hypothesis_count` hypotheses are returned
- **Confidence Filtering**: Hypotheses below `confidence_threshold` are excluded

---

## Best Practices

### 1. Security

- **Never commit API keys**: Use environment variables instead
- **Secure SSH keys**: Use password-protected keys and secure storage
- **Limit sudo access**: Only use `?sudo=true` when absolutely necessary
- **Use .env files**: Store secrets in `.env` files (add to `.gitignore`)

Example `.env` file:
```bash
OPENAI_API_KEY=sk-your-api-key
SSH_SUDO_PASSWORD_WEB01=your-sudo-password
```

### 2. Performance

- **Limit log lines**: Use `max_log_lines` to avoid processing excessive data
- **Use appropriate models**: `gpt-4o-mini` for faster, cost-effective analysis
- **Batch similar sources**: Group logs from same timeframe/incident

### 3. Organization

- **Use descriptive names**: Give sources meaningful names for easier result interpretation
- **Separate configs**: Create separate config files for different environments (prod, staging, dev)
- **Version control**: Store configs in version control (without secrets)

### 4. Output

- **Use JSON for automation**: Machine-readable format for scripts and tools
- **Use text for manual review**: Human-readable format with color for interactive use
- **Save to files**: Use `output_file` for large analyses to avoid stdout overflow

---

## REPL Mode Limitation

**Important**: Batch configuration files are NOT compatible with REPL mode.

REPL mode and batch mode are separate commands with different designs:
- **REPL**: Interactive, single source, CLI flags only
- **Batch**: Non-interactive, multiple sources, YAML config only

**Workaround for REPL**: Use individual CLI flags:

```bash
log-analyzer repl /var/log/app.log \
--provider openai \
--model gpt-4o \
--hypotheses 5
```

See `log-analyzer repl --help` for all available options.

---

## Additional Resources

- **Example File**: `config/batch.example.yaml` - Comprehensive example with all options
- **Architecture Guide**: `AGENT.md` - Technical architecture and design patterns
- **Main Documentation**: `README.md` - General usage and features

---

## License

Copyright 2025 Roy Kim - Customized Code

Licensed under the Apache License, Version 2.0. See `LICENSE` file for details.
