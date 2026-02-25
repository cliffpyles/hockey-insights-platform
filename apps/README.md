# Apps

Apps in this directory use the MLflow AI Gateway. Each app lives in an isolated folder and can be run from the project root via devenv.

## Running an app

From the project root:

```bash
devenv shell -- <script_name>
```

For example, to run the chatbot:

```bash
devenv shell -- chatbot
```

## App integration rules

All apps must follow these rules:

1. **MLflow SDK preferred** — Use `mlflow.deployments.get_deploy_client` and `client.predict()` for chat/completions. Fall back to direct HTTP to gateway endpoints only when the SDK is unavailable (e.g., non-Python apps).

2. **Provider agnostic** — Apps must never reference or depend on a specific provider (OpenAI, Anthropic, Ollama, etc.). All provider configuration lives in MLflow (gateway secrets, model definitions, endpoints).

3. **Endpoint-based only** — Apps interact solely with endpoint names (e.g., `chat`, `embeddings`) from environment variables. Model swaps, fallback changes, or provider updates in `scripts/dev/seed_resources.yaml` require no app code changes.

## Prerequisites

- MLflow server running (`devenv up`)
- Gateway seeded (`devenv shell -- seed`)
- `.env` configured (copy from `.env.example`; set `MLFLOW_GATEWAY_URL`, `MLFLOW_CHAT_ENDPOINT`, etc.)
