
from dataclasses import replace

import pytest

from tests.test_business_hours import (
    make_service,
    dt
)

from app.services.business_hours_service import (
    HoldPeriod
)

from app.services.sla_service import (
    SLAService,
    SLAActivity,
    SLAPolicyConfig,
    SLAStatus
)


@pytest.fixture
def service():

    return SLAService(make_service())


@pytest.fixture
def policy():

    return SLAPolicyConfig(
        client_id=1,
        stage_code="MSP_SCREENING",
        policy_name="MSP Screening SLA",
        sla_minutes=480,
        warning_minutes=120,
        responsible_party="MSP_RECRUITER",
        pause_on_hold=True
    )


@pytest.fixture
def activity():

    return SLAActivity(
        requisition_id=1,
        client_id=1,
        stage_code="MSP_SCREENING",
        entity_type="CANDIDATE_REVIEW",
        entity_id=1,
        started_at=dt(23, 9)
    )


@pytest.mark.parametrize(
    "hour,expected_status,breached",
    [
        (12, SLAStatus.ON_TRACK, False),
        (15, SLAStatus.AT_RISK, False),
        (16, SLAStatus.AT_RISK, False),
        (17, SLAStatus.BREACHED, True),
        (18, SLAStatus.BREACHED, True)
    ]
)
def test_active_sla_status(
    service,
    policy,
    activity,
    hour,
    expected_status,
    breached
):

    result = service.evaluate(
        activity,
        policy,
        dt(23, hour)
    )

    assert result.sla_status == expected_status
    assert result.is_breached == breached

    assert result.requires_attention == (
        expected_status in {
            SLAStatus.AT_RISK,
            SLAStatus.BREACHED
        }
    )


def test_sla_metrics(service, policy, activity):

    result = service.evaluate(
        activity,
        policy,
        dt(23, 16)
    )

    assert result.elapsed_minutes == 420
    assert result.remaining_minutes == 60
    assert result.overdue_minutes == 0
    assert result.utilization_percentage == 87.5
    assert result.deadline == dt(23, 17)


def test_overdue_metrics(service, policy, activity):

    result = service.evaluate(
        activity,
        policy,
        dt(23, 18)
    )

    assert result.elapsed_minutes == 540
    assert result.remaining_minutes == 0
    assert result.overdue_minutes == 60
    assert result.utilization_percentage == 112.5


@pytest.mark.parametrize(
    "completion_hour,breached",
    [
        (16, False),
        (17, False),
        (18, True)
    ]
)
def test_completed_activity(
    service,
    policy,
    activity,
    completion_hour,
    breached
):

    activity = replace(
        activity,
        completed_at=dt(23, completion_hour)
    )

    result = service.evaluate(
        activity,
        policy,
        dt(24, 18)
    )

    assert result.sla_status == SLAStatus.COMPLETED
    assert result.is_breached == breached
    assert result.requires_attention is False

    assert result.elapsed_minutes == (
        completion_hour - 9
    ) * 60


def test_paused_before_breach(
    service,
    policy,
    activity
):

    holds = (
        HoldPeriod(dt(23, 14), None),
    )

    result = service.evaluate(
        activity,
        policy,
        dt(24, 18),
        holds
    )

    assert result.sla_status == SLAStatus.PAUSED
    assert result.is_paused is True
    assert result.is_breached is False
    assert result.elapsed_minutes == 300
    assert result.remaining_minutes == 180
    assert result.deadline is None
    assert result.requires_attention is False


def test_paused_after_breach(
    service,
    policy,
    activity
):

    holds = (
        HoldPeriod(dt(23, 18), None),
    )

    result = service.evaluate(
        activity,
        policy,
        dt(24, 18),
        holds
    )

    assert result.sla_status == SLAStatus.PAUSED
    assert result.is_breached is True
    assert result.overdue_minutes == 60
    assert result.deadline == dt(23, 17)
    assert result.requires_attention is False


def test_resumed_activity(
    service,
    policy,
    activity
):

    holds = (
        HoldPeriod(
            dt(23, 12),
            dt(23, 15)
        ),
    )

    result = service.evaluate(
        activity,
        policy,
        dt(23, 18),
        holds
    )

    assert result.sla_status == SLAStatus.AT_RISK
    assert result.elapsed_minutes == 360
    assert result.remaining_minutes == 120
    assert result.deadline == dt(24, 11)
    assert result.is_paused is False


def test_policy_does_not_pause(
    service,
    policy,
    activity
):

    policy = replace(
        policy,
        pause_on_hold=False
    )

    holds = (
        HoldPeriod(dt(23, 12), None),
    )

    result = service.evaluate(
        activity,
        policy,
        dt(23, 18),
        holds
    )

    assert result.sla_status == SLAStatus.BREACHED
    assert result.elapsed_minutes == 540
    assert result.is_paused is False


@pytest.mark.parametrize(
    "cancel_hour,breached",
    [
        (12, False),
        (18, True)
    ]
)
def test_cancelled_activity(
    service,
    policy,
    activity,
    cancel_hour,
    breached
):

    activity = replace(
        activity,
        cancelled_at=dt(23, cancel_hour)
    )

    result = service.evaluate(
        activity,
        policy,
        dt(24, 18)
    )

    assert result.sla_status == SLAStatus.CANCELLED
    assert result.is_breached == breached
    assert result.requires_attention is False


def test_future_completion_is_ignored(
    service,
    policy,
    activity
):

    activity = replace(
        activity,
        completed_at=dt(23, 18)
    )

    result = service.evaluate(
        activity,
        policy,
        dt(23, 16)
    )

    assert result.sla_status == SLAStatus.AT_RISK
    assert result.completed_at is None


def test_historical_hold_evaluation(
    service,
    policy,
    activity
):

    holds = (
        HoldPeriod(
            dt(23, 12),
            dt(24, 12)
        ),
    )

    result = service.evaluate(
        activity,
        policy,
        dt(23, 18),
        holds
    )

    assert result.sla_status == SLAStatus.PAUSED
    assert result.elapsed_minutes == 180
    assert result.deadline is None


@pytest.mark.parametrize(
    "party",
    ["SUPPLIER", "HIRING_MANAGER"]
)
def test_dynamic_responsibility(
    service,
    policy,
    activity,
    party
):

    policy = replace(
        policy,
        stage_code="INTERVIEW_CONFIRMATION",
        responsible_party="DYNAMIC"
    )

    activity = replace(
        activity,
        stage_code="INTERVIEW_CONFIRMATION",
        entity_type="INTERVIEW",
        responsible_party=party
    )

    result = service.evaluate(
        activity,
        policy,
        dt(23, 12)
    )

    assert result.responsible_party == party


def test_missing_dynamic_responsibility(
    service,
    policy,
    activity
):

    policy = replace(
        policy,
        responsible_party="DYNAMIC"
    )

    with pytest.raises(ValueError):

        service.evaluate(
            activity,
            policy,
            dt(23, 12)
        )


def test_client_mismatch(
    service,
    policy,
    activity
):

    policy = replace(policy, client_id=2)

    with pytest.raises(ValueError):

        service.evaluate(
            activity,
            policy,
            dt(23, 12)
        )


def test_stage_mismatch(
    service,
    policy,
    activity
):

    policy = replace(
        policy,
        stage_code="HM_REVIEW"
    )

    with pytest.raises(ValueError):

        service.evaluate(
            activity,
            policy,
            dt(23, 12)
        )


def test_invalid_warning_threshold(
    service,
    policy,
    activity
):

    policy = replace(
        policy,
        warning_minutes=480
    )

    with pytest.raises(ValueError):

        service.evaluate(
            activity,
            policy,
            dt(23, 12)
        )


def test_future_activity(
    service,
    policy,
    activity
):

    with pytest.raises(ValueError):

        service.evaluate(
            activity,
            policy,
            dt(23, 8)
        )


def test_completion_and_cancellation(
    service,
    policy,
    activity
):

    activity = replace(
        activity,
        completed_at=dt(23, 12),
        cancelled_at=dt(23, 13)
    )

    with pytest.raises(ValueError):

        service.evaluate(
            activity,
            policy,
            dt(23, 18)
        )


def test_late_completion_outside_working_hours(
    service,
    policy,
    activity
):

    policy = replace(
        policy,
        sla_minutes=540
    )

    activity = replace(
        activity,
        completed_at=dt(23, 20)
    )

    result = service.evaluate(
        activity,
        policy,
        dt(24, 9)
    )

    assert result.elapsed_minutes == 540
    assert result.overdue_minutes == 0
    assert result.is_breached is True
    assert result.sla_status == SLAStatus.COMPLETED
