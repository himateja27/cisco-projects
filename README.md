# NetPulse Hands-on 5

Project 5 pairs the FastAPI/SQLite device service with a React, JavaScript, and Vite dashboard. The project lives in [NetPulse-Hands-on-5](NetPulse-Hands-on-5/README.md); this repository still contains the other Hands-on projects.

## Start the API

```bash
cd NetPulse-Hands-on-5
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Swagger UI is at <http://127.0.0.1:8000/docs>. SQLite stores device data in this project's `netpulse.db`; the database is local and excluded from Git.

## Start the dashboard

In a second terminal:

```bash
cd NetPulse-Hands-on-5/frontend
npm install
npm run dev
```

The Vite development server proxies `/api` requests to FastAPI. The dashboard reads the inventory and shows total, online, and offline device counts.

## Verify

```bash
cd NetPulse-Hands-on-5
python -m pytest -q
cd frontend
npm run build
```
