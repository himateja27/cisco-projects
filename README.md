# NetPulse Project 1

This branch presents Project 1: a small FastAPI device-monitoring API with an in-memory repository. It registers routers, switches, and servers, updates device status, and records an alert on an online-to-offline transition.

Project files and its full guide: [NetPulse Project 1](NetPulse/README.md).

## Run

From the project folder:

```bash
cd NetPulse
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/docs> for Swagger UI. The API uses Python memory only; devices and alerts clear when the server restarts.

## Verify

```bash
cd NetPulse
python -m pytest -q
```

The remaining Hands-on projects are also present in this repository; this branch's root guide focuses on Project 1.
