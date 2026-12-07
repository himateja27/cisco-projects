from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

import app.main as main_module
from app.db.database import get_session


@pytest.fixture
def api_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[TestClient, None, None]:
    database_path = tmp_path / "listing-test.db"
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
    main_module.app.dependency_overrides[get_session] = override_get_session
    try:
        with TestClient(main_module.app) as client:
            yield client
    finally:
        main_module.app.dependency_overrides.clear()
        test_engine.dispose()


def register_device(
    client: TestClient,
    device_id: str,
    name: str,
    device_type: str,
    ip_address: str,
    status: str,
) -> None:
    response = client.post(
        "/devices",
        json={
            "device_id": device_id,
            "name": name,
            "device_type": device_type,
            "ip_address": ip_address,
            "status": status,
        },
    )
    assert response.status_code == 201


def test_list_devices_filters_sorts_and_paginates(api_client: TestClient) -> None:
    register_device(api_client, "SW-300", "Office Switch", "switch", "10.0.0.3", "online")
    register_device(api_client, "RTR-100", "Core Router", "router", "10.0.0.1", "online")
    register_device(api_client, "RTR-200", "Branch Router", "router", "10.0.0.2", "offline")

    response = api_client.get(
        "/devices",
        params={
            "status": "online",
            "device_type": "router",
            "search": "core",
            "limit": 1,
            "offset": 0,
        },
        headers={"X-Request-ID": "listing-501"},
    )

    assert response.status_code == 200
    assert [device["device_id"] for device in response.json()] == ["RTR-100"]
    assert response.headers["X-Request-ID"] == "listing-501"

    sorted_response = api_client.get("/devices")
    assert [device["device_id"] for device in sorted_response.json()] == [
        "RTR-100",
        "RTR-200",
        "SW-300",
    ]


def test_register_device_returns_schema_and_persists(api_client: TestClient) -> None:
    payload = {
        "device_id": "SRV-400",
        "name": "Metrics Server",
        "device_type": "server",
        "ip_address": "10.0.0.40",
    }

    response = api_client.post("/devices", json=payload)

    assert response.status_code == 201
    assert response.json() == {**payload, "status": "online"}
    assert api_client.get("/devices/SRV-400").json() == response.json()

    duplicate = api_client.post("/devices", json=payload)
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "Device 'SRV-400' already exists"


@pytest.mark.parametrize("field", ["device_id", "name", "device_type", "ip_address"])
def test_register_device_requires_fields(api_client: TestClient, field: str) -> None:
    payload = {
        "device_id": "SRV-402",
        "name": "Metrics Server",
        "device_type": "server",
        "ip_address": "10.0.0.42",
    }
    del payload[field]

    response = api_client.post("/devices", json=payload)

    assert response.status_code == 422
    assert any(error["loc"][-1] == field for error in response.json()["detail"])


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("device_id", " "),
        ("name", " "),
        ("device_type", "firewall"),
        ("ip_address", "not-an-ip"),
    ],
)
def test_register_device_rejects_invalid_fields(
    api_client: TestClient, field: str, value: str
) -> None:
    payload = {
        "device_id": "SRV-401",
        "name": "Metrics Server",
        "device_type": "server",
        "ip_address": "10.0.0.41",
        field: value,
    }

    response = api_client.post("/devices", json=payload)

    assert response.status_code == 422
    assert any(error["loc"][-1] == field for error in response.json()["detail"])


def test_list_devices_returns_empty_json_list_when_no_match(
    api_client: TestClient,
) -> None:
    response = api_client.get("/devices", params={"search": "missing-device"})

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"offset": -1}])
def test_list_devices_rejects_invalid_pagination(
    api_client: TestClient, params: dict[str, int]
) -> None:
    response = api_client.get("/devices", params=params)

    assert response.status_code == 422
