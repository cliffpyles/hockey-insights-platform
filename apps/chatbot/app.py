"""
Streamlit chatbot powered by the MLflow AI Gateway.

Uses the MLflow SDK (mlflow.deployments) to call the configured chat endpoint.
Provider-agnostic: model and provider are configured in MLflow, not here.
"""

from __future__ import annotations

import os

import streamlit as st

# Resolve gateway URL and endpoint from env (same as .env.example)
MLFLOW_GATEWAY_URL = os.environ.get("MLFLOW_GATEWAY_URL", "http://localhost:5000")
MLFLOW_CHAT_ENDPOINT = os.environ.get("MLFLOW_CHAT_ENDPOINT", "chat")


def get_client():
    """Return MLflow deployments client for the gateway. Provider-agnostic."""
    from mlflow.deployments import get_deploy_client
    return get_deploy_client(MLFLOW_GATEWAY_URL)


def chat(messages: list[dict], stream: bool = True):
    """Call the gateway chat endpoint. Returns response or stream iterator."""
    client = get_client()
    endpoint = MLFLOW_CHAT_ENDPOINT
    inputs = {"messages": messages, "stream": stream}
    return client.predict(endpoint=endpoint, inputs=inputs)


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
                response = chat(api_messages, stream=True)
                full = []
                placeholder = st.empty()
                for chunk in response:
                    if chunk.get("choices") and len(chunk["choices"]) > 0:
                        delta = chunk["choices"][0].get("delta") or {}
                        content = delta.get("content") or ""
                        if content:
                            full.append(content)
                            placeholder.markdown("".join(full))
                text = "".join(full)
                if not text:
                    text = "(No content in response)"
                st.session_state.messages.append({"role": "assistant", "content": text})
            except Exception as e:
                st.error(f"Gateway error: {e}")
                st.session_state.messages.append(
                    {"role": "assistant", "content": f"Error: {e}"}
                )


if __name__ == "__main__":
    main()
