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


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"offset": -1}])
def test_list_devices_rejects_invalid_pagination(
    api_client: TestClient, params: dict[str, int]
) -> None:
    response = api_client.get("/devices", params=params)

    assert response.status_code == 422
