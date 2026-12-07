from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import DeviceRow
from scripts.seed_devices import DEMO_DEVICES, seed_devices


def test_seed_devices_is_idempotent_and_preserves_unrelated_rows(
    tmp_path: Path,
) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'seed-test.db'}")
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    Base.metadata.create_all(engine)

    try:
        with session_factory() as session:
            unrelated = DeviceRow(
                device_id="LAB-EXISTING",
                name="Existing Lab Device",
                device_type="server",
                ip_address="10.99.0.1",
                status="online",
            )
            session.add(unrelated)
            session.commit()

            assert seed_devices(session) == (15, 0)
            session.commit()

        with session_factory() as session:
            assert seed_devices(session) == (0, 15)
            session.commit()

            rows = session.execute(
                select(DeviceRow).order_by(DeviceRow.device_id)
            ).scalars().all()
            assert len(rows) == 16
            preserved = session.get(DeviceRow, "LAB-EXISTING")
            assert preserved is not None
            assert preserved.name == "Existing Lab Device"
            assert preserved.ip_address == "10.99.0.1"

            seeded_rows = {row.ip_address: row for row in rows if row.device_id != "LAB-EXISTING"}
            assert set(seeded_rows) == {device.ip_address for device in DEMO_DEVICES}
            for demo in DEMO_DEVICES:
                row = seeded_rows[demo.ip_address]
                assert row.device_id == demo.name
                assert row.name == demo.name
                assert row.device_type == demo.device_type
                assert row.status == demo.status
    finally:
        engine.dispose()
