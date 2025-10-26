# Kaiju Guardians: Earth's Protectors - Build Automation

.PHONY: help install install-dev test lint format clean build run docs validate update-ux-checklist

# Default target
help:
	@echo "Available targets:"
	@echo "  install     - Install production dependencies"
	@echo "  install-dev - Install development dependencies"
	@echo "  test        - Run test suite"
	@echo "  lint        - Run linting checks"
	@echo "  format      - Format code with black and isort"
	@echo "  clean       - Clean build artifacts"
	@echo "  build       - Build distribution packages"
	@echo "  run         - Run the game"
	@echo "  docs        - Generate documentation"
	@echo "  validate    - Validate project structure"
	@echo "  update-ux-checklist - Refresh UX beta prerequisites and checklist"

# Installation targets
install:
	pip install -e .

install-dev:
	pip install -e ".[dev]"
	pre-commit install

# Testing targets
test:
	python -m pytest

test-coverage:
	python -m pytest --cov=kaiju_guardians --cov-report=html

test-integration:
	python -m pytest -m integration

test-unit:
	python -m pytest -m unit

# Code quality targets
lint:
	python -m pylint src/kaiju_guardians
	python -m mypy src/kaiju_guardians

format:
	python -m black src tests scripts
	python -m isort src tests scripts

format-check:
	python -m black --check src tests scripts
	python -m isort --check-only src tests scripts

# Build targets
clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf reports/
	find . -type d -name __pycache__ -delete
	find . -type f -name "*.pyc" -delete

build: clean
	python -m build

# Run targets
run:
	python -m kaiju_guardians

run-debug:
	python -m kaiju_guardians --debug

# Documentation targets
docs:
	python scripts/docs/generate_docs.py

docs-serve:
	python -m http.server 8000 --directory docs/_build

# Validation targets
validate-structure:
	python scripts/validation/check_structure.py

validate-assets:
	python scripts/validation/check_assets.py

validate-naming:
	python scripts/validation/check_naming.py

validate-all: validate-structure validate-assets validate-naming

# Setup targets
setup-directories:
	python scripts/setup/create_directories.py

setup-packages:
	python scripts/setup/create_packages.py

setup-all: setup-directories setup-packages

# UX automation targets
update-ux-checklist:
	python scripts/ux/update_ux_checklist.py

# Maintenance targets
cleanup:
	python scripts/maintenance/cleanup_structure.py

monitor:
	python scripts/maintenance/monitor_structure.py