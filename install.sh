#!/usr/bin/env bash
# One-liner installer for code-graph
set -euo pipefail

echo "==> Installing code-graph in editable mode..."
python3 -m pip install --upgrade pip
python3 -m pip install -e .

echo "==> Verifying installation of code-graph..."
code-graph --help >/dev/null

echo "==> Installation complete! Run 'code-graph --help' to get started."
