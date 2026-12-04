
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from tests.test_business_hours import (
    make_service,
    dt
)

from app.services.sla_service import (
    SLAService,
    SLAActivity,
    SLAPolicyConfig
)

from app.services.business_hours_service import (
    HoldPeriod
)

from app.services.bottleneck_service import (
    BottleneckService,
    Severity
)

from app.repositories.recruitment_repository import (
    RecruitmentRepository
)


@pytest.fixture
def service():

    return BottleneckService(
        Mock(),
        Mock()
    )


@pytest.fixture
def requisition():

    return SimpleNamespace(

        client_id=1,

        requisition_id=1,

        requisition_code="REQ0001",

        msp_recruiter_id=10,

        hiring_manager_id=20,

        released_at=dt(23, 9),

        assigned_at=dt(23, 10),

        requisition_status="OPEN"
    )


@pytest.fixture
def evaluation():

    sla_service = SLAService(
        make_service()
    )

    policy = SLAPolicyConfig(

        client_id=1,

        stage_code="MSP_SCREENING",

        policy_name="Screening SLA",

        sla_minutes=240,

        warning_minutes=60,

        responsible_party="MSP_RECRUITER"
    )

    activity = SLAActivity(

        requisition_id=1,

        client_id=1,

        stage_code="MSP_SCREENING",

        entity_type="CANDIDATE_REVIEW",

        entity_id=1,

        started_at=dt(23, 9),

        responsible_user_id=10
    )

    return sla_service.evaluate(
        activity,
        policy,
        dt(23, 14)
    )


def test_group_same_recruiter(
    service,
    requisition,
    evaluation
):

    results = [

        evaluation,

        replace(evaluation, entity_id=2),

        replace(evaluation, entity_id=3)
    ]

    bottlenecks = service.build_sla_bottlenecks(

        requisition,
        results,
        dt(23, 14)
    )

    assert len(bottlenecks) == 1

    assert bottlenecks[0].affected_count == 3

    assert bottlenecks[0].breached_count == 3

    assert len(bottlenecks[0].evidence) == 3


def test_separate_recruiters(
    service,
    requisition,
    evaluation
):

    results = [

        evaluation,

        replace(
            evaluation,
            entity_id=2,
            responsible_user_id=11
        )
    ]

    bottlenecks = service.build_sla_bottlenecks(

        requisition,
        results,
        dt(23, 14)
    )

    assert len(bottlenecks) == 2


def test_separate_suppliers(service, evaluation):

    results = [

        replace(
            evaluation,
            stage_code="CANDIDATE_SUBMISSION",
            responsible_party="SUPPLIER",
            responsible_user_id=None,
            responsible_supplier_id=1
        ),

        replace(
            evaluation,
            entity_id=2,
            stage_code="CANDIDATE_SUBMISSION",
            responsible_party="SUPPLIER",
            responsible_user_id=None,
            responsible_supplier_id=2
        )
    ]

    assert len(
        service.group_evaluations(results)
    ) == 2


def test_separate_clients(service, evaluation):

    results = [

        evaluation,

        replace(evaluation, client_id=2)
    ]

    assert len(
        service.group_evaluations(results)
    ) == 2


def test_ignore_non_actionable(service, evaluation):

    result = replace(
        evaluation,
        requires_attention=False
    )

    assert not service.group_evaluations(
        [result]
    )


def test_high_severity(service, evaluation):

    assert service.classify_severity(
        [evaluation]
    ) == Severity.HIGH


def test_critical_severity(service, evaluation):

    result = replace(

        evaluation,

        utilization_percentage=250
    )

    assert service.classify_severity(
        [result]
    ) == Severity.CRITICAL


def test_stable_bottleneck_key(
    service,
    requisition,
    evaluation
):

    first = service.build_sla_bottlenecks(

        requisition,
        [evaluation],
        dt(23, 14)
    )[0]

    second = service.build_sla_bottlenecks(

        requisition,
        [evaluation],
        dt(23, 15)
    )[0]

    assert first.bottleneck_key == (
        second.bottleneck_key
    )


def test_proactive_bottleneck(
    service,
    requisition
):

    policy = SLAPolicyConfig(

        client_id=1,

        stage_code="MSP_SCREENING",

        policy_name="Screening SLA",

        sla_minutes=240,

        warning_minutes=60,

        responsible_party="MSP_RECRUITER"
    )

    activity = SLAActivity(

        requisition_id=1,

        client_id=1,

        stage_code="MSP_SCREENING",

        entity_type="CANDIDATE_REVIEW",

        entity_id=1,

        started_at=dt(23, 9)
    )

    result = SLAService(
        make_service()
    ).evaluate(

        activity,
        policy,
        dt(23, 12)
    )

    bottleneck = service.build_sla_bottlenecks(

        requisition,
        [result],
        dt(23, 12)
    )[0]

    assert bottleneck.monitoring_type == "PROACTIVE"

    assert bottleneck.severity == Severity.MEDIUM

    assert bottleneck.at_risk_count == 1

    assert bottleneck.breached_count == 0


def test_paused_activity_is_excluded(
    service,
    requisition
):

    policy = SLAPolicyConfig(

        client_id=1,

        stage_code="MSP_SCREENING",

        policy_name="Screening SLA",

        sla_minutes=240,

        warning_minutes=60,

        responsible_party="MSP_RECRUITER"
    )

    activity = SLAActivity(

        requisition_id=1,

        client_id=1,

        stage_code="MSP_SCREENING",

        entity_type="CANDIDATE_REVIEW",

        entity_id=1,

        started_at=dt(23, 9)
    )

    result = SLAService(
        make_service()
    ).evaluate(

        activity,

        policy,

        dt(23, 18),

        (HoldPeriod(dt(23, 14), None),)
    )

    assert result.is_breached is True

    assert not service.build_sla_bottlenecks(

        requisition,
        [result],
        dt(23, 18)
    )


def test_unassigned_requisition(requisition):

    repository = RecruitmentRepository(Mock())

    requisition.assigned_at = None

    results = repository.get_requisition_activities(

        requisition,
        []
    )

    assert len(results) == 1

    assert results[0].stage_code == (
        "REQUISITION_ASSIGNMENT"
    )


def test_unbroadcast_requisition(requisition):

    repository = RecruitmentRepository(Mock())

    results = repository.get_requisition_activities(

        requisition,
        []
    )

    assert len(results) == 1

    assert results[0].stage_code == (
        "REQUISITION_BROADCAST"
    )


def test_successful_broadcast(requisition):

    repository = RecruitmentRepository(Mock())

    broadcast = SimpleNamespace(
        broadcast_at=dt(23, 11)
    )

    results = repository.get_requisition_activities(

        requisition,

        [(broadcast, None)]
    )

    assert not results


def test_failed_broadcast(service, requisition):

    broadcast = SimpleNamespace(

        broadcast_supplier_id=1,

        broadcast_status="FAILED",

        delivery_attempts=3,

        last_delivery_error="Delivery failed"
    )

    association = SimpleNamespace(
        supplier_id=5
    )

    (
        service.recruitment_repository
        .get_supplier_broadcasts.return_value
    ) = [(broadcast, association)]

    results = service.detect_broadcast_failures(

        requisition,
        dt(23, 14)
    )

    assert len(results) == 1

    assert results[0].bottleneck_type == (
        "BROADCAST_DELIVERY_FAILURE"
    )

    assert results[0].evidence[0][
        "delivery_attempts"
    ] == 3


def test_candidate_shortage(
    service,
    requisition,
    evaluation
):

    (
        service.recruitment_repository
        .get_open_positions.return_value
    ) = [
        SimpleNamespace(position_id=1),
        SimpleNamespace(position_id=2)
    ]

    (
        service.recruitment_repository
        .get_bids.return_value
    ) = []

    result = replace(

        evaluation,

        stage_code="CANDIDATE_SUBMISSION",

        responsible_party="SUPPLIER",

        responsible_supplier_id=1
    )

    bottlenecks = service.detect_candidate_shortage(

        requisition,
        [result],
        dt(23, 14)
    )

    assert len(bottlenecks) == 1

    assert bottlenecks[0].affected_count == 2


def test_shortage_suppressed_by_pending_screening(
    service,
    requisition,
    evaluation
):

    (
        service.recruitment_repository
        .get_open_positions.return_value
    ) = [
        SimpleNamespace(position_id=1)
    ]

    (
        service.recruitment_repository
        .get_bids.return_value
    ) = [

        SimpleNamespace(

            position_id=1,

            bid_status="SUBMITTED",

            submitted_at=dt(23, 10)
        )
    ]

    result = replace(

        evaluation,

        stage_code="CANDIDATE_SUBMISSION",

        responsible_party="SUPPLIER",

        responsible_supplier_id=1
    )

    assert not service.detect_candidate_shortage(

        requisition,
        [result],
        dt(23, 14)
    )


def test_frequent_rescheduling(
    service,
    requisition
):

    repository = service.recruitment_repository

    repository.get_open_positions.return_value = [

        SimpleNamespace(position_id=1)
    ]

    repository.get_bids.return_value = [

        SimpleNamespace(

            bid_id=1,

            position_id=1,

            bid_status="INTERVIEW_IN_PROGRESS"
        )
    ]

    repository.get_interviews.return_value = [

        SimpleNamespace(

            interview_id=1,

            interview_code="INT001",

            interview_round=1,

            interview_status="PENDING_HM_CONFIRMATION"
        )
    ]

    repository.get_schedule_changes.return_value = [

        SimpleNamespace(

            event_type="RESCHEDULED",

            previous_start_at=dt(24, hour),

            new_start_at=dt(24, hour + 1),

            previous_end_at=dt(24, hour + 1),

            new_end_at=dt(24, hour + 2),

            changed_by=20,

            changed_at=dt(23, 12),

            change_reason="Availability conflict"
        )

        for hour in [9, 10, 11]
    ]

    results = service.detect_frequent_rescheduling(

        requisition,
        dt(23, 14)
    )

    assert len(results) == 1

    assert results[0].evidence[0][
        "schedule_change_count"
    ] == 3
