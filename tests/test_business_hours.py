
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import pytest

from app.services.business_hours_service import (
    BusinessHoursService,
    ClientCalendar,
    WorkingDay,
    HoldPeriod
)


IST = ZoneInfo("Asia/Kolkata")


def dt(day, hour, minute=0):

    return datetime(
        2026, 11, day,
        hour, minute,
        tzinfo=IST
    )


def make_service(
    holidays=(),
    saturday_working=False
):

    working_days = {}

    for day in range(7):

        is_working = (
            day < 5
            or (day == 5 and saturday_working)
        )

        working_days[day] = WorkingDay(
            day_of_week=day,
            is_working_day=is_working,
            start_time=time(9, 0) if is_working else None,
            end_time=time(18, 0) if is_working else None
        )

    calendar = ClientCalendar(
        client_id=1,
        timezone="Asia/Kolkata",
        working_days=working_days,
        holidays=frozenset(holidays)
    )

    return BusinessHoursService(calendar)


def test_same_working_day():

    service = make_service()

    assert service.calculate_business_minutes(
        dt(23, 10),
        dt(23, 15)
    ) == 300


def test_outside_working_hours():

    service = make_service()

    assert service.calculate_business_minutes(
        dt(23, 7),
        dt(23, 20)
    ) == 540


def test_weekend_exclusion():

    service = make_service()

    assert service.calculate_business_minutes(
        dt(20, 15),
        dt(23, 14)
    ) == 480


def test_holiday_exclusion():

    service = make_service(
        holidays=[date(2026, 11, 23)]
    )

    assert service.calculate_business_minutes(
        dt(20, 15),
        dt(24, 14)
    ) == 480


def test_saturday_working():

    service = make_service(
        saturday_working=True
    )

    assert service.calculate_business_minutes(
        dt(20, 15),
        dt(21, 14)
    ) == 480


def test_hold_period():

    service = make_service()

    holds = (
        HoldPeriod(
            dt(23, 12),
            dt(23, 15)
        ),
    )

    assert service.calculate_business_minutes(
        dt(23, 9),
        dt(23, 18),
        holds
    ) == 360


def test_overlapping_hold_periods():

    service = make_service()

    holds = (
        HoldPeriod(dt(23, 10), dt(23, 13)),
        HoldPeriod(dt(23, 12), dt(23, 15))
    )

    assert service.calculate_business_minutes(
        dt(23, 9),
        dt(23, 18),
        holds
    ) == 240


def test_deadline_same_day():

    service = make_service()

    assert service.calculate_deadline(
        dt(23, 10),
        240
    ) == dt(23, 14)


def test_deadline_across_weekend():

    service = make_service()

    assert service.calculate_deadline(
        dt(20, 15),
        480
    ) == dt(23, 14)


def test_deadline_across_holiday():

    service = make_service(
        holidays=[date(2026, 11, 23)]
    )

    assert service.calculate_deadline(
        dt(20, 15),
        480
    ) == dt(24, 14)


def test_deadline_with_hold():

    service = make_service()

    holds = (
        HoldPeriod(dt(23, 12), dt(23, 15)),
    )

    assert service.calculate_deadline(
        dt(23, 9),
        480,
        holds
    ) == dt(24, 11)


def test_open_hold():

    service = make_service()

    holds = (
        HoldPeriod(dt(23, 12), None),
    )

    assert service.calculate_business_minutes(
        dt(23, 9),
        dt(24, 18),
        holds
    ) == 180

    assert service.calculate_deadline(
        dt(23, 9),
        480,
        holds
    ) is None


def test_breach_before_hold():

    service = make_service()

    holds = (
        HoldPeriod(dt(23, 15), None),
    )

    assert service.calculate_deadline(
        dt(23, 9),
        240,
        holds
    ) == dt(23, 13)


def test_invalid_datetime():

    service = make_service()

    with pytest.raises(ValueError):

        service.calculate_business_minutes(
            datetime(2026, 11, 23, 9),
            dt(23, 18)
        )


def test_invalid_sla_duration():

    service = make_service()

    with pytest.raises(ValueError):

        service.calculate_deadline(
            dt(23, 9),
            0
        )
