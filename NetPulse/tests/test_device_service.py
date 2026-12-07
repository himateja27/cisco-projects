import pytest
from pydantic import ValidationError

from app.models import DeviceCreate, DeviceStatus, DeviceType
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
	DeviceAlreadyExistsError,
	DeviceNotFoundError,
	DeviceService,
)


@pytest.fixture
def service() -> DeviceService:
	return DeviceService(InMemoryDeviceRepository())


def make_device(
	device_id: str = "RTR-101",
	device_type: DeviceType = DeviceType.ROUTER,
	status: DeviceStatus = DeviceStatus.ONLINE,
	ip_address: str = "192.168.10.1",
) -> DeviceCreate:
	return DeviceCreate(
		device_id=device_id,
		name=f"Test {device_type.value.title()}",
		device_type=device_type,
		ip_address=ip_address,
		status=status,
	)


@pytest.mark.parametrize(
	"device_type",
	[DeviceType.ROUTER, DeviceType.SWITCH, DeviceType.SERVER],
)
def test_register_supported_device_types(
	service: DeviceService, device_type: DeviceType
) -> None:
	device = service.register(make_device(device_type=device_type))

	assert device.device_type == device_type
	assert service.list() == [device]


def test_duplicate_device_id_raises_domain_error(service: DeviceService) -> None:
	service.register(make_device())

	with pytest.raises(DeviceAlreadyExistsError, match="already exists"):
		service.register(make_device())


def test_missing_device_get_and_status_update_raise_domain_error(
	service: DeviceService,
) -> None:
	with pytest.raises(DeviceNotFoundError, match="was not found"):
		service.get("MISSING-01")

	with pytest.raises(DeviceNotFoundError, match="was not found"):
		service.update_status("MISSING-01", DeviceStatus.OFFLINE)


def test_initial_offline_registration_does_not_create_alert(
	service: DeviceService,
) -> None:
	service.register(make_device(status=DeviceStatus.OFFLINE))

	assert service.list_alerts() == []


def test_online_to_offline_transition_creates_one_utc_alert(
	service: DeviceService,
) -> None:
	service.register(make_device())

	updated = service.update_status("RTR-101", DeviceStatus.OFFLINE)
	alerts = service.list_alerts()

	assert updated.status == DeviceStatus.OFFLINE
	assert len(alerts) == 1
	assert alerts[0].device_id == "RTR-101"
	assert "went offline" in alerts[0].message
	assert alerts[0].timestamp.tzinfo is not None


def test_repeated_offline_update_does_not_create_another_alert(
	service: DeviceService,
) -> None:
	service.register(make_device())
	service.update_status("RTR-101", DeviceStatus.OFFLINE)
	service.update_status("RTR-101", DeviceStatus.OFFLINE)

	assert len(service.list_alerts()) == 1


def test_ipv4_field_rejects_ipv6_address() -> None:
	with pytest.raises(ValidationError):
		make_device(ip_address="2001:db8::1")
