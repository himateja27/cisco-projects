# NetPulse Hands-on 7

Project 7 adds SQLite-backed device analytics to the FastAPI and React/Vite dashboard. It shows grouped type/status counts, alert totals per device, repeated-alert devices, and latest alerts. The project-specific guide is [NetPulse-Hands-on-7](NetPulse-Hands-on-7/README.md).

## Start the API

```bash
cd NetPulse-Hands-on-7
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

API docs: <http://127.0.0.1:8000/docs>. Analytics: <http://127.0.0.1:8000/analytics/devices>.

## Start the dashboard

In a second terminal:

```bash
cd NetPulse-Hands-on-7/frontend
npm install
npm run dev
```

The dashboard combines device registration, backend search and filters, device distribution bars, repeated-alert devices, and latest-alert cards. Demo alerts are clearly marked and can be seeded or removed with the command documented in the project guide.

## Verify

```bash
cd NetPulse-Hands-on-7
python -m pytest -q
cd frontend
npm run build
```
