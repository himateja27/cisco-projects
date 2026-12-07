from __future__ import annotations

import structlog

from app.events import create_offline_alert
from app.logging_config import safe_device_id
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceType,
)
from app.repositories.contracts import DeviceRepository

logger = structlog.get_logger("netpulse.service")
DEFAULT_PAGE_SIZE = 50


class DeviceAlreadyExistsError(Exception):
    def __init__(self, device_id: str) -> None:
        self.device_id = device_id
        super().__init__(f"Device '{device_id}' already exists")


class DeviceNotFoundError(Exception):
    def __init__(self, device_id: str) -> None:
        self.device_id = device_id
        super().__init__(f"Device '{device_id}' was not found")


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self.repository = repository

    def register(self, device: DeviceCreate) -> DeviceResponse:
        safe_id = safe_device_id(device.device_id)
        logger.info("device_registration_requested", device_id=safe_id)
        if self.repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(device.device_id)

        registered = self.repository.add_device(
            DeviceResponse.model_validate(device.model_dump())
        )
        logger.info("device_registration_completed", device_id=safe_id)
        return registered

    def list(
        self,
        *,
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[DeviceResponse]:
        effective_limit = DEFAULT_PAGE_SIZE if limit is None and offset is not None else limit
        return self.repository.list_devices(
            status=status,
            device_type=device_type,
            search=search,
            limit=effective_limit,
            offset=offset or 0,
        )

    def list_alerts(self) -> list[AlertResponse]:
        return self.repository.list_alerts()

    def get(self, device_id: str) -> DeviceResponse:
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        existing_device = self.get(device_id)
        updated_device = self.repository.update_status(device_id, status)
        if updated_device is None:
            raise DeviceNotFoundError(device_id)

        if existing_device.status != status:
            logger.info(
                "device_status_changed",
                device_id=safe_device_id(device_id),
                previous_status=existing_device.status,
                new_status=status,
            )
        if existing_device.status == "online" and status == "offline":
            create_offline_alert(self.repository, device_id)
        return updated_device

    def get_device_summary(self) -> dict[str, object]:
        devices = self.repository.list_devices()
        return {
            "total_devices": len(devices),
            "online_count": sum(device.status == "online" for device in devices),
            "offline_count": sum(device.status == "offline" for device in devices),
            "device_types": sorted({device.device_type for device in devices}),
        }
