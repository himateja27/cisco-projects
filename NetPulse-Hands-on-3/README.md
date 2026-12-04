# NetPulse Hands-on 3

A beginner-friendly modular FastAPI network-monitoring exercise with SQLite persistence. It keeps the route, service, repository, and event layers from Hands-on 2 and does not contact real devices.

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

Uvicorn is the ASGI server, while `app.main:app` is the FastAPI ASGI application. ASGI supports asynchronous endpoints such as the simulated probe. The database CRUD routes are synchronous, so FastAPI can run their synchronous SQLAlchemy work in its worker thread pool. The probe route is asynchronous, but its synchronous existence check runs in a sync dependency before the probe `await`; that avoids making the SQLite lookup directly on the event loop. WSGI is the older, primarily synchronous Python web interface.

## Persistence and transactions

The default application stores records in `netpulse.db`. The request-scoped `get_session()` dependency creates one session, commits on success, rolls back on an exception, and closes the session. The repository and service never commit. A device status transition and its offline alert therefore commit or roll back together.

SQLite data persists after Uvicorn restarts. Tests use separate temporary database files and never touch `netpulse.db`. The regular database is ignored by Git.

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

## Tests and demos

```bash
python -m pytest -q
python -m examples.async_probe_demo
python -m examples.sqlite_crud_demo
```

The async demo compares sequential and concurrent probes. The SQLite CRUD demo demonstrates Create, Read, Update, and Delete using only a temporary database; the public API intentionally has no DELETE endpoint.
