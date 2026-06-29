# Maistorage Interview

A simple LLM chat demo built with FastAPI, Streamlit, SQLite, and Ollama. It streams responses with Server-Sent Events and keeps the latest conversation history in SQLite.

## Run with Docker

1. Install Ollama, then run `ollama pull llama3.2:3b`.
2. Make sure Ollama is running.
3. Run `docker compose up --build`.
4. Open `http://localhost:8501`.

## Run the tests

```bash
python -m pip install -r requirements-dev.txt
pytest -q
```

The automated tests use a fake LLM, so they are fast and do not require Ollama.
