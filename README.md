# Insurance Chatbot + Dynatrace

A runnable reference implementation of a client-hosted insurance chatbot with Dynatrace (OpenTelemetry) tracing.

## What is included

- React UI: signup, signin, Microsoft Entra ID SSO button, and insurance chatbot.
- FastAPI backend: authentication and insurance chatbot endpoint.
- Dynatrace tracing of each chat request via OpenTelemetry (spans carry user email and conversation ID).
- Sample insurance knowledge base.

> This is a development reference, not a production-ready insurance system. Use synthetic policy data only. Do not connect real customer records or expose secrets in the browser.

## Architecture

1. Sign in to the UI (local email/password or configured Entra SSO).
2. Ask a question. The chatbot retrieves policy knowledge and generates an answer.
3. Dynatrace records the execution when tracing credentials are configured.

## Requirements

- Python 3.11+
- Node.js 20+
- A Claude (Anthropic) API key (or compatible Messages API endpoint)
- Optional Dynatrace environment and API token (scope `openTelemetryTrace.ingest`)
- Optional Microsoft Entra ID app registration

## 1. Configure backend

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env   # Windows
# cp .env.example .env   # macOS/Linux
```

Edit `backend/.env`:

```env
CLAUDE_API_KEY=your-key
CLAUDE_MODEL=claude-sonnet-5-5
DT_OTLP_ENDPOINT=https://<your-env-id>.live.dynatrace.com/api/v2/otlp
DT_API_TOKEN=your-dynatrace-token
JWT_SECRET=replace-with-a-long-random-secret
```

Without a Claude key, the API uses a clearly labelled deterministic demo response so that the UI can still be tested. Dynatrace traces are sent only when both DT_OTLP_ENDPOINT and DT_API_TOKEN are set; find them under Distributed Traces, service `insurance-chatbot-api`.

## 2. Start backend

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 7767
```

API docs: http://localhost:7767/docs

## 3. Start frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev -- --host 0.0.0.0 --port 9999
```

Open http://localhost:9999

## 4. Entra ID SSO (optional)

Register a **Single-page application** in Microsoft Entra ID and add this redirect URI:

`http://localhost:9999`

Set these values in `frontend/.env`:

```env
VITE_ENTRA_CLIENT_ID=your-client-id
VITE_ENTRA_TENANT_ID=your-tenant-id
VITE_API_BASE_URL=http://localhost:7767
```

The SSO button uses MSAL in the browser. The backend validates the Microsoft access token against Microsoft's signing keys and checks the configured audience/issuer. For production, configure HTTPS, a tenant-specific app registration, consent, conditional access, and a carefully reviewed token-validation policy.

## Important limitations

- The demo chatbot uses a small synthetic knowledge base, not a real insurer's policy administration system.
- Dynatrace trace visibility depends on the client's token scope, retention, and span-attribute capture settings.
- Do not use this demo for underwriting, claims decisions, coverage determinations, or customer-facing production advice.
