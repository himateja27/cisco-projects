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
