from typing import Optional, Protocol

from app.models import AlertResponse, DeviceResponse, DeviceStatus, DeviceType


class DeviceRepository(Protocol):
    def add_device(self, device: DeviceResponse) -> DeviceResponse: ...

    def list_devices(
        self,
        *,
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[DeviceResponse]: ...

    def get_device(self, device_id: str) -> Optional[DeviceResponse]: ...

    def update_status(
        self, device_id: str, status: DeviceStatus
    ) -> Optional[DeviceResponse]: ...

    def save_alert(self, alert: AlertResponse) -> AlertResponse: ...

    def list_alerts(self) -> list[AlertResponse]: ...
