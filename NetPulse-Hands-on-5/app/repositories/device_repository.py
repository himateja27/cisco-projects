from typing import Optional

from app.models import AlertResponse, DeviceResponse, DeviceStatus, DeviceType


class InMemoryDeviceRepository:
    def __init__(self) -> None:
        self._devices: dict[str, DeviceResponse] = {}
        self._alerts: list[AlertResponse] = []

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        stored_device = device.model_copy(deep=True)
        self._devices[stored_device.device_id] = stored_device
        return stored_device.model_copy(deep=True)

    def list_devices(
        self,
        *,
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[DeviceResponse]:
        devices = sorted(self._devices.values(), key=lambda device: device.device_id)
        if status is not None:
            devices = [device for device in devices if device.status == status]
        if device_type is not None:
            devices = [device for device in devices if device.device_type == device_type]
        if search:
            search_term = search.casefold()
            devices = [
                device
                for device in devices
                if search_term
                in " ".join(
                    (device.device_id, device.name, device.ip_address)
                ).casefold()
            ]
        paginated = devices[offset:] if limit is None else devices[offset : offset + limit]
        return [device.model_copy(deep=True) for device in paginated]

    def get_device(self, device_id: str) -> Optional[DeviceResponse]:
        device = self._devices.get(device_id)
        return device.model_copy(deep=True) if device else None

    def update_status(
        self, device_id: str, status: DeviceStatus
    ) -> Optional[DeviceResponse]:
        device = self._devices.get(device_id)
        if device is None:
            return None

        updated_device = device.model_copy(update={"status": status}, deep=True)
        self._devices[device_id] = updated_device
        return updated_device.model_copy(deep=True)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        stored_alert = alert.model_copy(deep=True)
        self._alerts.append(stored_alert)
        return stored_alert.model_copy(deep=True)

    def list_alerts(self) -> list[AlertResponse]:
        return [alert.model_copy(deep=True) for alert in self._alerts]
