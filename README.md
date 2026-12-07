# NetPulse Hands-on 4

Project 4 builds on the modular, SQLite-backed FastAPI monitor with structured JSON logging and request tracing. The project code and detailed walkthrough are in [NetPulse-Hands-on-4](NetPulse-Hands-on-4/README.md).

## Run

```bash
cd NetPulse-Hands-on-4
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/docs> for Swagger UI. The API uses the local `netpulse.db` in this project folder; tests use temporary databases.

## Request tracing

Supply a valid `X-Request-ID` header to correlate a request with its structured log events. The same value is returned in the response header. Missing or invalid IDs are replaced with a generated ID. Logs avoid request bodies and redact sensitive fields.

## Verify

```bash
cd NetPulse-Hands-on-4
python -m pytest -q
```

The API also exposes `/openapi.json`; FastAPI generates it from route declarations and Pydantic models.
