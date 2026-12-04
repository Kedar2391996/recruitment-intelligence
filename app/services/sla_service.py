
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from app.services.business_hours_service import (
    BusinessHoursService,
    HoldPeriod
)


class SLAStatus(StrEnum):

    ON_TRACK = "ON_TRACK"
    AT_RISK = "AT_RISK"
    BREACHED = "BREACHED"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


@dataclass(frozen=True)
class SLAPolicyConfig:

    client_id: int
    stage_code: str
    policy_name: str
    sla_minutes: int
    warning_minutes: int
    responsible_party: str
    pause_on_hold: bool = True


@dataclass(frozen=True)
class SLAActivity:

    requisition_id: int
    client_id: int
    stage_code: str
    entity_type: str
    entity_id: int
    started_at: datetime

    completed_at: datetime | None = None
    cancelled_at: datetime | None = None

    responsible_party: str | None = None
    responsible_user_id: int | None = None
    responsible_supplier_id: int | None = None


@dataclass(frozen=True)
class SLAEvaluation:

    requisition_id: int
    client_id: int
    stage_code: str
    entity_type: str
    entity_id: int

    responsible_party: str
    responsible_user_id: int | None
    responsible_supplier_id: int | None

    started_at: datetime
    evaluated_at: datetime
    completed_at: datetime | None
    cancelled_at: datetime | None
    deadline: datetime | None

    sla_minutes: int
    warning_minutes: int
    elapsed_minutes: float
    remaining_minutes: float
    overdue_minutes: float
    utilization_percentage: float

    sla_status: SLAStatus
    is_breached: bool
    is_paused: bool
    requires_attention: bool


class SLAService:

    VALID_PARTIES = {
        "MSP_MANAGER",
        "MSP_RECRUITER",
        "SUPPLIER",
        "HIRING_MANAGER"
    }

    def __init__(
        self,
        business_hours_service: BusinessHoursService
    ):

        self.business_hours = business_hours_service

    @staticmethod
    def _validate_datetime(
        value: datetime,
        field_name: str
    ) -> None:

        if value.tzinfo is None or value.utcoffset() is None:

            raise ValueError(
                f"{field_name} must be timezone-aware."
            )

    def _validate_inputs(
        self,
        activity: SLAActivity,
        policy: SLAPolicyConfig,
        as_of: datetime
    ) -> None:

        if activity.client_id != policy.client_id:
            raise ValueError("Activity and policy client mismatch.")

        if activity.client_id != self.business_hours.calendar.client_id:
            raise ValueError("Activity and calendar client mismatch.")

        if activity.stage_code != policy.stage_code:
            raise ValueError("Activity and policy stage mismatch.")

        if policy.sla_minutes <= 0:
            raise ValueError("SLA duration must be positive.")

        if not 0 < policy.warning_minutes < policy.sla_minutes:
            raise ValueError("Invalid SLA warning threshold.")

        self._validate_datetime(
            activity.started_at,
            "started_at"
        )

        self._validate_datetime(
            as_of,
            "as_of"
        )

        if activity.started_at > as_of:
            raise ValueError(
                "Activity has not started at evaluation time."
            )

        if (
            activity.completed_at is not None
            and activity.cancelled_at is not None
        ):
            raise ValueError(
                "Activity cannot be both completed and cancelled."
            )

        for field_name, timestamp in (
            ("completed_at", activity.completed_at),
            ("cancelled_at", activity.cancelled_at)
        ):

            if timestamp is None:
                continue

            self._validate_datetime(
                timestamp,
                field_name
            )

            if timestamp < activity.started_at:
                raise ValueError(
                    f"{field_name} precedes activity start."
                )

    def _resolve_responsible_party(
        self,
        activity: SLAActivity,
        policy: SLAPolicyConfig
    ) -> str:

        if policy.responsible_party == "DYNAMIC":

            if activity.responsible_party not in {
                "SUPPLIER",
                "HIRING_MANAGER"
            }:
                raise ValueError(
                    "Dynamic SLA requires supplier or "
                    "hiring manager responsibility."
                )

            return activity.responsible_party

        if policy.responsible_party not in self.VALID_PARTIES:
            raise ValueError("Invalid SLA responsible party.")

        if (
            activity.responsible_party is not None
            and activity.responsible_party
            != policy.responsible_party
        ):
            raise ValueError(
                "Activity and policy responsibility mismatch."
            )

        return policy.responsible_party


    def _holds_as_of(
        self,
        hold_periods: tuple[HoldPeriod, ...],
        as_of: datetime
    ) -> tuple[HoldPeriod, ...]:

        effective_holds = []

        for hold in hold_periods:

            self._validate_datetime(
                hold.start_at,
                "hold.start_at"
            )

            if hold.end_at is not None:

                self._validate_datetime(
                    hold.end_at,
                    "hold.end_at"
                )

                if hold.end_at < hold.start_at:
                    raise ValueError("Invalid hold period.")

            if hold.start_at > as_of:
                continue

            end_at = hold.end_at

            if end_at is not None and end_at > as_of:
                end_at = None

            effective_holds.append(
                HoldPeriod(
                    start_at=hold.start_at,
                    end_at=end_at
                )
            )

        return tuple(effective_holds)

    @staticmethod
    def _is_currently_paused(
        hold_periods: tuple[HoldPeriod, ...],
        as_of: datetime
    ) -> bool:

        return any(
            hold.start_at <= as_of
            and (
                hold.end_at is None
                or as_of < hold.end_at
            )
            for hold in hold_periods
        )


    def evaluate(
        self,
        activity: SLAActivity,
        policy: SLAPolicyConfig,
        as_of: datetime,
        hold_periods: tuple[HoldPeriod, ...] = ()
    ) -> SLAEvaluation:

        self._validate_inputs(
            activity,
            policy,
            as_of
        )

        responsible_party = self._resolve_responsible_party(
            activity,
            policy
        )

        completed_at = (
            activity.completed_at
            if activity.completed_at is not None
            and activity.completed_at <= as_of
            else None
        )

        cancelled_at = (
            activity.cancelled_at
            if activity.cancelled_at is not None
            and activity.cancelled_at <= as_of
            else None
        )

        effective_end = (
            completed_at
            or cancelled_at
            or as_of
        )

        effective_holds = (
            self._holds_as_of(
                hold_periods,
                effective_end
            )
            if policy.pause_on_hold
            else ()
        )

        elapsed_minutes = (
            self.business_hours.calculate_business_minutes(
                activity.started_at,
                effective_end,
                effective_holds
            )
        )

        deadline = self.business_hours.calculate_deadline(
            activity.started_at,
            policy.sla_minutes,
            effective_holds
        )

        remaining_minutes = max(
            policy.sla_minutes - elapsed_minutes,
            0.0
        )

        overdue_minutes = max(
            elapsed_minutes - policy.sla_minutes,
            0.0
        )

        utilization_percentage = (
            elapsed_minutes / policy.sla_minutes
        ) * 100

        is_terminal = (
            completed_at is not None
            or cancelled_at is not None
        )

        is_paused = (
            not is_terminal
            and self._is_currently_paused(
                effective_holds,
                as_of
            )
        )

        # A completion exactly at the deadline is on time.
        if completed_at is not None:

            is_breached = (
                deadline is not None
                and completed_at > deadline
            )

        else:

            is_breached = (
                deadline is not None
                and effective_end >= deadline
            )

        if cancelled_at is not None:

            status = SLAStatus.CANCELLED

        elif completed_at is not None:

            status = SLAStatus.COMPLETED

        elif is_paused:

            status = SLAStatus.PAUSED

        elif is_breached:

            status = SLAStatus.BREACHED

        elif remaining_minutes <= policy.warning_minutes:

            status = SLAStatus.AT_RISK

        else:

            status = SLAStatus.ON_TRACK

        requires_attention = status in {
            SLAStatus.AT_RISK,
            SLAStatus.BREACHED
        }

        return SLAEvaluation(

            requisition_id=activity.requisition_id,
            client_id=activity.client_id,
            stage_code=activity.stage_code,
            entity_type=activity.entity_type,
            entity_id=activity.entity_id,

            responsible_party=responsible_party,
            responsible_user_id=activity.responsible_user_id,
            responsible_supplier_id=(
                activity.responsible_supplier_id
            ),

            started_at=activity.started_at,
            evaluated_at=as_of,
            completed_at=completed_at,
            cancelled_at=cancelled_at,
            deadline=deadline,

            sla_minutes=policy.sla_minutes,
            warning_minutes=policy.warning_minutes,

            elapsed_minutes=elapsed_minutes,
            remaining_minutes=remaining_minutes,
            overdue_minutes=overdue_minutes,

            utilization_percentage=utilization_percentage,

            sla_status=status,
            is_breached=is_breached,
            is_paused=is_paused,
            requires_attention=requires_attention
        )
