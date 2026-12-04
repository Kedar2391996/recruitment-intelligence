
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.database.connection import SessionLocal
from app.database.models import Client, Requisition
from app.repositories.sla_repository import SLARepository
from app.services.business_hours_service import (
    BusinessHoursService
)


def main():

    ist = ZoneInfo("Asia/Kolkata")

    with SessionLocal() as session:

        repository = SLARepository(session)

        clients = session.scalars(
            select(Client).where(
                Client.is_active.is_(True)
            ).order_by(Client.client_code)
        ).all()

        start_at = datetime(
            2026, 11, 20, 15, 0,
            tzinfo=ist
        )

        end_at = datetime(
            2026, 11, 23, 14, 0,
            tzinfo=ist
        )

        for client in clients:

            calendar = repository.get_client_calendar(
                client.client_id
            )

            service = BusinessHoursService(calendar)

            elapsed = service.calculate_business_minutes(
                start_at,
                end_at
            )

            deadline = service.calculate_deadline(
                start_at,
                480
            )

            print("-" * 60)
            print("Client:", client.client_code)
            print("Timezone:", calendar.timezone)
            print("Start:", start_at)
            print("End:", end_at)
            print("Elapsed business minutes:", elapsed)
            print("Elapsed business hours:", elapsed / 60)
            print("8-hour SLA deadline:", deadline)

        print("\nREQUISITION HOLD PERIODS")

        requisitions = session.scalars(
            select(Requisition).where(
                Requisition.requisition_code.in_(
                    ["REQ0006", "REQ0008"]
                )
            )
        ).all()

        as_of = datetime.now(ist)

        for requisition in requisitions:

            holds = repository.get_hold_periods(
                requisition.requisition_id,
                as_of
            )

            print("-" * 60)
            print("Requisition:", requisition.requisition_code)
            print("Status:", requisition.requisition_status)
            print("Hold periods:", len(holds))

            for hold in holds:

                print(
                    hold.start_at,
                    "->",
                    hold.end_at or "STILL ON HOLD"
                )


if __name__ == "__main__":
    main()
