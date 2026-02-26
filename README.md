# Hockey Insights Platform

A platform for hockey insights: player improvement, franchise trends, trivia, coaching and leadership stats, and more.

> **Status:** This project is in active development. It is not feature-complete or stable.

## Development Setup

This project uses [devenv](https://devenv.sh/) and direnv for a reproducible development environment, background services, and native toolchains.

1. Ensure you have [Nix](https://nixos.org/download) installed with Flakes enabled.
2. (Recommended) Install the `devenv` CLI globally: `nix profile install --accept-flake-config github:cachix/devenv/latest`
3. Ensure you have [direnv](https://direnv.net/) installed and hooked into your shell.
4. Allow the `.envrc` by running:
   ```bash
   direnv allow
   ```

You will then automatically enter the environment which includes Python 3.11 and `uv`.

## Environment Variables

Copy the example environment file to `.env` to configure the application:

```bash
cp .env.example .env
```

`devenv` will automatically load variables from `.env` when you enter the directory or run background services.

## Background Services

If you define processes in `devenv.nix` (like a database or Redis), you can run them with:

```bash
devenv up
```

## Development Seed

To add default resources (experiments, gateway secrets, model definitions, endpoints) and apply dev-only server changes, run the seed script after the MLflow server is up:

```bash
devenv shell -- seed
# or: ./scripts/dev/seed.sh
```

Resources are defined in `scripts/dev/seed_resources.yaml`. API keys are read from env vars (see `.env.example`). Ollama is the default with fallback to Gemini → Anthropic → OpenAI. Supports experiments, gateway (secrets, model definitions, endpoints), and prompts. The operation is idempotent—running it multiple times is safe.

**Gateway API keys:** Set `MLFLOW_CRYPTO_KEK_PASSPHRASE` in `.env` before starting the server; the gateway requires it for encrypting secrets. The server uses a SQL backend (SQLite by default) which is required for the gateway. If the API Keys tab shows "An error occurred while rendering this component" when clicking a key, delete `mlflow.db`, restart the server, and re-run the seed script to recreate secrets with the correct format. If the gateway returns "Provider google not found", the gateway backend (LiteLLM) expects provider `gemini` for Google AI Studio; delete `mlflow.db`, restart the server, and re-run the seed so resources use the updated provider names.

## Virtual Environment

To use `uv` and Python packages, you can create a virtual environment in the project directory:

```bash
uv venv
source .venv/bin/activate
# Install dependencies like torch, diffsynth, etc.
# uv pip install -r requirements.txt
```

## About

Insights are derived from game footage (amateur and professional) and from exploring data provided by sources such as the NHL API and others. The types of insights offered are not fixed and will change over time based on user needs.
