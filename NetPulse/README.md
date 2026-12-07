# NetPulse

A beginner-friendly, layered FastAPI device-monitoring API backed by in-memory Python storage.

## Setup

Create and activate a virtual environment from the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Start

```bash
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for Swagger UI. Data is stored in memory and is cleared whenever the application process restarts.

## API endpoints

- `POST /devices` registers a router, switch, or server and returns `201`. Duplicate IDs return `409`.
- `GET /devices` lists registered devices.
- `GET /devices/{device_id}` returns one device or `404`.
- `PATCH /devices/{device_id}/status` updates a status or returns `404`.
- `GET /alerts` lists offline-transition alerts.
- `GET /health` returns `{"status":"ok"}`.

FastAPI generates `/openapi.json` from the route declarations and Pydantic request/response models; Swagger UI at `/docs` reads that OpenAPI document.

## Responsibilities

- `app/routes/devices.py` defines HTTP paths, response models, and maps service errors to HTTP `409` and `404` responses.
- `app/services/device_service.py` applies registration, lookup, and status-transition rules without depending on HTTP.
- `app/repositories/device_repository.py` owns instance-level in-memory device and alert storage and returns model copies.
- `app/events.py` creates an alert through the repository only when a stored device changes from online to offline.
- `app/models.py` defines and validates the Pydantic API models, including IPv4 addresses.
- `app/main.py` creates one shared repository/service for the application process and includes the API router.

The API uses Python dictionaries and lists only. The shared in-memory data persists between requests handled by one process and clears when that process restarts.
