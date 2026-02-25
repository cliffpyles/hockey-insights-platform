"""
Streamlit chatbot powered by the MLflow AI Gateway.

Uses direct HTTP to the MLflow AI Gateway only (no provider SDKs).
POST to /gateway/{endpoint}/mlflow/invocations per MLflow docs.
Provider-agnostic: model and provider are configured in MLflow, not here.
"""

from __future__ import annotations

import json
import os

import httpx
import streamlit as st

# Resolve gateway URL and endpoint from env (same as .env.example)
MLFLOW_GATEWAY_URL = os.environ.get("MLFLOW_GATEWAY_URL", "http://localhost:5000")
MLFLOW_CHAT_ENDPOINT = os.environ.get("MLFLOW_CHAT_ENDPOINT", "chat")


def chat_stream(messages: list[dict]):
    """
    Call the MLflow AI Gateway chat endpoint via HTTP.
    POST /gateway/{endpoint}/mlflow/invocations (see MLflow AI Gateway quickstart).
    Yields content deltas. No provider SDK — gateway only.
    """
    base = MLFLOW_GATEWAY_URL.rstrip("/")
    url = f"{base}/gateway/{MLFLOW_CHAT_ENDPOINT}/mlflow/invocations"
    payload = {"messages": messages, "stream": True}

    with httpx.Client(timeout=60.0) as client:
        with client.stream("POST", url, json=payload) as response:
            # Don't use raise_for_status() — it accesses response content and breaks streaming
            if response.status_code >= 400:
                body = response.read().decode(errors="replace")
                raise RuntimeError(
                    f"Gateway returned {response.status_code}: {body[:500]}"
                )
            for line in response.iter_lines():
                if not line or line.strip() == "data: [DONE]":
                    continue
                # Support both ndjson and SSE-style (data: {...})
                raw = line.strip()
                if raw.startswith("data: "):
                    raw = raw[6:]
                try:
                    chunk = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                if chunk.get("choices") and len(chunk["choices"]) > 0:
                    delta = chunk["choices"][0].get("delta") or {}
                    content = delta.get("content")
                    if content:
                        yield content


def main() -> None:
    st.set_page_config(page_title="Hockey Insights Chat", page_icon="🏒")
    st.title("Hockey Insights Chat")
    st.caption("Powered by MLflow AI Gateway — model and provider configured in MLflow.")

    # Optional hockey-themed system prompt; can be overridden in UI
    default_system = (
        "You are a helpful assistant with knowledge of hockey. "
        "Answer questions about rules, history, tactics, and the NHL in a clear and engaging way."
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Ask about hockey or anything else..."):
        st.session_state.messages.append({"role": "user", "content": prompt})

        with st.chat_message("user"):
            st.markdown(prompt)

        # Build messages for the model: optional system + history + new user message
        api_messages = [{"role": "system", "content": default_system}]
        for m in st.session_state.messages:
            api_messages.append({"role": m["role"], "content": m["content"]})

        with st.chat_message("assistant"):
            try:
                full = []
                placeholder = st.empty()
                for content in chat_stream(api_messages):
                    full.append(content)
                    placeholder.markdown("".join(full))
                text = "".join(full)
                if not text:
                    text = "(No content in response)"
                st.session_state.messages.append({"role": "assistant", "content": text})
            except httpx.HTTPStatusError as e:
                msg = f"Gateway error: {e.response.status_code} — {e.response.text[:200]}"
                st.error(msg)
                st.session_state.messages.append({"role": "assistant", "content": msg})
            except Exception as e:
                st.error(f"Gateway error: {e}")
                st.session_state.messages.append(
                    {"role": "assistant", "content": f"Error: {e}"}
                )


if __name__ == "__main__":
    main()
