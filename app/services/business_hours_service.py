
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class WorkingDay:
    day_of_week: int
    is_working_day: bool
    start_time: time | None
    end_time: time | None


@dataclass(frozen=True)
class HoldPeriod:
    start_at: datetime
    end_at: datetime | None


@dataclass(frozen=True)
class ClientCalendar:
    client_id: int
    timezone: str
    working_days: dict[int, WorkingDay]
    holidays: frozenset[date]


class BusinessHoursService:

    def __init__(self, calendar: ClientCalendar):

        self.calendar = calendar
        self.timezone = ZoneInfo(calendar.timezone)

        self._validate_calendar()

    def _validate_calendar(self) -> None:

        if set(self.calendar.working_days) != set(range(7)):
            raise ValueError(
                "Client calendar must contain all seven weekdays."
            )

        has_working_day = False

        for day_number, day in self.calendar.working_days.items():

            if day.day_of_week != day_number:
                raise ValueError("Invalid weekday configuration.")

            if day.is_working_day:

                if day.start_time is None or day.end_time is None:
                    raise ValueError("Working hours are missing.")

                if day.start_time >= day.end_time:
                    raise ValueError("Invalid working hours.")

                has_working_day = True

            elif (
                day.start_time is not None
                or day.end_time is not None
            ):
                raise ValueError(
                    "Non-working days cannot have working hours."
                )

        if not has_working_day:
            raise ValueError(
                "Client must have at least one working day."
            )

    def _to_local(self, value: datetime) -> datetime:

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "Timezone-aware datetime is required."
            )

        return value.astimezone(self.timezone)

    def _daily_interval(
        self,
        current_date: date
    ) -> tuple[datetime, datetime] | None:

        if current_date in self.calendar.holidays:
            return None

        working_day = self.calendar.working_days[
            current_date.weekday()
        ]

        if not working_day.is_working_day:
            return None

        start_at = datetime.combine(
            current_date,
            working_day.start_time,
            tzinfo=self.timezone
        )

        end_at = datetime.combine(
            current_date,
            working_day.end_time,
            tzinfo=self.timezone
        )

        return start_at, end_at

    def _normalize_holds(
        self,
        hold_periods: tuple[HoldPeriod, ...]
    ) -> list[HoldPeriod]:

        normalized = []

        for hold in hold_periods:

            start_at = self._to_local(hold.start_at)

            end_at = (
                self._to_local(hold.end_at)
                if hold.end_at is not None
                else None
            )

            if end_at is not None and end_at < start_at:
                raise ValueError("Invalid hold period.")

            normalized.append(
                HoldPeriod(start_at, end_at)
            )

        return sorted(
            normalized,
            key=lambda hold: hold.start_at
        )

    def _subtract_holds(
        self,
        start_at: datetime,
        end_at: datetime,
        hold_periods: list[HoldPeriod]
    ) -> list[tuple[datetime, datetime]]:

        intervals = [(start_at, end_at)]

        for hold in hold_periods:

            remaining_intervals = []

            for interval_start, interval_end in intervals:

                hold_end = (
                    hold.end_at
                    if hold.end_at is not None
                    else interval_end
                )

                if (
                    hold_end <= interval_start
                    or hold.start_at >= interval_end
                ):
                    remaining_intervals.append(
                        (interval_start, interval_end)
                    )
                    continue

                if interval_start < hold.start_at:
                    remaining_intervals.append(
                        (interval_start, hold.start_at)
                    )

                if hold_end < interval_end:
                    remaining_intervals.append(
                        (hold_end, interval_end)
                    )

            intervals = remaining_intervals

            if not intervals:
                break

        return intervals


    def get_working_intervals(
        self,
        start_at: datetime,
        end_at: datetime,
        hold_periods: tuple[HoldPeriod, ...] = ()
    ) -> list[tuple[datetime, datetime]]:

        start_at = self._to_local(start_at)
        end_at = self._to_local(end_at)

        if end_at < start_at:
            raise ValueError(
                "End timestamp cannot precede start timestamp."
            )

        holds = self._normalize_holds(hold_periods)

        intervals = []
        current_date = start_at.date()

        while current_date <= end_at.date():

            daily_interval = self._daily_interval(
                current_date
            )

            if daily_interval is not None:

                daily_start, daily_end = daily_interval

                effective_start = max(
                    start_at,
                    daily_start
                )

                effective_end = min(
                    end_at,
                    daily_end
                )

                if effective_start < effective_end:

                    intervals.extend(
                        self._subtract_holds(
                            effective_start,
                            effective_end,
                            holds
                        )
                    )

            current_date += timedelta(days=1)

        return intervals

    def calculate_business_minutes(
        self,
        start_at: datetime,
        end_at: datetime,
        hold_periods: tuple[HoldPeriod, ...] = ()
    ) -> float:

        intervals = self.get_working_intervals(
            start_at,
            end_at,
            hold_periods
        )

        total_seconds = sum(
            (interval_end - interval_start).total_seconds()
            for interval_start, interval_end in intervals
        )

        return total_seconds / 60



    def calculate_deadline(
        self,
        start_at: datetime,
        sla_minutes: int,
        hold_periods: tuple[HoldPeriod, ...] = ()
    ) -> datetime | None:

        if sla_minutes <= 0:
            raise ValueError(
                "SLA duration must be positive."
            )

        start_at = self._to_local(start_at)

        holds = self._normalize_holds(hold_periods)

        open_hold_starts = [
            hold.start_at
            for hold in holds
            if hold.end_at is None
        ]

        open_hold_start = (
            min(open_hold_starts)
            if open_hold_starts
            else None
        )

        remaining_seconds = sla_minutes * 60

        current_date = start_at.date()

        # Safety limit for invalid or extreme configurations.
        max_search_days = 3660

        for _ in range(max_search_days):

            day_start = datetime.combine(
                current_date,
                time.min,
                tzinfo=self.timezone
            )

            if (
                open_hold_start is not None
                and max(start_at, day_start) >= open_hold_start
            ):
                return None

            daily_interval = self._daily_interval(
                current_date
            )

            if daily_interval is not None:

                daily_start, daily_end = daily_interval

                effective_start = max(
                    start_at,
                    daily_start
                )

                if effective_start < daily_end:

                    intervals = self._subtract_holds(
                        effective_start,
                        daily_end,
                        holds
                    )

                    for interval_start, interval_end in intervals:

                        available_seconds = (
                            interval_end - interval_start
                        ).total_seconds()

                        if remaining_seconds <= available_seconds:

                            return interval_start + timedelta(
                                seconds=remaining_seconds
                            )

                        remaining_seconds -= available_seconds

            current_date += timedelta(days=1)

        raise RuntimeError(
            "SLA deadline exceeds the supported search horizon."
        )
