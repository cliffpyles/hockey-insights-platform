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

1. **MLflow only** — Apps must use **either** the MLflow SDK **or** the MLflow AI Gateway (direct HTTP to gateway endpoints). They must **never** use a provider SDK or API directly (no OpenAI client, Anthropic client, Ollama client, etc.). All model access goes through MLflow.

2. **MLflow SDK preferred** — Prefer `mlflow.deployments.get_deploy_client` and `client.predict()`. Fall back to direct HTTP to gateway endpoints (e.g. `POST /gateway/{endpoint}/invocations`) when the SDK is unavailable or uses a different path than your server.

3. **Provider agnostic** — Apps must never reference or depend on a specific provider. All provider configuration lives in MLflow (gateway secrets, model definitions, endpoints).

4. **Endpoint-based only** — Apps interact solely with endpoint names (e.g., `chat`, `embeddings`) from environment variables. Model swaps, fallback changes, or provider updates in `scripts/dev/seed_resources.yaml` require no app code changes.

## Prerequisites

- MLflow server running (`devenv up`)
- Gateway seeded (`devenv shell -- seed`)
- `.env` configured (copy from `.env.example`; set `MLFLOW_GATEWAY_URL`, `MLFLOW_CHAT_ENDPOINT`, etc.)
