# NetPulse Hands-on 3

Project 3 adds SQLite persistence to the modular FastAPI device monitor. It keeps devices and offline-transition alerts across restarts, while tests use isolated temporary databases. The implementation and full walkthrough are in [NetPulse-Hands-on-3](NetPulse-Hands-on-3/README.md).

## Run

```bash
cd NetPulse-Hands-on-3
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Swagger UI: <http://127.0.0.1:8000/docs>. FastAPI generates `/openapi.json` from its route declarations and Pydantic models.

## Persistence

The app's SQLite database is `NetPulse-Hands-on-3/netpulse.db`. Requests use a SQLAlchemy session; the repository performs CRUD while the request dependency commits successful operations and rolls back failures. Never delete an existing database to start the demo; choose unused device IDs instead.

## Verify

```bash
cd NetPulse-Hands-on-3
python -m pytest -q
python -m examples.async_probe_demo
python -m examples.sqlite_crud_demo
```

The CRUD demonstration uses a temporary database. The public API intentionally has no DELETE route.
