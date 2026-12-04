# NetPulse Hands-on 2

A beginner-friendly, modular FastAPI network-monitoring exercise. The application uses a route, service, repository, and event design with in-memory storage. It does not contact real devices.

## Setup

From the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for Swagger UI and `http://127.0.0.1:8000/openapi.json` for the generated OpenAPI document. FastAPI builds that document from the route declarations and Pydantic models.

## Swagger walkthrough

Register these two devices with `POST /devices`:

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

Run `GET /devices/summary`. It should report two total devices, two online devices, no offline devices, and device types `["router", "switch"]`.

Use `PATCH /devices/RTR-101/status` with `{"status":"offline"}` twice. `GET /alerts` should contain exactly one alert. Run `GET /devices/RTR-101/probe` to receive a simulated reachable result. Probing does not change the device status, alert list, or stored data.

## Tests and async demo

```bash
python -m pytest -q
python -m examples.async_probe_demo
```

The demo compares sequential and concurrent simulated probes. All data is stored only in Python memory and is cleared whenever the application process restarts.
