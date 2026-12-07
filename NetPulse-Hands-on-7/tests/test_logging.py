import io
import json
import re
from collections.abc import Generator
from pathlib import Path

import structlog
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

import app.main as main_module
from app.db.database import get_session
from app.logging_config import configure_logging
from app.services.device_service import DeviceService


@pytest.fixture
def api_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[tuple[TestClient, io.StringIO, sessionmaker[Session]], None, None]:
    log_output = io.StringIO()
    database_path = tmp_path / "logging-test.db"
    test_engine = create_engine(
        f"sqlite:///{database_path}",
        connect_args={"check_same_thread": False},
    )
    test_session_factory = sessionmaker(bind=test_engine, expire_on_commit=False)

    def override_get_session() -> Generator[Session, None, None]:
        session = test_session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    monkeypatch.setattr(main_module, "engine", test_engine)
    monkeypatch.setattr(
        main_module, "configure_logging", lambda: configure_logging(log_output)
    )
    main_module.app.dependency_overrides[get_session] = override_get_session

    try:
        with TestClient(main_module.app, raise_server_exceptions=False) as client:
            yield client, log_output, test_session_factory
    finally:
        main_module.app.dependency_overrides.clear()
        test_engine.dispose()


def json_events(output: io.StringIO) -> list[dict[str, object]]:
    return [json.loads(line) for line in output.getvalue().splitlines() if line.strip()]


def request_events(
    output: io.StringIO, event: str, request_id: str | None = None
) -> list[dict[str, object]]:
    matches = [item for item in json_events(output) if item.get("event") == event]
    if request_id is not None:
        matches = [item for item in matches if item.get("request_id") == request_id]
    return matches


def register_router(client: TestClient, device_id: str = "RTR-401") -> None:
    response = client.post(
        "/devices",
        json={
            "device_id": device_id,
            "name": "Logging Router",
            "device_type": "router",
            "ip_address": "192.168.40.1",
            "status": "online",
        },
    )
    assert response.status_code == 201


def test_generates_request_id_and_json_completion_fields(
    api_client: tuple[TestClient, io.StringIO, sessionmaker[Session]],
) -> None:
    client, output, _ = api_client

    response = client.get("/health")

    request_id = response.headers["X-Request-ID"]
    assert re.fullmatch(r"[0-9a-f]{32}", request_id)
    event = request_events(output, "request_completed", request_id)[-1]
    assert event["method"] == "GET"
    assert event["route"] == "/health"
    assert event["status_code"] == 200
    assert isinstance(event["duration_ms"], (int, float))
    assert event["level"] == "info"
    assert isinstance(event["timestamp"], str)
    assert event["timestamp"].endswith("Z")


def test_preserves_valid_supplied_request_id(
    api_client: tuple[TestClient, io.StringIO, sessionmaker[Session]],
) -> None:
    client, output, _ = api_client

    response = client.get("/health", headers={"X-Request-ID": "lab-trace_401"})

    assert response.headers["X-Request-ID"] == "lab-trace_401"
    assert request_events(output, "request_completed", "lab-trace_401")


def test_replaces_invalid_supplied_request_id(
    api_client: tuple[TestClient, io.StringIO, sessionmaker[Session]],
) -> None:
    client, output, _ = api_client

    response = client.get("/health", headers={"X-Request-ID": "invalid id!"})

    chosen_id = response.headers["X-Request-ID"]
    assert chosen_id != "invalid id!"
    assert re.fullmatch(r"[0-9a-f]{32}", chosen_id)
    assert all(event.get("request_id") != "invalid id!" for event in json_events(output))


def test_domain_errors_emit_exactly_one_warning(
    api_client: tuple[TestClient, io.StringIO, sessionmaker[Session]],
) -> None:
    client, output, _ = api_client
    register_router(client)
    output.seek(0)
    output.truncate(0)

    duplicate = client.post(
        "/devices",
        json={
            "device_id": "RTR-401",
            "name": "Logging Router",
            "device_type": "router",
            "ip_address": "192.168.40.1",
            "status": "online",
        },
        headers={"X-Request-ID": "duplicate-401"},
    )
    missing = client.get(
        "/devices/MISSING-401", headers={"X-Request-ID": "missing-401"}
    )

    assert duplicate.status_code == 409
    assert missing.status_code == 404
    warnings = [item for item in json_events(output) if item.get("level") == "warning"]
    assert len(warnings) == 2
    assert {item["error_type"] for item in warnings} == {
        "DeviceAlreadyExistsError",
        "DeviceNotFoundError",
    }
    assert len(request_events(output, "request_completed", "duplicate-401")) == 1
    assert len(request_events(output, "request_completed", "missing-401")) == 1


def test_validation_error_keeps_422_and_completes_request(
    api_client: tuple[TestClient, io.StringIO, sessionmaker[Session]],
) -> None:
    client, output, _ = api_client

    response = client.post(
        "/devices",
        json={
            "device_id": "BAD-401",
            "name": "Bad Router",
            "device_type": "router",
            "ip_address": "999.1.1.1",
            "status": "online",
        },
        headers={"X-Request-ID": "validation-401"},
    )

    assert response.status_code == 422
    completed = request_events(output, "request_completed", "validation-401")
    assert len(completed) == 1
    assert completed[0]["status_code"] == 422


def test_redaction_uses_configured_processor_chain() -> None:
    output = io.StringIO()
    configure_logging(output)

    structlog.get_logger("netpulse.test").info(
        "redaction_check", TOKEN="fake-token-value", device_id="RTR-401"
    )

    event = json.loads(output.getvalue())
    assert event["TOKEN"] == "***"
    assert event["device_id"] == "RTR-401"


def test_transition_events_share_request_id_and_do_not_duplicate_alert(
    api_client: tuple[TestClient, io.StringIO, sessionmaker[Session]],
) -> None:
    client, output, _ = api_client
    register_router(client)
    output.seek(0)
    output.truncate(0)

    first = client.patch(
        "/devices/RTR-401/status",
        json={"status": "offline"},
        headers={"X-Request-ID": "lab-trace-401"},
    )
    second = client.patch(
        "/devices/RTR-401/status",
        json={"status": "offline"},
        headers={"X-Request-ID": "lab-trace-402"},
    )

    assert first.status_code == 200
    assert first.headers["X-Request-ID"] == "lab-trace-401"
    assert second.status_code == 200
    first_events = [
        event
        for event in json_events(output)
        if event.get("request_id") == "lab-trace-401"
    ]
    assert {event["event"] for event in first_events} == {
        "device_status_changed",
        "offline_alert_created",
        "request_completed",
    }
    assert len(request_events(output, "offline_alert_created", "lab-trace-401")) == 1
    assert not request_events(output, "offline_alert_created", "lab-trace-402")
    assert not request_events(output, "device_status_changed", "lab-trace-402")
    assert len(client.get("/alerts").json()) == 1


def test_unexpected_exception_is_sanitized_and_logged_once(
    api_client: tuple[TestClient, io.StringIO, sessionmaker[Session]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, output, _ = api_client

    def fail_summary(self: DeviceService) -> dict[str, object]:
        raise RuntimeError("raw-secret-message")

    monkeypatch.setattr(DeviceService, "get_device_summary", fail_summary)
    response = client.get(
        "/devices/summary", headers={"X-Request-ID": "unexpected-401"}
    )

    assert response.status_code == 500
    errors = [item for item in json_events(output) if item.get("level") == "error"]
    assert len(errors) == 1
    assert errors[0]["event"] == "unexpected_exception"
    assert errors[0]["error_type"] == "RuntimeError"
    assert errors[0]["stack_trace"]
    assert "raw-secret-message" not in output.getvalue()
    completed = request_events(output, "request_completed", "unexpected-401")
    assert len(completed) == 1
    assert completed[0]["status_code"] == 500


def test_probe_preserves_status_and_alerts(
    api_client: tuple[TestClient, io.StringIO, sessionmaker[Session]],
) -> None:
    client, _, _ = api_client
    register_router(client)
    client.patch("/devices/RTR-401/status", json={"status": "offline"})

    response = client.get("/devices/RTR-401/probe")

    assert response.json() == {
        "device_id": "RTR-401",
        "reachable": True,
        "simulated": True,
    }
    assert client.get("/devices/RTR-401").json()["status"] == "offline"
    assert len(client.get("/alerts").json()) == 1
