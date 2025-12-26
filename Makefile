.PHONY: venv install install-dev test test-cov test-unit test-integration lint format type-check clean help

# Python interpreter
PYTHON := python3.11
VENV_DIR := venv
VENV_BIN := $(VENV_DIR)/bin
PIP := $(VENV_BIN)/pip
PYTEST := $(VENV_BIN)/pytest
RUFF := $(VENV_BIN)/ruff
BLACK := $(VENV_BIN)/black
MYPY := $(VENV_BIN)/mypy

help:  ## Show this help message
	@echo "AI Log Analyzer - Makefile Commands"
	@echo "===================================="
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

venv:  ## Create virtual environment
	$(PYTHON) -m venv $(VENV_DIR)
	@echo ""
	@echo "Virtual environment created successfully!"
	@echo "Activate with: source $(VENV_BIN)/activate"

install:  ## Install package in editable mode
	$(PIP) install --upgrade pip
	$(PIP) install -e .

install-dev:  ## Install package with dev dependencies
	$(PIP) install --upgrade pip
	$(PIP) install -e ".[dev]"

test:  ## Run all tests with coverage
	$(PYTEST)

test-cov:  ## Run tests with detailed coverage report
	$(PYTEST) --cov=src/log_analyzer --cov-report=html --cov-report=term-missing

test-unit:  ## Run unit tests only
	$(PYTEST) -m unit

test-integration:  ## Run integration tests only
	$(PYTEST) -m integration

test-contract:  ## Run contract tests only
	$(PYTEST) -m contract

test-watch:  ## Run tests in watch mode
	$(PYTEST) -f

lint:  ## Run code linters
	$(RUFF) check src/ tests/

lint-fix:  ## Run linters and auto-fix issues
	$(RUFF) check --fix src/ tests/

format:  ## Format code with black and isort
	$(BLACK) src/ tests/
	$(RUFF) format src/ tests/

type-check:  ## Run type checking with mypy
	$(MYPY) src/

check-all:  ## Run all checks (lint, format, type-check, test)
	@echo "Running linters..."
	@$(MAKE) lint
	@echo "\nRunning type checker..."
	@$(MAKE) type-check
	@echo "\nRunning tests with coverage..."
	@$(MAKE) test-cov

clean:  ## Clean build artifacts and cache files
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info
	rm -rf .pytest_cache/
	rm -rf .coverage
	rm -rf htmlcov/
	rm -rf .mypy_cache/
	rm -rf .ruff_cache/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name '*.pyc' -delete
	find . -type f -name '*.pyo' -delete
	find . -type f -name '*~' -delete

clean-venv:  ## Remove virtual environment
	rm -rf $(VENV_DIR)

setup:  ## Complete setup (venv + install-dev)
	@$(MAKE) venv
	@echo "\nInstalling dependencies..."
	@$(MAKE) install-dev
	@echo "\nSetup complete! Activate venv with: source $(VENV_BIN)/activate"

# Development workflow
dev:  ## Start development (install + run tests)
	@$(MAKE) install-dev
	@$(MAKE) test

# Run the CLI (example)
run:  ## Run the log analyzer CLI
	@$(VENV_BIN)/log-analyzer --help

uninstall:  ## Uninstall package
	$(PIP) uninstall -y ai-log-analyzer

# Documentation (if using Sphinx)
docs:  ## Build documentation
	cd docs && make html

# Default target
.DEFAULT_GOAL := help
