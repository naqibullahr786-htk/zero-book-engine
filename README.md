# ZERO BOOK ENGINE
Mobile-first multilingual book research and generation starter.

## Current capabilities
- Pashto / Dari / English dashboard (RTL-aware)
- Scholarly metadata discovery through OpenAlex and Crossref
- Book project creation and in-memory job status
- Optional Ollama-compatible model endpoint for draft generation
- Human approval gate before a project can be marked approved

## Important limitations
This is a starter project, not a finished publishing platform. Jobs are stored in memory and disappear when the server restarts. It does not provide unlimited free AI inference, verified full-text research, market-demand analytics, production-grade authentication, or guaranteed 150–200 page PDFs. Review all sources and generated text before publication.

## Run locally (computer/server required)
1. Install Python 3.11+
2. `pip install -r requirements.txt`
3. `uvicorn app.main:app --host 0.0.0.0 --port 8000`
4. Open `http://localhost:8000`

For AI drafting, configure an Ollama-compatible service and set:
- `OLLAMA_URL` (default `http://localhost:11434`)
- `OLLAMA_MODEL` (default `qwen2.5:7b`)

A phone browser can use the dashboard, but a phone is not expected to host the backend/model.

## Deploying
- Frontend: can be hosted as static files on Cloudflare Pages.
- Backend: deploy the Python app to a Python-capable host.
- Set `CORS_ORIGINS` to the exact frontend URL.
- Set `OLLAMA_URL` to a reachable model server if AI drafting is required.
- Do not expose an unauthenticated admin endpoint publicly. Add authentication and persistent storage before real public use.
