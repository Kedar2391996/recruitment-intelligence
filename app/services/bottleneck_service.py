
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from app.services.sla_service import (
    SLAService,
    SLAStatus,
    SLAEvaluation
)

from app.services.business_hours_service import (
    BusinessHoursService
)

from app.repositories.sla_repository import SLARepository

from app.repositories.recruitment_repository import (
    RecruitmentRepository
)


class Severity(StrEnum):

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


STAGE_BOTTLENECK_MAP = {

    "REQUISITION_ASSIGNMENT":
        "REQUISITION_ASSIGNMENT_DELAY",

    "REQUISITION_BROADCAST":
        "REQUISITION_BROADCAST_DELAY",

    "SUPPLIER_ACKNOWLEDGEMENT":
        "SUPPLIER_ACKNOWLEDGEMENT_DELAY",

    "CANDIDATE_SUBMISSION":
        "CANDIDATE_SUBMISSION_DELAY",

    "MSP_SCREENING":
        "MSP_SCREENING_BACKLOG",

    "HM_REVIEW":
        "HM_REVIEW_BACKLOG",

    "INTERVIEW_INITIATION":
        "INTERVIEW_INITIATION_DELAY",

    "INTERVIEW_CONFIRMATION":
        "INTERVIEW_CONFIRMATION_DELAY",

    "INTERVIEW_FEEDBACK":
        "INTERVIEW_FEEDBACK_DELAY"
}


@dataclass
class Bottleneck:

    bottleneck_key: str

    client_id: int

    requisition_id: int

    requisition_code: str

    bottleneck_type: str

    severity: Severity

    monitoring_type: str

    responsible_party: str

    detected_at: datetime

    description: str

    responsible_user_id: int | None = None

    responsible_supplier_id: int | None = None

    affected_count: int = 0

    breached_count: int = 0

    at_risk_count: int = 0

    max_overdue_minutes: float = 0.0

    max_utilization_percentage: float = 0.0

    evidence: list[dict] = field(
        default_factory=list
    )

class BottleneckService:

    def __init__(
        self,
        recruitment_repository: RecruitmentRepository,
        sla_repository: SLARepository
    ):

        self.recruitment_repository = (
            recruitment_repository
        )

        self.sla_repository = sla_repository

    @staticmethod
    def classify_severity(
        evaluations: list[SLAEvaluation]
    ) -> Severity:

        breached = [

            result

            for result in evaluations

            if result.sla_status == SLAStatus.BREACHED
        ]

        if breached:

            if any(

                result.utilization_percentage >= 200

                for result in breached
            ):

                return Severity.CRITICAL

            return Severity.HIGH

        return Severity.MEDIUM

    @staticmethod
    def group_evaluations(
        evaluations: list[SLAEvaluation]
    ):

        groups = defaultdict(list)

        for result in evaluations:

            if not result.requires_attention:
                continue

            key = (

                result.client_id,

                result.requisition_id,

                result.stage_code,

                result.responsible_party,

                result.responsible_user_id,

                result.responsible_supplier_id
            )

            groups[key].append(result)

        return groups

    def build_sla_bottlenecks(
        self,
        requisition,
        evaluations,
        as_of
    ):

        bottlenecks = []

        groups = self.group_evaluations(
            evaluations
        )

        for key, results in groups.items():

            first = results[0]

            breached_count = sum(

                result.sla_status == SLAStatus.BREACHED

                for result in results
            )

            at_risk_count = sum(

                result.sla_status == SLAStatus.AT_RISK

                for result in results
            )

            bottleneck_type = STAGE_BOTTLENECK_MAP[
                first.stage_code
            ]

            bottleneck_key = ":".join(

                str(value)
                if value is not None
                else "-"

                for value in key
            )

            evidence = [

                {
                    "entity_type": result.entity_type,

                    "entity_id": result.entity_id,

                    "stage_code": result.stage_code,

                    "started_at": (
                        result.started_at.isoformat()
                    ),

                    "deadline": (
                        result.deadline.isoformat()
                        if result.deadline
                        else None
                    ),

                    "sla_minutes": result.sla_minutes,

                    "elapsed_minutes": round(
                        result.elapsed_minutes, 2
                    ),

                    "remaining_minutes": round(
                        result.remaining_minutes, 2
                    ),

                    "overdue_minutes": round(
                        result.overdue_minutes, 2
                    ),

                    "utilization_percentage": round(
                        result.utilization_percentage, 2
                    ),

                    "sla_status": result.sla_status.value
                }

                for result in results
            ]

            bottlenecks.append(

                Bottleneck(

                    bottleneck_key=bottleneck_key,

                    client_id=first.client_id,

                    requisition_id=first.requisition_id,

                    requisition_code=(
                        requisition.requisition_code
                    ),

                    bottleneck_type=bottleneck_type,

                    severity=self.classify_severity(
                        results
                    ),

                    monitoring_type=(
                        "REACTIVE"
                        if breached_count
                        else "PROACTIVE"
                    ),

                    responsible_party=(
                        first.responsible_party
                    ),

                    responsible_user_id=(
                        first.responsible_user_id
                    ),

                    responsible_supplier_id=(
                        first.responsible_supplier_id
                    ),

                    detected_at=as_of,

                    description=(
                        f"{first.stage_code}: "
                        f"{breached_count} breached and "
                        f"{at_risk_count} at-risk activities."
                    ),

                    affected_count=len(results),

                    breached_count=breached_count,

                    at_risk_count=at_risk_count,

                    max_overdue_minutes=max(
                        result.overdue_minutes
                        for result in results
                    ),

                    max_utilization_percentage=max(
                        result.utilization_percentage
                        for result in results
                    ),

                    evidence=evidence
                )
            )

        return bottlenecks

    @staticmethod
    def _operational_bottleneck(
        requisition,
        bottleneck_type,
        severity,
        responsible_party,
        description,
        evidence,
        as_of,
        responsible_user_id=None,
        responsible_supplier_id=None,
        key_suffix="-",
        affected_count=1
    ):

        key = (
            f"{requisition.client_id}:"
            f"{requisition.requisition_id}:"
            f"{bottleneck_type}:"
            f"{key_suffix}"
        )

        return Bottleneck(

            bottleneck_key=key,

            client_id=requisition.client_id,

            requisition_id=requisition.requisition_id,

            requisition_code=(
                requisition.requisition_code
            ),

            bottleneck_type=bottleneck_type,

            severity=severity,

            monitoring_type="REACTIVE",

            responsible_party=responsible_party,

            responsible_user_id=responsible_user_id,

            responsible_supplier_id=(
                responsible_supplier_id
            ),

            detected_at=as_of,

            description=description,

            affected_count=affected_count,

            evidence=evidence
        )

    def detect_broadcast_failures(
        self,
        requisition,
        as_of
    ):

        bottlenecks = []

        broadcasts = (
            self.recruitment_repository
            .get_supplier_broadcasts(
                requisition.requisition_id
            )
        )

        for broadcast, association in broadcasts:

            if broadcast.broadcast_status != "FAILED":
                continue

            bottlenecks.append(

                self._operational_bottleneck(

                    requisition=requisition,

                    bottleneck_type=(
                        "BROADCAST_DELIVERY_FAILURE"
                    ),

                    severity=Severity.HIGH,

                    responsible_party="MSP_RECRUITER",

                    responsible_user_id=(
                        requisition.msp_recruiter_id
                    ),

                    description=(
                        "Requisition delivery to supplier "
                        "has failed."
                    ),

                    key_suffix=(
                        broadcast.broadcast_supplier_id
                    ),

                    evidence=[{

                        "broadcast_supplier_id":
                            broadcast.broadcast_supplier_id,

                        "supplier_id":
                            association.supplier_id,

                        "delivery_attempts":
                            broadcast.delivery_attempts,

                        "last_delivery_error":
                            broadcast.last_delivery_error

                    }],

                    as_of=as_of
                )
            )

        return bottlenecks


    def detect_candidate_shortage(
        self,
        requisition,
        evaluations,
        as_of
    ):

        submission_breaches = [

            result

            for result in evaluations

            if (

                result.stage_code
                == "CANDIDATE_SUBMISSION"

                and result.sla_status
                == SLAStatus.BREACHED
            )
        ]

        if not submission_breaches:
            return []

        positions = (
            self.recruitment_repository
            .get_open_positions(
                requisition.requisition_id
            )
        )

        bids = (
            self.recruitment_repository
            .get_bids(
                requisition.requisition_id
            )
        )

        open_position_ids = {

            position.position_id

            for position in positions
        }

        suitable_statuses = {

            "HM_REVIEW_PENDING",

            "INTERVIEW_PENDING",

            "INTERVIEW_IN_PROGRESS",

            "SELECTED"
        }

        suitable_bids = [

            bid

            for bid in bids

            if (

                bid.position_id in open_position_ids

                and bid.bid_status in suitable_statuses

                and bid.submitted_at <= as_of
            )
        ]

        covered_position_ids = {

            bid.position_id

            for bid in suitable_bids
        }

        uncovered_position_ids = (

            open_position_ids - covered_position_ids
        )

        if not uncovered_position_ids:
            return []

        pending_screening = [

            bid

            for bid in bids

            if (

                bid.position_id in uncovered_position_ids

                and bid.bid_status == "SUBMITTED"

                and bid.submitted_at <= as_of
            )
        ]

        # Avoid treating an MSP screening backlog
        # as a confirmed supplier shortage.

        if pending_screening:
            return []

        return [

            self._operational_bottleneck(

                requisition=requisition,

                bottleneck_type=(
                    "INSUFFICIENT_SUITABLE_CANDIDATES"
                ),

                severity=Severity.HIGH,

                responsible_party="MSP_RECRUITER",

                responsible_user_id=(
                    requisition.msp_recruiter_id
                ),

                description=(
                    "Open positions lack suitable candidate "
                    "coverage after a supplier submission "
                    "SLA breach. Investigation required."
                ),

                affected_count=len(
                    uncovered_position_ids
                ),

                evidence=[{

                    "open_positions":
                        len(open_position_ids),

                    "suitable_candidates":
                        len(suitable_bids),

                    "covered_positions":
                        len(covered_position_ids),

                    "uncovered_position_ids":
                        sorted(uncovered_position_ids),

                    "submission_breach_count":
                        len(submission_breaches),

                    "breached_supplier_ids":
                        sorted({

                            result.responsible_supplier_id

                            for result in submission_breaches

                            if result.responsible_supplier_id
                            is not None
                        })

                }],

                as_of=as_of
            )
        ]

    def detect_frequent_rescheduling(
        self,
        requisition,
        as_of,
        threshold=3
    ):

        bottlenecks = []

        bids = self.recruitment_repository.get_bids(
            requisition.requisition_id
        )

        open_position_ids = {

            position.position_id

            for position in (
                self.recruitment_repository
                .get_open_positions(
                    requisition.requisition_id
                )
            )
        }

        for bid in bids:

            if bid.position_id not in open_position_ids:
                continue

            if bid.bid_status != "INTERVIEW_IN_PROGRESS":
                continue

            interviews = (
                self.recruitment_repository
                .get_interviews(bid.bid_id)
            )

            for interview in interviews:

                if interview.interview_status not in {

                    "PENDING_SUPPLIER_CONFIRMATION",

                    "PENDING_HM_CONFIRMATION",

                    "CONFIRMED"
                }:
                    continue

                history = (

                    self.recruitment_repository
                    .get_schedule_changes(
                        interview.interview_id,
                        as_of
                    )
                )

                changes = [

                    event

                    for event in history

                    if (

                        event.previous_start_at
                        != event.new_start_at

                        or event.previous_end_at
                        != event.new_end_at
                    )
                ]

                if len(changes) < threshold:
                    continue

                bottlenecks.append(

                    self._operational_bottleneck(

                        requisition=requisition,

                        bottleneck_type=(
                            "FREQUENT_INTERVIEW_RESCHEDULING"
                        ),

                        severity=Severity.MEDIUM,

                        responsible_party="MSP_RECRUITER",

                        responsible_user_id=(
                            requisition.msp_recruiter_id
                        ),

                        description=(
                            f"Interview has been rescheduled "
                            f"{len(changes)} times."
                        ),

                        key_suffix=interview.interview_id,

                        evidence=[{

                            "interview_id":
                                interview.interview_id,

                            "interview_code":
                                interview.interview_code,

                            "interview_round":
                                interview.interview_round,

                            "schedule_change_count":
                                len(changes),

                            "threshold": threshold,

                            "schedule_history": [

                                {

                                    "event_type":
                                        event.event_type,

                                    "changed_by":
                                        event.changed_by,

                                    "changed_at":
                                        event.changed_at.isoformat(),

                                    "reason":
                                        event.change_reason
                                }

                                for event in changes
                            ]

                        }],

                        as_of=as_of
                    )
                )

        return bottlenecks

    def detect(
        self,
        client_id: int,
        as_of: datetime
    ) -> list[Bottleneck]:

        if as_of.tzinfo is None or as_of.utcoffset() is None:

            raise ValueError(
                "Evaluation timestamp must be timezone-aware."
            )

        calendar = (
            self.sla_repository.get_client_calendar(
                client_id
            )
        )

        sla_service = SLAService(
            BusinessHoursService(calendar)
        )

        requisitions = (

            self.recruitment_repository
            .get_active_requisitions(
                client_id,
                as_of
            )
        )

        policy_cache = {}

        bottlenecks = []

        for requisition in requisitions:

            activities = (

                self.recruitment_repository
                .get_pending_activities(
                    requisition,
                    as_of
                )
            )

            hold_periods = (

                self.sla_repository
                .get_hold_periods(
                    requisition.requisition_id,
                    as_of
                )
            )

            evaluations = []

            for activity in activities:

                stage_code = activity.stage_code

                if stage_code not in policy_cache:

                    policy_cache[stage_code] = (

                        self.sla_repository
                        .get_sla_policy(
                            client_id,
                            stage_code
                        )
                    )

                result = sla_service.evaluate(

                    activity=activity,

                    policy=policy_cache[stage_code],

                    as_of=as_of,

                    hold_periods=hold_periods
                )

                evaluations.append(result)

            bottlenecks.extend(

                self.build_sla_bottlenecks(
                    requisition,
                    evaluations,
                    as_of
                )
            )

            # Suppress operational intervention alerts
            # while a requisition is on hold.

            if requisition.requisition_status == "ON_HOLD":
                continue

            if not (

                self.recruitment_repository
                .get_open_positions(
                    requisition.requisition_id
                )
            ):
                continue

            bottlenecks.extend(

                self.detect_broadcast_failures(
                    requisition,
                    as_of
                )
            )

            bottlenecks.extend(

                self.detect_candidate_shortage(
                    requisition,
                    evaluations,
                    as_of
                )
            )

            bottlenecks.extend(

                self.detect_frequent_rescheduling(
                    requisition,
                    as_of
                )
            )

        severity_rank = {

            Severity.CRITICAL: 4,

            Severity.HIGH: 3,

            Severity.MEDIUM: 2,

            Severity.LOW: 1
        }

        return sorted(

            bottlenecks,

            key=lambda item: (

                -severity_rank[item.severity],

                -item.max_overdue_minutes,

                -item.affected_count,

                item.bottleneck_key
            )
        )
