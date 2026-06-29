from __future__ import annotations

import json
import os

import requests
import streamlit as st


API_URL = os.getenv("API_URL", "http://localhost:8000/api/chat")
MODEL_NAME = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
SESSION_ID = "default"

st.set_page_config(page_title="Local LLM Chat", page_icon="💬", layout="centered")
st.markdown(
    """
    <style>
      .block-container {max-width: 820px; padding-top: 2rem;}
      [data-testid="stChatMessage"] {border-radius: 16px; padding: .25rem .75rem;}
      .status-dot {display:inline-block;width:8px;height:8px;border-radius:50%;
                   background:#36c98f;margin-right:7px;}
      .small-note {color:#77808f;font-size:.85rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Local LLM Chat")
st.caption("Private, streamed answers with conversation memory")

with st.sidebar:
    st.header("About this demo")
    st.markdown('<span class="status-dot"></span>Local-first architecture', unsafe_allow_html=True)
    st.write(f"**Model:** `{MODEL_NAME}`")
    st.write(f"**Session:** `{SESSION_ID}`")
    st.write("Responses stream through FastAPI and completed exchanges persist in SQLite.")
    st.divider()
    st.markdown(
        '<p class="small-note">Ollama must be running on the host before sending a message.</p>',
        unsafe_allow_html=True,
    )

if "messages" not in st.session_state:
    st.session_state.messages = []
if "generating" not in st.session_state:
    st.session_state.generating = False

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input(
    "Ask a question or tell me something to remember…",
    disabled=st.session_state.generating,
    max_chars=4000,
)

if prompt:
    st.session_state.generating = True
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    answer = ""
    error_message = None
    with st.chat_message("assistant"):
        placeholder = st.empty()
        placeholder.markdown("▌")
        try:
            with requests.post(
                API_URL,
                json={"session_id": SESSION_ID, "message": prompt},
                stream=True,
                timeout=(10, 180),
            ) as response:
                response.raise_for_status()
                for raw_line in response.iter_lines(decode_unicode=True):
                    if not raw_line or not raw_line.startswith("data: "):
                        continue
                    event = json.loads(raw_line[6:])
                    if event["type"] == "token":
                        answer += event["content"]
                        placeholder.markdown(answer + "▌")
                    elif event["type"] == "error":
                        error_message = event["message"]
                    elif event["type"] == "done":
                        break
        except requests.RequestException:
            error_message = (
                "The chat service is unavailable. Start FastAPI and confirm Ollama is running."
            )
        except (json.JSONDecodeError, KeyError):
            error_message = "The server returned an unexpected streaming response."

        if error_message:
            placeholder.error(error_message)
        elif answer:
            placeholder.markdown(answer)
            st.session_state.messages.append({"role": "assistant", "content": answer})
        else:
            placeholder.warning("The model returned no text. Please try again.")

    st.session_state.generating = False
