#!/usr/bin/env bash
# Run all static analysis and fast tests
set -euo pipefail

echo "==> ruff"
ruff check .

echo "==> ruff format check"
ruff format --check .

echo "==> mypy"
mypy app

echo "==> pytest (unit only, fast)"
pytest tests/unit -x -q --no-header --no-cov

echo "All checks passed."
