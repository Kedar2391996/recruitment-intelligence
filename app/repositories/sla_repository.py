
from datetime import datetime
from app.database.models import SLAPolicy

from app.services.sla_service import SLAPolicyConfig

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import (
    Client,
    ClientWorkingHours,
    ClientHoliday,
    RequisitionStatusHistory
)

from app.services.business_hours_service import (
    ClientCalendar,
    WorkingDay,
    HoldPeriod
)


class SLARepository:

    def __init__(self, session: Session):

        self.session = session

    def get_client_calendar(
        self,
        client_id: int
    ) -> ClientCalendar:

        client = self.session.scalar(
            select(Client).where(
                Client.client_id == client_id,
                Client.is_active.is_(True)
            )
        )

        if client is None:
            raise ValueError(
                f"Active client not found: {client_id}"
            )

        working_hours = self.session.scalars(
            select(ClientWorkingHours).where(
                ClientWorkingHours.client_id == client_id
            )
        ).all()

        holidays = self.session.scalars(
            select(ClientHoliday.holiday_date).where(
                ClientHoliday.client_id == client_id,
                ClientHoliday.is_active.is_(True)
            )
        ).all()

        working_days = {
            row.day_of_week: WorkingDay(
                day_of_week=row.day_of_week,
                is_working_day=row.is_working_day,
                start_time=row.start_time,
                end_time=row.end_time
            )
            for row in working_hours
        }

        return ClientCalendar(
            client_id=client_id,
            timezone=client.timezone,
            working_days=working_days,
            holidays=frozenset(holidays)
        )

    def get_hold_periods(
        self,
        requisition_id: int,
        as_of: datetime
    ) -> tuple[HoldPeriod, ...]:

        if as_of.tzinfo is None or as_of.utcoffset() is None:
            raise ValueError("Timezone-aware as_of is required.")

        history = self.session.scalars(
            select(RequisitionStatusHistory)
            .where(
                RequisitionStatusHistory.requisition_id
                == requisition_id,

                RequisitionStatusHistory.changed_at
                <= as_of
            )
            .order_by(
                RequisitionStatusHistory.changed_at,
                RequisitionStatusHistory
                .requisition_status_history_id
            )
        ).all()

        hold_periods = []
        hold_start = None

        for record in history:

            if record.new_status == "ON_HOLD":

                if hold_start is not None:
                    raise ValueError(
                        "Duplicate ON_HOLD transition."
                    )

                hold_start = record.changed_at

            elif hold_start is not None:

                hold_periods.append(
                    HoldPeriod(
                        start_at=hold_start,
                        end_at=record.changed_at
                    )
                )

                hold_start = None

        if hold_start is not None:

            hold_periods.append(
                HoldPeriod(
                    start_at=hold_start,
                    end_at=None
                )
            )

        return tuple(hold_periods)


    def get_sla_policy(
        self,
        client_id: int,
        stage_code: str
    ) -> SLAPolicyConfig:

        policy = self.session.scalar(

            select(SLAPolicy).where(

                SLAPolicy.client_id == client_id,

                SLAPolicy.stage_code == stage_code,

                SLAPolicy.is_active.is_(True)
            )
        )

        if policy is None:

            raise ValueError(
                f"Active SLA policy not found. "
                f"Client: {client_id}, "
                f"Stage: {stage_code}"
            )

        return SLAPolicyConfig(

            client_id=policy.client_id,
            stage_code=policy.stage_code,
            policy_name=policy.policy_name,
            sla_minutes=policy.sla_minutes,
            warning_minutes=policy.warning_minutes,
            responsible_party=policy.responsible_party,
            pause_on_hold=policy.pause_on_hold
        )
