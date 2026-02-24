#!/usr/bin/env python3
"""
Seed default resources for development environments.

Creates experiments, gateway secrets, model definitions, and endpoints from a
YAML config. API keys are read from env vars. Supports Ollama (local, no API key).
"""

from __future__ import annotations

import getpass
import os
import sys
import time
from pathlib import Path

def load_config(config_path: Path) -> dict:
    """Load seed config from YAML file."""
    try:
        import yaml
    except ImportError:
        print("Error: pyyaml is required. Run: uv sync", file=sys.stderr)
        sys.exit(1)

    if not config_path.exists():
        return {}

    with open(config_path) as f:
        data = yaml.safe_load(f)
    return data or {}


def wait_for_server(base_url: str, client) -> None:
    """Wait for the MLflow server to be ready."""
    import httpx

    api_url = f"{base_url.rstrip('/')}/api/2.0/mlflow/experiments/search"
    for attempt in range(1, 31):
        try:
            resp = client.post(api_url, json={"max_results": 1})
            if resp.status_code in (200, 400):  # 400 = bad request but server is up
                return
        except Exception:
            pass
        if attempt < 30:
            print(f"Waiting for MLflow server... (attempt {attempt}/30)")
            time.sleep(2)
        else:
            raise RuntimeError("MLflow server did not become ready")


def seed_experiments(base_url: str, config: dict, client) -> None:
    """Create experiments from config using REST API."""
    experiments = config.get("experiments") or []
    for name in experiments:
        try:
            get_url = f"{base_url.rstrip('/')}/api/2.0/mlflow/experiments/get-by-name"
            resp = client.get(get_url, params={"experiment_name": name})
            if resp.status_code == 200:
                print(f"  Experiment exists: {name}")
                continue
            if resp.status_code not in (404, 500):
                resp.raise_for_status()
        except Exception as e:
            err_str = str(e).lower()
            if "resource_does_not_exist" not in err_str and "404" not in err_str:
                print(f"  Warning: could not check experiment '{name}': {e}", file=sys.stderr)
                continue

        try:
            create_url = f"{base_url.rstrip('/')}/api/2.0/mlflow/experiments/create"
            resp = client.post(create_url, json={"name": name})
            resp.raise_for_status()
            print(f"  Created experiment: {name}")
        except Exception as e:
            if "RESOURCE_ALREADY_EXISTS" in str(e):
                print(f"  Experiment exists: {name}")
            else:
                print(f"  Warning: could not create experiment '{name}': {e}", file=sys.stderr)


def seed_gateway_secrets(base_url: str, secrets: list, client) -> dict[str, str]:
    """Create gateway secrets, return name -> secret_id mapping."""
    try:
        created_by = getpass.getuser()
    except (KeyError, OSError):
        created_by = "seed"
    result = {}
    api_base = f"{base_url.rstrip('/')}/api/3.0/mlflow/gateway"

    for secret in secrets:
        name = secret.get("name")
        provider = secret.get("provider")
        env_var = secret.get("env_var")

        if not name or not provider:
            continue

        # Ollama: create placeholder secret (Gateway API requires secret_id for all providers)
        if provider.lower() == "ollama":
            placeholder = "ollama-no-key-required"
            try:
                list_url = f"{api_base}/secrets/list"
                resp = client.get(list_url)
                if resp.status_code == 200:
                    for s in resp.json().get("secrets", []):
                        if s.get("secret_name") == name:
                            result[name] = s["secret_id"]
                            print(f"  Secret exists: {name}")
                            break
            except Exception:
                pass
            if name not in result:
                try:
                    create_url = f"{api_base}/secrets/create"
                    payload = {
                        "secret_name": name,
                        "secret_value": {"api_key": placeholder},
                        "provider": provider,
                        "auth_config": {},
                        "created_by": created_by,
                    }
                    resp = client.post(create_url, json=payload)
                    resp.raise_for_status()
                    result[name] = resp.json()["secret"]["secret_id"]
                    print(f"  Created secret: {name} (placeholder for local Ollama)")
                except Exception as e:
                    print(f"  Warning: could not create Ollama secret '{name}': {e}", file=sys.stderr)
            continue

        if not env_var:
            print(f"  Warning: secret '{name}' has no env_var, skipping", file=sys.stderr)
            continue

        api_key = os.environ.get(env_var, "").strip()
        if not api_key:
            print(f"  Skipping secret '{name}' ({env_var} not set)")
            continue

        try:
            list_url = f"{api_base}/secrets/list"
            resp = client.get(list_url)
            if resp.status_code == 200:
                data = resp.json()
                for s in data.get("secrets", []):
                    if s.get("secret_name") == name:
                        result[name] = s["secret_id"]
                        print(f"  Secret exists: {name}")
                        break
                else:
                    pass  # not found, create below
            else:
                pass  # list might not exist, try create
        except Exception:
            pass

        if name in result:
            continue

        try:
            create_url = f"{api_base}/secrets/create"
            payload = {
                "secret_name": name,
                "secret_value": {"api_key": api_key},
                "provider": provider,
                "auth_config": {},
                "created_by": created_by,
            }
            resp = client.post(create_url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            result[name] = data["secret"]["secret_id"]
            print(f"  Created secret: {name}")
        except Exception as e:
            err_str = str(e).lower()
            if "already exists" in err_str or "resource_already_exists" in err_str:
                # Race: created between list and create; re-fetch to get secret_id
                list_resp = client.get(f"{api_base}/secrets/list")
                if list_resp.status_code == 200:
                    for s in list_resp.json().get("secrets", []):
                        if s.get("secret_name") == name:
                            result[name] = s["secret_id"]
                            print(f"  Secret exists: {name}")
                            break
            else:
                print(f"  Warning: could not create secret '{name}': {e}", file=sys.stderr)

    return result


def seed_gateway_model_definitions(
    base_url: str, definitions: list, secret_ids: dict[str, str], client
) -> dict[str, str]:
    """Create gateway model definitions, return name -> model_definition_id mapping."""
    result = {}
    api_base = f"{base_url.rstrip('/')}/api/3.0/mlflow/gateway"

    for defn in definitions:
        name = defn.get("name")
        provider = defn.get("provider")
        model_name = defn.get("model_name")
        secret_name = defn.get("secret_name")

        if not name or not provider or not model_name:
            continue

        # Ollama uses placeholder secret; others need real API keys
        secret_id = secret_ids.get(secret_name)
        if not secret_id:
            print(f"  Skipping model definition '{name}' (secret '{secret_name}' not available)")
            continue

        try:
            list_url = f"{api_base}/model-definitions/list"
            resp = client.get(list_url)
            if resp.status_code == 200:
                data = resp.json()
                for m in data.get("model_definitions", []):
                    if m.get("name") == name:
                        result[name] = m["model_definition_id"]
                        print(f"  Model definition exists: {name}")
                        break
                else:
                    pass
            else:
                pass
        except Exception:
            pass

        if name in result:
            continue

        try:
            create_url = f"{api_base}/model-definitions/create"
            payload = {
                "name": name,
                "provider": provider,
                "model_name": model_name,
            }
            if secret_id:
                payload["secret_id"] = secret_id
            resp = client.post(create_url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            result[name] = data["model_definition"]["model_definition_id"]
            print(f"  Created model definition: {name}")
        except Exception as e:
            err_str = str(e).lower()
            if "already exists" in err_str or "resource_already_exists" in err_str:
                # Race: created between list and create; re-fetch to get model_definition_id
                list_resp = client.get(f"{api_base}/model-definitions/list")
                if list_resp.status_code == 200:
                    for m in list_resp.json().get("model_definitions", []):
                        if m.get("name") == name:
                            result[name] = m["model_definition_id"]
                            print(f"  Model definition exists: {name}")
                            break
            else:
                print(f"  Warning: could not create model definition '{name}': {e}", file=sys.stderr)

    return result


def seed_gateway_endpoints(
    base_url: str, endpoints: list, model_def_ids: dict[str, str], client
) -> None:
    """Create gateway endpoints."""
    api_base = f"{base_url.rstrip('/')}/api/3.0/mlflow/gateway"

    for ep in endpoints:
        name = ep.get("name")
        model_configs = ep.get("model_configs") or []

        if not name:
            continue

        # Build payload from available models, preserving YAML order.
        # First available = PRIMARY, rest = FALLBACK (enables skip when Ollama unavailable).
        model_configs_payload = []
        has_fallback = False
        for i, mc in enumerate(model_configs):
            def_name = mc.get("model_definition_name")
            def_id = model_def_ids.get(def_name)
            if not def_id:
                print(f"  Skipping model '{def_name}' for endpoint '{name}' (not found)")
                continue
            is_primary = len(model_configs_payload) == 0
            if not is_primary:
                has_fallback = True
            entry = {
                "model_definition_id": def_id,
                "linkage_type": "PRIMARY" if is_primary else "FALLBACK",
                "weight": float(mc.get("weight", 1)),
            }
            if not is_primary:
                entry["fallback_order"] = len(model_configs_payload)
            model_configs_payload.append(entry)
        if not model_configs_payload:
            print(f"  Skipping endpoint '{name}' (no model definitions available)")
            continue

        usage_tracking = ep.get("usage_tracking", False)

        # Check if endpoint already exists
        endpoint_exists = False
        existing_endpoint = None
        try:
            list_url = f"{api_base}/endpoints/list"
            resp = client.get(list_url)
            if resp.status_code == 200:
                data = resp.json()
                for e in data.get("endpoints", []):
                    if e.get("name") == name:
                        endpoint_exists = True
                        existing_endpoint = e
                        break
                if endpoint_exists:
                    print(f"  Endpoint exists: {name}")
        except Exception:
            pass

        if endpoint_exists:
            # Update usage_tracking if requested and different from current
            if usage_tracking and not existing_endpoint.get("usage_tracking"):
                try:
                    update_url = f"{api_base}/endpoints/update"
                    update_payload = {"usage_tracking": True}
                    if existing_endpoint.get("endpoint_id"):
                        update_payload["endpoint_id"] = existing_endpoint["endpoint_id"]
                    else:
                        update_payload["name"] = name
                    resp = client.post(update_url, json=update_payload)
                    resp.raise_for_status()
                    print(f"  Updated endpoint {name}: enabled usage tracking")
                except Exception as e:
                    print(f"  Warning: could not update usage tracking for '{name}': {e}", file=sys.stderr)
            continue

        try:
            create_url = f"{api_base}/endpoints/create"
            payload = {
                "name": name,
                "model_configs": model_configs_payload,
            }
            if has_fallback:
                payload["routing_strategy"] = "FALLBACK"
                payload["fallback_config"] = {
                    "strategy": "SEQUENTIAL",
                    "max_attempts": len(model_configs_payload),
                }
            if usage_tracking:
                payload["usage_tracking"] = True
            resp = client.post(create_url, json=payload)
            resp.raise_for_status()
            print(f"  Created endpoint: {name}")
        except Exception as e:
            err_str = str(e).lower()
            if "resource_already_exists" in err_str or "already exists" in err_str:
                print(f"  Endpoint exists: {name}")
            else:
                print(f"  Warning: could not create endpoint '{name}': {e}", file=sys.stderr)


def seed_prompts(base_url: str, prompts: list) -> None:
    """Register prompts from config using mlflow.genai (Python SDK)."""
    try:
        import mlflow.genai
    except ImportError:
        print("  Warning: mlflow[genai] required for prompts; skipping", file=sys.stderr)
        return

    # SDK uses MLFLOW_TRACKING_URI
    os.environ["MLFLOW_TRACKING_URI"] = base_url

    for p in prompts:
        name = p.get("name")
        template = p.get("template")
        commit_message = p.get("commit_message", "")

        if not name or not template:
            continue

        try:
            results = mlflow.genai.search_prompts(
                filter_string=f'name = "{name}"',
                max_results=1,
            )
            if results:
                print(f"  Prompt exists: {name}")
                continue
        except Exception as e:
            print(f"  Warning: could not check prompt '{name}': {e}", file=sys.stderr)
            continue

        try:
            mlflow.genai.register_prompt(
                name=name,
                template=template.strip(),
                commit_message=commit_message or None,
            )
            print(f"  Created prompt: {name}")
        except Exception as e:
            print(f"  Warning: could not create prompt '{name}': {e}", file=sys.stderr)


def main() -> None:
    try:
        import httpx
    except ImportError:
        print("Error: httpx is required. Run: uv sync", file=sys.stderr)
        sys.exit(1)

    base_url = os.environ.get("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")
    config_path = Path(
        os.environ.get("SEED_CONFIG") or str(Path(__file__).parent / "seed_resources.yaml")
    )

    config = load_config(config_path)
    gateway = config.get("gateway") or {}

    with httpx.Client(timeout=30.0) as client:
        wait_for_server(base_url, client)

        # Tracker: experiments
        if config.get("experiments"):
            print("Seeding experiments...")
            seed_experiments(base_url, config, client)

        # Gateway: secrets, model definitions, endpoints
        if gateway:
            print("Seeding gateway...")
            secrets = gateway.get("secrets") or []
            secret_ids = seed_gateway_secrets(base_url, secrets, client)

            definitions = gateway.get("model_definitions") or []
            model_def_ids = seed_gateway_model_definitions(
                base_url, definitions, secret_ids, client
            )

            endpoints = gateway.get("endpoints") or []
            seed_gateway_endpoints(base_url, endpoints, model_def_ids, client)

        # Prompts (uses Python SDK)
        if config.get("prompts"):
            print("Seeding prompts...")
            seed_prompts(base_url, config.get("prompts"))


if __name__ == "__main__":
    main()
