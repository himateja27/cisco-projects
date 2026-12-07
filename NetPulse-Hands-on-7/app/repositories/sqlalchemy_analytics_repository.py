from datetime import timezone

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow


class SQLAlchemyAnalyticsRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    @staticmethod
    def _latest_alert_timestamp(timestamp):
        if timestamp.tzinfo is None:
            return timestamp.replace(tzinfo=timezone.utc)
        return timestamp

    def get_device_analytics(self) -> dict[str, object]:
        totals = self.session.execute(
            select(
                func.count(DeviceRow.device_id),
                func.coalesce(
                    func.sum(case((DeviceRow.status == "online", 1), else_=0)), 0
                ),
                func.coalesce(
                    func.sum(case((DeviceRow.status == "offline", 1), else_=0)), 0
                ),
            )
        ).one()

        grouped_rows = self.session.execute(
            select(
                DeviceRow.device_type,
                DeviceRow.status,
                func.count(DeviceRow.device_id).label("device_count"),
            )
            .where(
                and_(
                    DeviceRow.device_type.in_(("router", "switch", "server")),
                    or_(
                        DeviceRow.status == "online",
                        DeviceRow.status == "offline",
                    ),
                )
            )
            .group_by(DeviceRow.device_type, DeviceRow.status)
            .order_by(DeviceRow.device_type, DeviceRow.status)
        ).all()

        per_device_rows = self.session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                DeviceRow.device_type,
                func.count(AlertRow.id).label("alert_count"),
            )
            .select_from(DeviceRow)
            .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name, DeviceRow.device_type)
            .order_by(DeviceRow.device_id)
        ).all()

        repeated_rows = self.session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                DeviceRow.device_type,
                func.count(AlertRow.id).label("alert_count"),
            )
            .join(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name, DeviceRow.device_type)
            .having(func.count(AlertRow.id) > 1)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.device_id)
        ).all()

        latest_alert_ids = (
            select(AlertRow.id.label("alert_id"))
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
            .limit(5)
            .subquery()
        )
        latest_rows = self.session.execute(
            select(
                AlertRow.id,
                AlertRow.device_id,
                DeviceRow.name,
                AlertRow.message,
                AlertRow.timestamp,
            )
            .join(latest_alert_ids, latest_alert_ids.c.alert_id == AlertRow.id)
            .outerjoin(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
        ).all()

        return {
            "total_devices": int(totals[0]),
            "online_devices": int(totals[1]),
            "offline_devices": int(totals[2]),
            "device_counts_by_type_and_status": [
                {
                    "device_type": row.device_type,
                    "status": row.status,
                    "count": int(row.device_count),
                }
                for row in grouped_rows
            ],
            "total_alerts": int(self.session.scalar(select(func.count(AlertRow.id))) or 0),
            "alert_counts_per_device": [
                {
                    "device_id": row.device_id,
                    "name": row.name,
                    "device_type": row.device_type,
                    "alert_count": int(row.alert_count),
                }
                for row in per_device_rows
            ],
            "repeated_alert_devices": [
                {
                    "device_id": row.device_id,
                    "name": row.name,
                    "device_type": row.device_type,
                    "alert_count": int(row.alert_count),
                }
                for row in repeated_rows
            ],
            "latest_alerts": [
                {
                    "alert_id": row.id,
                    "device_id": row.device_id,
                    "device_name": row.name,
                    "message": row.message,
                    "timestamp": self._latest_alert_timestamp(row.timestamp),
                }
                for row in latest_rows
            ],
        }