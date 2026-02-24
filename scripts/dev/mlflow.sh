#!/usr/bin/env bash
set -e

# Default values if MLFLOW_TRACKING_URI is not set
URI=${MLFLOW_TRACKING_URI:-"http://127.0.0.1:5000"}

# Extract host and port from URI (e.g., http://localhost:5000 -> localhost, 5000)
# Remove protocol (http:// or https://)
HOST_PORT="${URI#*://}"
# Extract host
HOST="${HOST_PORT%:*}"
# Extract port
PORT="${HOST_PORT#*:}"

# If there's no port specified in the URI, default to 5000
if [ "$HOST" = "$PORT" ]; then
    PORT="5000"
fi

echo "Starting MLflow tracking server on $HOST:$PORT..."
# Use SQLite backend (required for AI Gateway secrets/API keys; file-based store not supported)
uv run mlflow server --host "$HOST" --port "$PORT" \
  --backend-store-uri "${MLFLOW_BACKEND_STORE_URI:-sqlite:///./mlflow.db}"
