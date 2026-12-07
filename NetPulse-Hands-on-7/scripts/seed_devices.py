from dataclasses import dataclass
from pathlib import Path
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.database import Base, SessionLocal, engine
from app.db.models import DeviceRow
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService


@dataclass(frozen=True)
class DemoDevice:
    name: str
    device_type: str
    ip_address: str
    status: str


DEMO_DEVICES = (
    DemoDevice("Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    DemoDevice("Branch-Router-02", "router", "192.168.60.12", "offline"),
    DemoDevice("Office-Router-03", "router", "192.168.60.13", "online"),
    DemoDevice("Edge-Router-04", "router", "192.168.60.14", "online"),
    DemoDevice("Lab-Router-05", "router", "192.168.60.15", "offline"),
    DemoDevice("Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    DemoDevice("Floor-Switch-02", "switch", "10.20.60.22", "online"),
    DemoDevice("Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    DemoDevice("Lab-Switch-04", "switch", "10.20.60.24", "online"),
    DemoDevice("Access-Switch-05", "switch", "10.20.60.25", "online"),
    DemoDevice("App-Server-01", "server", "172.16.60.31", "online"),
    DemoDevice("Database-Server-02", "server", "172.16.60.32", "online"),
    DemoDevice("Backup-Server-03", "server", "172.16.60.33", "offline"),
    DemoDevice("File-Server-04", "server", "172.16.60.34", "online"),
    DemoDevice("Monitoring-Server-05", "server", "172.16.60.35", "online"),
)


def seed_devices(session: Session) -> tuple[int, int]:
    existing_rows = session.execute(select(DeviceRow)).scalars().all()
    existing_names = {row.name for row in existing_rows}
    existing_addresses = {row.ip_address for row in existing_rows}
    existing_ids = {row.device_id for row in existing_rows}
    service = DeviceService(SQLAlchemyDeviceRepository(session))
    inserted = 0
    skipped = 0

    for demo in DEMO_DEVICES:
        if (
            demo.name in existing_names
            or demo.ip_address in existing_addresses
            or demo.name in existing_ids
        ):
            skipped += 1
            continue

        service.register(
            DeviceCreate(
                device_id=demo.name,
                name=demo.name,
                device_type=demo.device_type,  # type: ignore[arg-type]
                ip_address=demo.ip_address,
                status=demo.status,  # type: ignore[arg-type]
            )
        )
        session.flush()
        existing_names.add(demo.name)
        existing_addresses.add(demo.ip_address)
        existing_ids.add(demo.name)
        inserted += 1

    return inserted, skipped


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        try:
            inserted, skipped = seed_devices(session)
            session.commit()
        except Exception:
            session.rollback()
            raise

    print(f"Inserted: {inserted}; skipped: {skipped}")


if __name__ == "__main__":
    main()
