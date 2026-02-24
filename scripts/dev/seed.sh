#!/usr/bin/env bash
set -e

# Seed default resources and apply dev-only server changes.
# Run after the MLflow server is up (e.g., via `devenv up` or `devenv run seed`).

URI=${MLFLOW_TRACKING_URI:-"http://127.0.0.1:5000"}

echo "Seeding default resources for development..."
export MLFLOW_TRACKING_URI="$URI"
# Optional: SEED_CONFIG=/path/to/seed_resources.yaml
uv run python scripts/dev/seed.py

echo "Done seeding."
