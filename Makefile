MAP ?= maps/easy/01_linear_path.txt
PYTHON := .venv/bin/python
UV := uv
MAIN := -m fly_in.main

.PHONY: help install run visual gui debug clean lint lint-strict test check

help:
	@echo "Fly-in - Available commands"
	@echo ""
	@echo "  make install       Install dependencies"
	@echo "  make run           Run the simulation (standard output)"
	@echo "  make visual        Run with colored terminal output"
	@echo "  make gui           Run with Pygame graphical animation"
	@echo "  make debug         Run in debug mode"
	@echo "  make test          Run unit tests"
	@echo "  make lint          Run flake8 and mypy"
	@echo "  make lint-strict   Run flake8 and strict mypy"
	@echo "  make clean         Remove caches and temporary files"

install:
	$(UV) sync

run:
	$(PYTHON) $(MAIN) $(MAP) --gui

visual:
	$(PYTHON) $(MAIN) --color $(MAP)

gui:
	$(PYTHON) $(MAIN) --gui $(MAP)

debug:
	$(PYTHON) -m pdb $(MAIN) $(MAP)

test:
	$(PYTHON) -m pytest -v

lint:
	$(UV) run flake8 --exclude=.venv .
	$(UV) run mypy . --warn-return-any \
		--warn-unused-ignores \
		--ignore-missing-imports \
		--disallow-untyped-defs \
		--check-untyped-defs

lint-strict:
	$(UV) run flake8 --exclude=.venv .
	$(UV) run mypy . --strict --ignore-missing-imports

check: lint test

clean:
	rm -rf .mypy_cache .pytest_cache .ruff_cache
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
