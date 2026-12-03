from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import database
from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def session_factory(tmp_path: Path):
    database_path = tmp_path / "netpulse-test.db"
    engine = create_engine(
        f"sqlite:///{database_path}",
        connect_args={"check_same_thread": False},
    )
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    Base.metadata.create_all(engine)
    yield factory
    engine.dispose()


def create_router(device_id: str = "RTR-101") -> DeviceCreate:
    return DeviceCreate(
        device_id=device_id,
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
        status="online",
    )


def test_database_create_read_and_update(session_factory) -> None:
    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(create_router())
        assert service.get("RTR-101").status == "online"

        updated = service.update_status("RTR-101", "offline")
        assert updated.status == "offline"
        session.commit()

    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        assert service.get("RTR-101").status == "offline"


def test_database_summary_has_counts_and_sorted_types(session_factory) -> None:
    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(create_router())
        service.register(
            DeviceCreate(
                device_id="SW-102",
                name="Floor Switch",
                device_type="switch",
                ip_address="192.168.10.2",
            )
        )

        assert service.get_device_summary() == {
            "total_devices": 2,
            "online_count": 2,
            "offline_count": 0,
            "device_types": ["router", "switch"],
        }


def test_database_duplicate_and_missing_errors(session_factory) -> None:
    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(create_router())

        with pytest.raises(DeviceAlreadyExistsError):
            service.register(create_router())

        with pytest.raises(DeviceNotFoundError):
            service.get("MISSING")

        with pytest.raises(DeviceNotFoundError):
            service.update_status("MISSING", "offline")


def test_database_creates_only_one_transition_alert(session_factory) -> None:
    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(create_router())
        service.update_status("RTR-101", "offline")
        service.update_status("RTR-101", "offline")
        session.commit()

    with session_factory() as session:
        alerts = SQLAlchemyDeviceRepository(session).list_alerts()
        assert len(alerts) == 1
        assert alerts[0].device_id == "RTR-101"


def test_get_session_rolls_back_status_and_alert_together(
    session_factory, monkeypatch: pytest.MonkeyPatch
) -> None:
    with session_factory() as session:
        session.add(
            DeviceRow(
                device_id="RTR-101",
                name="Branch Router",
                device_type="router",
                ip_address="192.168.10.1",
                status="online",
            )
        )
        session.commit()

    monkeypatch.setattr(database, "SessionLocal", session_factory)
    dependency = database.get_session()
    session = next(dependency)
    service = DeviceService(SQLAlchemyDeviceRepository(session))
    service.update_status("RTR-101", "offline")
    session.flush()

    with pytest.raises(RuntimeError, match="test failure"):
        dependency.throw(RuntimeError("test failure"))

    with session_factory() as fresh_session:
        assert fresh_session.get(DeviceRow, "RTR-101").status == "online"
        assert fresh_session.query(AlertRow).count() == 0


def test_database_persists_across_separate_sessions(session_factory) -> None:
    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(create_router("RTR-201"))
        session.commit()

    with session_factory() as session:
        persisted = SQLAlchemyDeviceRepository(session).get_device("RTR-201")
        assert persisted is not None
        assert persisted.name == "Branch Router"
