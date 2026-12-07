from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import DeviceRow
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService


def main() -> None:
    with TemporaryDirectory() as temporary_directory:
        database_path = Path(temporary_directory) / "crud-demo.db"
        engine = create_engine(f"sqlite:///{database_path}")
        Base.metadata.create_all(engine)
        session_factory = sessionmaker(bind=engine, expire_on_commit=False)

        with session_factory() as session:
            service = DeviceService(SQLAlchemyDeviceRepository(session))
            created = service.register(
                DeviceCreate(
                    device_id="DEMO-101",
                    name="Demo Router",
                    device_type="router",
                    ip_address="192.168.50.1",
                )
            )
            session.commit()
            print("Create:", created.model_dump())

        with session_factory() as session:
            service = DeviceService(SQLAlchemyDeviceRepository(session))
            read_device = service.get("DEMO-101")
            print("Read:", read_device.model_dump())

            updated = service.update_status("DEMO-101", "offline")
            session.commit()
            print("Update:", updated.model_dump())

        with session_factory() as session:
            row = session.get(DeviceRow, "DEMO-101")
            session.delete(row)
            session.commit()
            print("Delete: True" if session.get(DeviceRow, "DEMO-101") is None else "Delete: False")

        engine.dispose()


if __name__ == "__main__":
    main()
