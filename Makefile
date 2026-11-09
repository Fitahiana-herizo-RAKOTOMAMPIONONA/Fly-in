PYTHON := .venv/bin/python
UV := uv
MAIN := -m fly_in.main

.PHONY: help install run debug clean lint lint-strict test check format

help:
	@echo "Fly-in - Available commands"
	@echo ""
	@echo "  make install       Install dependencies"
	@echo "  make run           Run the application"
	@echo "  make debug         Run in debug mode"
	@echo "  make test          Run unit tests"
	@echo "  make lint          Run flake8 and mypy"
	@echo "  make lint-strict   Run strict mypy"
	@echo "  make check         Run tests and lint"
	@echo "  make clean         Remove caches and temporary files"

install:
	$(UV) sync

run:
	$(PYTHON) $(MAIN)

debug:
	$(PYTHON) -m pdb -m fly_in.main

test:
	$(UV) run pytest -v

lint:
	$(UV) run flake8 .
	$(UV) run mypy . --warn-return-any \
		--warn-unused-ignores \
		--ignore-missing-imports \
		--disallow-untyped-defs \
		--check-untyped-defs

lint-strict:
	$(UV) run flake8 .
	$(UV) run mypy . --strict

check: lint test

clean:
	rm -rf .mypy_cache .pytest_cache .ruff_cache
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
