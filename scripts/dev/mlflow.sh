#!/usr/bin/env bash
set -e

echo "Starting MLflow tracking server..."
uv run mlflow server --host 127.0.0.1 --port 5000
