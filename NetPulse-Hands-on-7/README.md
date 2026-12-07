# NetPulse Hands-on 7

A beginner-friendly modular FastAPI network-monitoring exercise with SQLite persistence and safe structured request logging. It keeps the route, service, repository, and event layers from earlier hands-on projects and does not contact real devices.

## Setup

From the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run

```bash
python -m uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for Swagger UI and `http://127.0.0.1:8000/openapi.json` for the generated OpenAPI document. FastAPI builds that document from route declarations and Pydantic models.

## Dashboard

With the API running, start the React dashboard in another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL shown in the terminal. The development server proxies `/api` requests to FastAPI. The dashboard supports device registration and combined search, status, and device-type filters; its summary cards always reflect the full inventory.

## Analytics and demo alerts

`GET /analytics/devices` returns device totals, type/status counts, alert totals per device, repeated-alert devices, and the five latest alerts. The dashboard reads this endpoint independently from the inventory filters.

The demo-alert seed is repeatable and inserts two alerts for an existing device. Seed and clean up only the marked demo rows with:

```bash
python -m scripts.seed_demo_alerts
python -m scripts.seed_demo_alerts --cleanup
```

Cleanup deletes only rows whose message begins with `[NETPULSE-HANDS-ON-7-DEMO]`. Before seeding this project database, a backup was written to `backups/netpulse-before-demo-alert-seed.db`.

If the default FastAPI port is occupied by another Hands-on project, set the Vite proxy target for this run:

```bash
VITE_NETPULSE_API_TARGET=http://127.0.0.1:8001 npm run dev -- --port 5174
```

Uvicorn is the ASGI server, while `app.main:app` is the FastAPI ASGI application. ASGI supports asynchronous endpoints such as the simulated probe. The database CRUD routes are synchronous, so FastAPI can run their synchronous SQLAlchemy work in its worker thread pool. The probe route is asynchronous, but its synchronous existence check runs in a sync dependency before the probe `await`; that avoids making the SQLite lookup directly on the event loop. WSGI is the older, primarily synchronous Python web interface.

## Persistence and transactions

The default application stores records in `netpulse.db`. The request-scoped `get_session()` dependency creates one session, commits on success, rolls back on an exception, and closes the session. The repository and service never commit. A device status transition and its offline alert therefore commit or roll back together.

SQLite data persists after Uvicorn restarts. Tests use separate temporary database files and never touch `netpulse.db`. The regular database is ignored by Git.

## Structured logging and tracing

Application events are emitted as one JSON object per line. A completion event looks like:

```json
{"method":"PATCH","route":"/devices/{device_id}/status","status_code":200,"duration_ms":4.125,"event":"request_completed","request_id":"lab-trace-401","level":"info","timestamp":"2026-12-03T10:30:00.000000Z"}
```

`request_id` identifies one HTTP request across its log events. `device_id` identifies a monitored device and can appear in several requests. Supply `X-Request-ID` with 1-64 letters, numbers, underscores, or hyphens to correlate a client request; otherwise the app generates a 32-character UUID value. The chosen value is also returned in the `X-Request-ID` response header.

Use `INFO` for normal registration, status, alert, and request-completion events. Handled duplicate and missing-device requests use one `WARNING` from the exception handler. Unexpected failures use one `ERROR` containing the exception type and source-frame stack information, without raw exception text.

Safe logging rules: log identifiers and event metadata only. Never log request bodies, credentials, tokens, database URLs, or personal data. Exact top-level field names `password`, `token`, `api_key`, `authorization`, and `secret` are redacted case-insensitively as a safety net. This does not replace developer care, especially for nested sensitive structures.

## Swagger walkthrough

Use an empty disposable lab database or IDs that do not already exist. Do not delete an existing `netpulse.db` automatically. Register these two devices with `POST /devices`:

```json
{
  "device_id": "RTR-101",
  "name": "Branch Router",
  "device_type": "router",
  "ip_address": "192.168.10.1",
  "status": "online"
}
```

```json
{
  "device_id": "SW-102",
  "name": "Floor Switch",
  "device_type": "switch",
  "ip_address": "192.168.10.2",
  "status": "online"
}
```

Run `GET /devices/summary`. It should report two online devices and device types `["router", "switch"]`.

Use `PATCH /devices/RTR-101/status` with `{"status":"offline"}` twice. `GET /alerts` should contain exactly one alert. Run `GET /devices/RTR-101/probe`: it returns a simulated reachable result without changing status or alerts. Stop and restart Uvicorn, then confirm the devices and alert remain.

Swagger does not always expose arbitrary request headers. In Bash, a traced status update can be sent with:

```bash
curl -i -X PATCH http://127.0.0.1:8000/devices/RTR-101/status \
  -H 'Content-Type: application/json' \
  -H 'X-Request-ID: lab-trace-401' \
  -d '{"status":"offline"}'
```

The response header and the `device_status_changed`, `offline_alert_created`, and `request_completed` events should contain the same `request_id`. A repeated offline update does not emit another `offline_alert_created` event.

## Tests and demos

```bash
python -m pytest -q
python -m examples.async_probe_demo
python -m examples.sqlite_crud_demo
```

The async demo compares sequential and concurrent probes. The SQLite CRUD demo demonstrates Create, Read, Update, and Delete using only a temporary database; the public API intentionally has no DELETE endpoint.
