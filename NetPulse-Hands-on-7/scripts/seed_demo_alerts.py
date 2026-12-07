import argparse
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.database import Base, SessionLocal, engine
from app.db.models import AlertRow, DeviceRow

DEMO_MARKER = "[NETPULSE-HANDS-ON-7-DEMO]"
DEMO_MESSAGES = (
    f"{DEMO_MARKER} connectivity alert sample one",
    f"{DEMO_MARKER} connectivity alert sample two",
)


def seed_demo_alerts(session: Session) -> tuple[int, list[int]]:
    existing_demo = session.scalars(
        select(AlertRow)
        .where(AlertRow.message.like(f"{DEMO_MARKER}%"))
        .order_by(AlertRow.id)
    ).all()
    if existing_demo:
        device_id = existing_demo[0].device_id
        if session.get(DeviceRow, device_id) is None:
            raise RuntimeError(
                f"Demo alert device '{device_id}' no longer exists; no alerts were added"
            )
    else:
        device_id = session.scalar(
            select(DeviceRow.device_id).order_by(DeviceRow.device_id).limit(1)
        )
        if device_id is None:
            raise RuntimeError("Add at least one device before seeding demo alerts")

    existing_messages = set(
        session.scalars(
            select(AlertRow.message).where(AlertRow.message.in_(DEMO_MESSAGES))
        ).all()
    )
    missing_messages = [
        message for message in DEMO_MESSAGES if message not in existing_messages
    ]
    timestamp = datetime.now(timezone.utc).replace(microsecond=0)
    for index, message in enumerate(missing_messages):
        session.add(
            AlertRow(
                device_id=device_id,
                message=message,
                timestamp=timestamp + timedelta(seconds=index),
            )
        )
    session.flush()

    alert_ids = session.scalars(
        select(AlertRow.id)
        .where(AlertRow.message.in_(DEMO_MESSAGES))
        .order_by(AlertRow.id)
    ).all()
    return len(missing_messages), [int(alert_id) for alert_id in alert_ids]


def cleanup_demo_alerts(session: Session) -> int:
    result = session.execute(
        delete(AlertRow).where(AlertRow.message.like(f"{DEMO_MARKER}%"))
    )
    return int(result.rowcount or 0)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed or remove marked NetPulse demo alerts")
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="delete only alerts whose messages start with the Hands-on 7 demo marker",
    )
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        if args.cleanup:
            deleted = cleanup_demo_alerts(session)
            session.commit()
            print(f"Deleted {deleted} marked demo alerts.")
        else:
            added, alert_ids = seed_demo_alerts(session)
            session.commit()
            print(f"Added {added} demo alerts; demo alert IDs: {alert_ids}")


if __name__ == "__main__":
    main()