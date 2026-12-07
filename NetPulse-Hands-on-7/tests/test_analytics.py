from collections.abc import Generator
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker

import app.main as main_module
from app.db.database import get_session
from app.db.models import AlertRow, DeviceRow
from scripts.seed_demo_alerts import cleanup_demo_alerts, seed_demo_alerts


@pytest.fixture
def analytics_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[tuple[TestClient, sessionmaker[Session]], None, None]:
    engine = create_engine(
        f"sqlite:///{tmp_path / 'analytics-test.db'}",
        connect_args={"check_same_thread": False},
    )
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_session() -> Generator[Session, None, None]:
        session = session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    monkeypatch.setattr(main_module, "engine", engine)
    main_module.app.dependency_overrides[get_session] = override_get_session
    try:
        with TestClient(main_module.app) as client:
            yield client, session_factory
    finally:
        main_module.app.dependency_overrides.clear()
        engine.dispose()


def add_device(
    session: Session,
    device_id: str,
    name: str,
    device_type: str,
    status: str,
) -> None:
    session.add(
        DeviceRow(
            device_id=device_id,
            name=name,
            device_type=device_type,
            ip_address="192.0.2.1",
            status=status,
        )
    )


def add_alert(session: Session, device_id: str, message: str, day: int) -> None:
    session.add(
        AlertRow(
            device_id=device_id,
            message=message,
            timestamp=datetime(2026, 12, day, tzinfo=timezone.utc),
        )
    )


def test_empty_analytics_has_zero_totals_and_empty_collections(
    analytics_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, _ = analytics_client

    response = client.get("/analytics/devices")

    assert response.status_code == 200
    assert response.json() == {
        "total_devices": 0,
        "online_devices": 0,
        "offline_devices": 0,
        "device_counts_by_type_and_status": [],
        "total_alerts": 0,
        "alert_counts_per_device": [],
        "repeated_alert_devices": [],
        "latest_alerts": [],
    }


def test_analytics_groups_counts_joins_and_orders_latest_alerts(
    analytics_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, session_factory = analytics_client
    with session_factory() as session:
        add_device(session, "RTR-101", "Core Router", "router", "online")
        add_device(session, "SW-102", "Floor Switch", "switch", "offline")
        add_device(session, "SRV-103", "Metrics Server", "server", "offline")
        add_alert(session, "RTR-101", "router alert one", 1)
        add_alert(session, "SRV-103", "server alert", 2)
        add_alert(session, "RTR-101", "router alert two", 3)
        add_alert(session, "RTR-101", "router alert three", 4)
        session.commit()

    response = client.get(
        "/analytics/devices", headers={"X-Request-ID": "analytics-701"}
    )
    payload = response.json()

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "analytics-701"
    assert (payload["total_devices"], payload["online_devices"], payload["offline_devices"]) == (
        3,
        1,
        2,
    )
    assert payload["device_counts_by_type_and_status"] == [
        {"device_type": "router", "status": "online", "count": 1},
        {"device_type": "server", "status": "offline", "count": 1},
        {"device_type": "switch", "status": "offline", "count": 1},
    ]
    assert payload["total_alerts"] == 4
    assert [
        (row["device_id"], row["alert_count"])
        for row in payload["alert_counts_per_device"]
    ] == [("RTR-101", 3), ("SRV-103", 1), ("SW-102", 0)]
    assert [
        (row["device_id"], row["alert_count"])
        for row in payload["repeated_alert_devices"]
    ] == [("RTR-101", 3)]
    assert [row["message"] for row in payload["latest_alerts"]] == [
        "router alert three",
        "router alert two",
        "server alert",
        "router alert one",
    ]
    assert payload["latest_alerts"][0]["device_name"] == "Core Router"

    with session_factory() as session:
        assert session.scalar(select(func.count(DeviceRow.device_id))) == 3
        assert session.scalar(select(func.count(AlertRow.id))) == 4


def test_demo_alert_seed_is_idempotent_and_cleanup_is_scoped(
    analytics_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, session_factory = analytics_client
    with session_factory() as session:
        add_device(session, "RTR-DEMO", "Demo Router", "router", "online")
        session.add(
            AlertRow(
                device_id="RTR-DEMO",
                message="Existing alert to preserve",
                timestamp=datetime(2026, 12, 1, tzinfo=timezone.utc),
            )
        )
        session.commit()

        added, first_ids = seed_demo_alerts(session)
        session.commit()
        repeated_added, second_ids = seed_demo_alerts(session)
        session.commit()

    assert added == 2
    assert repeated_added == 0
    assert second_ids == first_ids

    response = client.get("/analytics/devices")
    payload = response.json()
    assert response.status_code == 200
    assert payload["total_alerts"] == 3
    assert payload["repeated_alert_devices"] == [
        {
            "device_id": "RTR-DEMO",
            "name": "Demo Router",
            "device_type": "router",
            "alert_count": 3,
        }
    ]
    assert len(
        [
            alert
            for alert in payload["latest_alerts"]
            if alert["alert_id"] in first_ids
        ]
    ) == 2

    with session_factory() as session:
        deleted = cleanup_demo_alerts(session)
        session.commit()
        assert deleted == 2
        assert session.scalar(select(func.count(AlertRow.id))) == 1
        remaining = session.scalar(select(AlertRow.message))
        assert remaining == "Existing alert to preserve"