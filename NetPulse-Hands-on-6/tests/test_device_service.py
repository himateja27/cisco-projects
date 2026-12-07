import asyncio

import pytest

from app.models import DeviceCreate, DeviceStatus
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)
from app.services.probe import simulate_device_probe


@pytest.fixture
def service() -> tuple[DeviceService, InMemoryDeviceRepository]:
    repository = InMemoryDeviceRepository()
    return DeviceService(repository), repository


def make_device(
    device_id: str,
    device_type: str = "router",
    status: DeviceStatus = "online",
) -> DeviceCreate:
    return DeviceCreate(
        device_id=device_id,
        name=f"Device {device_id}",
        device_type=device_type,  # type: ignore[arg-type]
        ip_address="192.168.10.1",
        status=status,
    )


def test_register_device(service: tuple[DeviceService, InMemoryDeviceRepository]) -> None:
    device_service, _ = service

    registered = device_service.register(make_device("RTR-101"))

    assert registered.device_id == "RTR-101"
    assert device_service.get("RTR-101") == registered


def test_duplicate_device_id_raises(
    service: tuple[DeviceService, InMemoryDeviceRepository],
) -> None:
    device_service, _ = service
    device_service.register(make_device("RTR-101"))

    with pytest.raises(DeviceAlreadyExistsError):
        device_service.register(make_device("RTR-101"))


def test_missing_device_raises(
    service: tuple[DeviceService, InMemoryDeviceRepository],
) -> None:
    device_service, _ = service

    with pytest.raises(DeviceNotFoundError):
        device_service.get("MISSING")

    with pytest.raises(DeviceNotFoundError):
        device_service.update_status("MISSING", "offline")


def test_initial_offline_registration_creates_no_alert(
    service: tuple[DeviceService, InMemoryDeviceRepository],
) -> None:
    device_service, repository = service

    device_service.register(make_device("RTR-101", status="offline"))

    assert repository.list_alerts() == []


def test_online_to_offline_creates_one_alert(
    service: tuple[DeviceService, InMemoryDeviceRepository],
) -> None:
    device_service, repository = service
    device_service.register(make_device("RTR-101"))

    updated = device_service.update_status("RTR-101", "offline")

    assert updated.status == "offline"
    assert len(repository.list_alerts()) == 1
    assert repository.list_alerts()[0].device_id == "RTR-101"


def test_repeated_offline_update_keeps_one_alert(
    service: tuple[DeviceService, InMemoryDeviceRepository],
) -> None:
    device_service, repository = service
    device_service.register(make_device("RTR-101"))

    device_service.update_status("RTR-101", "offline")
    device_service.update_status("RTR-101", "offline")

    assert len(repository.list_alerts()) == 1


def test_empty_summary(service: tuple[DeviceService, InMemoryDeviceRepository]) -> None:
    device_service, _ = service

    assert device_service.get_device_summary() == {
        "total_devices": 0,
        "online_count": 0,
        "offline_count": 0,
        "device_types": [],
    }


def test_populated_summary_has_sorted_unique_device_types(
    service: tuple[DeviceService, InMemoryDeviceRepository],
) -> None:
    device_service, _ = service
    device_service.register(make_device("SW-102", device_type="switch"))
    device_service.register(make_device("RTR-101", device_type="router"))
    device_service.register(
        make_device("SRV-103", device_type="server", status="offline")
    )
    device_service.register(make_device("RTR-104", device_type="router"))

    assert device_service.get_device_summary() == {
        "total_devices": 4,
        "online_count": 3,
        "offline_count": 1,
        "device_types": ["router", "server", "switch"],
    }


def test_simulate_device_probe_uses_no_repository() -> None:
    result = asyncio.run(simulate_device_probe("RTR-101"))

    assert result == {
        "device_id": "RTR-101",
        "reachable": True,
        "simulated": True,
    }


def test_list_applies_default_size_only_when_offset_is_supplied(
    service: tuple[DeviceService, InMemoryDeviceRepository],
) -> None:
    device_service, _ = service
    for number in range(55):
        device_service.register(make_device(f"DEV-{number:03d}"))

    assert len(device_service.list()) == 55

    paged = device_service.list(offset=2)
    assert len(paged) == 50
    assert paged[0].device_id == "DEV-002"
    assert paged[-1].device_id == "DEV-051"
