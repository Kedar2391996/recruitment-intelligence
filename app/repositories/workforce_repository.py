
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.database.models import (
    Client,
    User,
    Role,
    UserRole,
    UserClient,
    Requisition,
    Position,
    Bid,
    CandidateReview,
    Supplier,
    ClientSupplier,
    BroadcastSupplier,
    Interview,
    InterviewScheduleHistory,
)


class WorkforceRepository:

    def __init__(self, session: Session):
        self.session = session

    def get_users_by_role(
        self,
        client_id: int,
        role_code: str,
    ):
        stmt = (
            select(
                User.user_id,
                User.user_code,
                User.first_name,
                User.last_name,
            )
            .join(
                UserRole,
                UserRole.user_id == User.user_id,
            )
            .join(
                Role,
                Role.role_id == UserRole.role_id,
            )
            .join(
                UserClient,
                UserClient.user_id == User.user_id,
            )
            .join(
                Client,
                Client.client_id == UserClient.client_id,
            )
            .where(
                UserClient.client_id == client_id,
                Role.role_code == role_code,
                User.organization_type == "MSP",
                Role.organization_type == "MSP",
                User.is_active.is_(True),
                Role.is_active.is_(True),
                UserRole.is_active.is_(True),
                UserClient.is_active.is_(True),
                Client.is_active.is_(True),
            )
            .distinct()
            .order_by(User.user_code)
        )

        return [
            dict(row)
            for row in self.session.execute(stmt).mappings()
        ]

    def get_recruiter_workload(
        self,
        client_id: int,
        recruiter_id: int,
    ):
        requisition_ids = (
            select(Requisition.requisition_id)
            .where(
                Requisition.client_id == client_id,
                Requisition.msp_recruiter_id
                == recruiter_id,
                Requisition.requisition_status == "OPEN",
            )
        )

        assigned_requisitions = self.session.scalar(
            select(func.count())
            .select_from(requisition_ids.subquery())
        )

        open_positions = self.session.scalar(
            select(func.count(Position.position_id))
            .where(
                Position.requisition_id.in_(
                    requisition_ids
                ),
                Position.position_status == "OPEN",
            )
        )

        pending_screenings = self.session.scalar(
            select(
                func.count(
                    CandidateReview.candidate_review_id
                )
            )
            .join(
                Bid,
                Bid.bid_id == CandidateReview.bid_id,
            )
            .join(
                Requisition,
                Requisition.requisition_id
                == Bid.requisition_id,
            )
            .join(
                Position,
                Position.position_id == Bid.position_id,
            )
            .where(
                Requisition.client_id == client_id,
                Requisition.requisition_status == "OPEN",
                Position.position_status == "OPEN",
                CandidateReview.reviewer_id
                == recruiter_id,
                CandidateReview.review_stage
                == "MSP_SCREENING",
                CandidateReview.review_status
                == "PENDING",
                Bid.bid_status == "SUBMITTED",
            )
        )

        return {
            "client_id": client_id,
            "recruiter_id": recruiter_id,
            "assigned_open_requisitions":
                assigned_requisitions or 0,
            "open_positions": open_positions or 0,
            "pending_msp_screenings":
                pending_screenings or 0,
        }

    def get_supplier_performance(
        self,
        client_id: int,
        supplier_id: int,
    ):
        association = self.session.scalar(
            select(ClientSupplier)
            .join(
                Supplier,
                Supplier.supplier_id
                == ClientSupplier.supplier_id,
            )
            .join(
                Client,
                Client.client_id
                == ClientSupplier.client_id,
            )
            .where(
                ClientSupplier.client_id == client_id,
                ClientSupplier.supplier_id == supplier_id,
                ClientSupplier.is_active.is_(True),
                Supplier.is_active.is_(True),
                Client.is_active.is_(True),
            )
        )

        if association is None:
            return None

        broadcast_ids = (
            select(
                BroadcastSupplier.broadcast_supplier_id
            )
            .join(
                Requisition,
                Requisition.requisition_id
                == BroadcastSupplier.requisition_id,
            )
            .where(
                BroadcastSupplier.client_supplier_id
                == association.client_supplier_id,
                Requisition.client_id == client_id,
                BroadcastSupplier.broadcast_at.is_not(None),
            )
        )

        broadcast_count = self.session.scalar(
            select(func.count())
            .select_from(broadcast_ids.subquery())
        )

        rows = self.session.execute(
            select(
                Bid.bid_status,
                func.count(Bid.bid_id),
            )
            .join(
                Requisition,
                Requisition.requisition_id
                == Bid.requisition_id,
            )
            .where(
                Bid.broadcast_supplier_id.in_(
                    broadcast_ids
                ),
                Requisition.client_id == client_id,
            )
            .group_by(Bid.bid_status)
        ).all()

        counts = {
            status: count
            for status, count in rows
        }

        screening_rows = self.session.execute(
            select(
                CandidateReview.review_status,
                func.count(
                    CandidateReview.candidate_review_id
                ),
            )
            .join(
                Bid,
                Bid.bid_id == CandidateReview.bid_id,
            )
            .join(
                Requisition,
                Requisition.requisition_id
                == Bid.requisition_id,
            )
            .where(
                Bid.broadcast_supplier_id.in_(
                    broadcast_ids
                ),
                Requisition.client_id == client_id,
                CandidateReview.review_stage
                == "MSP_SCREENING",
            )
            .group_by(CandidateReview.review_status)
        ).all()

        screening = dict(screening_rows)

        approved = screening.get("APPROVED", 0)
        rejected = screening.get("REJECTED", 0)
        reviewed = approved + rejected

        return {
            "client_id": client_id,
            "supplier_id": supplier_id,
            "delivered_broadcasts":
                broadcast_count or 0,
            "total_bids": sum(counts.values()),
            "screening_approved": approved,
            "screening_rejected": rejected,
            "screening_pending":
                screening.get("PENDING", 0),
            "screening_approval_rate_percentage": (
                round(approved / reviewed * 100, 2)
                if reviewed
                else None
            ),
            "selected_candidates":
                counts.get("SELECTED", 0),
            "bid_status_breakdown": counts,
        }

    def get_interview_history(
        self,
        client_id: int,
        requisition_id: int,
    ):
        interviews = self.session.scalars(
            select(Interview)
            .join(
                Bid,
                Bid.bid_id == Interview.bid_id,
            )
            .join(
                Requisition,
                Requisition.requisition_id
                == Bid.requisition_id,
            )
            .where(
                Requisition.client_id == client_id,
                Requisition.requisition_id
                == requisition_id,
            )
            .order_by(Interview.interview_id)
        ).all()

        results = []

        for interview in interviews:

            history = self.session.scalars(
                select(InterviewScheduleHistory)
                .where(
                    InterviewScheduleHistory.interview_id
                    == interview.interview_id
                )
                .order_by(
                    InterviewScheduleHistory.changed_at,
                    InterviewScheduleHistory.schedule_history_id,
                )
            ).all()

            results.append({
                "interview_id":
                    interview.interview_id,
                "interview_code":
                    interview.interview_code,
                "bid_id": interview.bid_id,
                "interview_round":
                    interview.interview_round,
                "interview_status":
                    interview.interview_status,
                "hiring_manager_id":
                    interview.hiring_manager_id,
                "scheduled_start_at":
                    interview.scheduled_start_at,
                "scheduled_end_at":
                    interview.scheduled_end_at,
                "proposed_at":
                    interview.proposed_at,
                "schedule_history": [
                    {
                        "event_type": item.event_type,
                        "previous_status":
                            item.previous_status,
                        "new_status": item.new_status,
                        "changed_by": item.changed_by,
                        "changed_at": item.changed_at,
                        "change_reason":
                            item.change_reason,
                        "previous_start_at":
                            item.previous_start_at,
                        "new_start_at":
                            item.new_start_at,
                        "previous_end_at":
                            item.previous_end_at,
                        "new_end_at":
                            item.new_end_at,
                    }
                    for item in history
                ],
            })

        return results
