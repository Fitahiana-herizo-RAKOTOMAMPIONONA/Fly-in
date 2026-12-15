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
	@echo "  make debug         Run in debug mode"
	@echo "  make lint          Run flake8 and mypy"
	@echo "  make clean         Remove caches and temporary files"

install:
	$(UV) sync

run: install
	$(PYTHON) $(MAIN) --gui $(MAP)

visual:
	$(PYTHON) $(MAIN) --color $(MAP)

debug:
	$(PYTHON) -m pdb $(MAIN) $(MAP)

lint:
	$(UV) run flake8 .
	$(UV) run mypy . --warn-return-any \
		--warn-unused-ignores \
		--ignore-missing-imports \
		--disallow-untyped-defs \
		--check-untyped-defs

clean:
	rm -rf .mypy_cache .pytest_cache .ruff_cache
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
