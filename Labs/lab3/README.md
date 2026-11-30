# Lab 3 · LLM agents and tool usage

The [Lab 3 submission](app/agent/README.md) contains the specification, tool contract, recorded conversations and reflection. The implementation is in [app.py](app/agent/app.py).

## Run the lab

From this directory, with Docker Desktop and the local Ollama service running, check that `ollama list` includes `llama3.1:8b-instruct-q4_K_M`. The Compose defaults use that model and the host's OpenAI-compatible Ollama endpoint. The value `ollama` in Compose is a local client placeholder.

```powershell
docker compose up --build -d
```

Open [the chat](http://localhost:8000), ask **Summarize failed logins for VPN.**, and expand the tool step. The Python result should show five attempts, three failures and two distinct accounts with failures. Start a new chat for an independent test.

To use another tool-capable model, set `API_BASE_URL`, `MODEL` and `API_KEY` in the local environment or in an untracked `.env` file beside `compose.yml`. The URL must be reachable from the container. Set `PORT` to choose another host port.

Stop the lab with `docker compose down`.
