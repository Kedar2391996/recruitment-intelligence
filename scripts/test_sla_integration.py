
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.database.connection import SessionLocal

from app.database.models import (
    Requisition,
    Bid,
    CandidateReview
)

from app.repositories.sla_repository import (
    SLARepository
)

from app.services.business_hours_service import (
    BusinessHoursService
)

from app.services.sla_service import (
    SLAActivity,
    SLAService
)


def print_result(requisition_code, result):

    print("-" * 65)

    print("Requisition:", requisition_code)
    print("Stage:", result.stage_code)
    print("Entity:", result.entity_type, result.entity_id)
    print("Responsible:", result.responsible_party)

    print("Started at:", result.started_at)
    print("Completed at:", result.completed_at)
    print("Deadline:", result.deadline)

    print("SLA minutes:", result.sla_minutes)
    print("Elapsed minutes:", round(result.elapsed_minutes, 2))
    print("Remaining minutes:", round(result.remaining_minutes, 2))
    print("Overdue minutes:", round(result.overdue_minutes, 2))

    print(
        "Utilization:",
        round(result.utilization_percentage, 2),
        "%"
    )

    print("Status:", result.sla_status)
    print("Breached:", result.is_breached)
    print("Paused:", result.is_paused)
    print("Requires attention:", result.requires_attention)


def main():

    as_of = datetime.now(
        ZoneInfo("Asia/Kolkata")
    )

    summary = Counter()

    with SessionLocal() as session:

        repository = SLARepository(session)

        service_cache = {}
        policy_cache = {}
        hold_cache = {}

        def evaluate(activity):

            client_id = activity.client_id

            if client_id not in service_cache:

                calendar = repository.get_client_calendar(
                    client_id
                )

                service_cache[client_id] = SLAService(
                    BusinessHoursService(calendar)
                )

            policy_key = (
                client_id,
                activity.stage_code
            )

            if policy_key not in policy_cache:

                policy_cache[policy_key] = (
                    repository.get_sla_policy(
                        client_id,
                        activity.stage_code
                    )
                )

            requisition_id = activity.requisition_id

            if requisition_id not in hold_cache:

                hold_cache[requisition_id] = (
                    repository.get_hold_periods(
                        requisition_id,
                        as_of
                    )
                )

            return service_cache[client_id].evaluate(
                activity=activity,
                policy=policy_cache[policy_key],
                as_of=as_of,
                hold_periods=hold_cache[requisition_id]
            )

        print("SLA EVALUATION TIME:", as_of)

        print("\nREQUISITION ASSIGNMENT SLA")

        requisitions = session.scalars(

            select(Requisition)

            .where(
                Requisition.released_at.is_not(None),
                Requisition.released_at <= as_of,
                Requisition.requisition_status.in_(
                    ["OPEN", "ON_HOLD"]
                )
            )

            .order_by(Requisition.requisition_code)

        ).all()

        for requisition in requisitions:

            activity = SLAActivity(

                requisition_id=requisition.requisition_id,
                client_id=requisition.client_id,

                stage_code="REQUISITION_ASSIGNMENT",

                entity_type="REQUISITION",
                entity_id=requisition.requisition_id,

                started_at=requisition.released_at,
                completed_at=requisition.assigned_at,

                responsible_user_id=requisition.assigned_by
            )

            result = evaluate(activity)

            print_result(
                requisition.requisition_code,
                result
            )

            summary[
                (result.stage_code, result.sla_status)
            ] += 1

        print("\nMSP SCREENING SLA")

        rows = session.execute(

            select(
                Requisition,
                Bid,
                CandidateReview
            )

            .join(
                Bid,
                Bid.requisition_id
                == Requisition.requisition_id
            )

            .join(
                CandidateReview,
                CandidateReview.bid_id
                == Bid.bid_id
            )

            .where(

                CandidateReview.review_stage
                == "MSP_SCREENING",

                CandidateReview.assigned_at <= as_of,

                Requisition.requisition_status.in_(
                    ["OPEN", "ON_HOLD"]
                )
            )

            .order_by(
                Requisition.requisition_code,
                Bid.bid_number
            )

        ).all()

        for requisition, bid, review in rows:

            activity = SLAActivity(

                requisition_id=requisition.requisition_id,
                client_id=requisition.client_id,

                stage_code="MSP_SCREENING",

                entity_type="CANDIDATE_REVIEW",
                entity_id=review.candidate_review_id,

                started_at=review.assigned_at,
                completed_at=review.reviewed_at,
                cancelled_at=review.cancelled_at,

                responsible_user_id=review.reviewer_id
            )

            result = evaluate(activity)

            print_result(
                requisition.requisition_code,
                result
            )

            summary[
                (result.stage_code, result.sla_status)
            ] += 1

        print("\n" + "=" * 65)
        print("CONSOLIDATED SLA SUMMARY")
        print("=" * 65)

        for (stage, status), count in sorted(
            summary.items()
        ):

            print(
                f"{stage:30} "
                f"{status:15} "
                f"{count}"
            )

        print(
            "\nTotal evaluated activities:",
            sum(summary.values())
        )


if __name__ == "__main__":

    main()
