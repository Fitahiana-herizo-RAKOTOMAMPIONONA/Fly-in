MAP ?= maps/easy/01_linear_path.txt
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
	@echo "  make lint          Run flake8 and mypy"
	@echo "  make clean         Remove caches and temporary files"

install:
	$(UV) sync

run:
	$(PYTHON) $(MAIN) ${MAP}

debug:
	$(PYTHON) -m pdb -m fly_in.main "${MAP}"

lint:
	$(UV) run flake8 --exclude=.venv .
	$(UV) run mypy . --warn-return-any \
		--warn-unused-ignores \
		--ignore-missing-imports \
		--disallow-untyped-defs \
		--check-untyped-defs
clean:
	rm -rf .mypy_cache .pytest_cache .ruff_cache
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
