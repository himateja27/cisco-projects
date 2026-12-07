# NetPulse Hands-on 6

Project 6 extends the FastAPI/SQLite service with a React and Vite dashboard. Register devices from the UI, search by ID/name/IP, combine backend status and device-type filters, and view full-inventory counts. The project-specific guide is [NetPulse-Hands-on-6](NetPulse-Hands-on-6/README.md).

## Start the API

```bash
cd NetPulse-Hands-on-6
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

The API uses the local `netpulse.db`; the tests use isolated temporary SQLite files. API documentation is at <http://127.0.0.1:8000/docs>.

## Start the dashboard

In a second terminal:

```bash
cd NetPulse-Hands-on-6/frontend
npm install
npm run dev
```

The Vite `/api` proxy forwards requests to FastAPI. Use `Add Device` to register a router, switch, or server. Filters are sent to the backend and can be combined; summary cards always reflect the entire inventory.

## Verify

```bash
cd NetPulse-Hands-on-6
python -m pytest tests/ -q
cd frontend
npm run build
```
