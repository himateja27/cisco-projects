# NetPulse Hands-on 2

Project 2 is a modular FastAPI network-monitoring API with in-memory storage, simulated device probes, status updates, and offline-transition alerts. The implementation is in [NetPulse-Hands-on-2](NetPulse-Hands-on-2/README.md); the other Hands-on projects remain available in this repository.

## Run

From the repository root:

```bash
cd NetPulse-Hands-on-2
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/docs> for Swagger UI. FastAPI generates `/openapi.json` from the routes and Pydantic schemas.

## API

- `POST /devices` registers a router, switch, or server.
- `GET /devices` lists devices; `GET /devices/{device_id}` retrieves one.
- `PATCH /devices/{device_id}/status` updates status.
- `GET /alerts` lists alerts; `GET /health` checks the service.

An alert is recorded only on an existing device's first online-to-offline transition. Probes are simulated and do not contact real devices. Data is held in memory and clears when the process restarts.

## Verify

```bash
cd NetPulse-Hands-on-2
python -m pytest -q
python -m examples.async_probe_demo
```
