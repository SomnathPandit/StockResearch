# Stock Research API

Run from the project root (defaults to port 8000):

```powershell
uv run python -m api
```

Set `API_PORT` to choose another port:

```powershell
$env:API_PORT = "8080"
uv run python -m api
```

The API exposes two POST endpoints:

- `/doResearch` accepts `{"ticker": "BHEL"}`. The ticker is optional and defaults to the configured ticker.
- `/doChat` accepts `{"message": "Summarize the latest research", "session_id": "research-chat"}`. Reuse a session ID to continue that chat.

Interactive API documentation is available at `/docs`.
