from datetime import timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import AlertResponse, DeviceResponse, DeviceStatus


class SQLAlchemyDeviceRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    @staticmethod
    def _to_device(row: DeviceRow) -> DeviceResponse:
        return DeviceResponse.model_validate(
            {
                "device_id": row.device_id,
                "name": row.name,
                "device_type": row.device_type,
                "ip_address": row.ip_address,
                "status": row.status,
            }
        )

    @staticmethod
    def _to_alert(row: AlertRow) -> AlertResponse:
        timestamp = row.timestamp
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        return AlertResponse(
            device_id=row.device_id,
            message=row.message,
            timestamp=timestamp,
        )

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        row = DeviceRow(
            device_id=device.device_id,
            name=device.name,
            device_type=device.device_type,
            ip_address=device.ip_address,
            status=device.status,
        )
        self.session.add(row)
        return device.model_copy(deep=True)

    def list_devices(self) -> list[DeviceResponse]:
        rows = self.session.execute(select(DeviceRow)).scalars().all()
        return [self._to_device(row) for row in rows]

    def get_device(self, device_id: str) -> Optional[DeviceResponse]:
        row = self.session.get(DeviceRow, device_id)
        return self._to_device(row) if row is not None else None

    def update_status(
        self, device_id: str, status: DeviceStatus
    ) -> Optional[DeviceResponse]:
        row = self.session.get(DeviceRow, device_id)
        if row is None:
            return None

        row.status = status
        return self._to_device(row)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        self.session.add(
            AlertRow(
                device_id=alert.device_id,
                message=alert.message,
                timestamp=alert.timestamp,
            )
        )
        return alert.model_copy(deep=True)

    def list_alerts(self) -> list[AlertResponse]:
        rows = self.session.execute(select(AlertRow).order_by(AlertRow.id)).scalars().all()
        return [self._to_alert(row) for row in rows]
